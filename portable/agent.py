"""Private session document commands. Run from any current directory."""
from pathlib import Path
import argparse, json, os, re, shutil, subprocess, sys, tempfile, zipfile
from xml.dom import minidom
from xml.sax.saxutils import escape
import chat

ROOT = chat.ROOT
TOOLS = ROOT/'.hwp-tools'
ENV = json.loads((TOOLS/'session.json').read_text('utf8'))
PACKAGES = str(TOOLS/'packages')
sys.path.insert(0,PACKAGES)
need = chat.check

def rhwp(command, *args):
    need('rhwp' in ENV,'RHWP unavailable in this session')
    fonts = TOOLS/'fonts'
    extra = ['--font-path',str(fonts)] if fonts.exists() and command in ('export-png','export-pdf') else []
    run = subprocess.run([ENV['rhwp'],command,*args,*extra],capture_output=True,timeout=90)
    need(run.returncode==0,run.stderr.decode('utf8','replace')[-500:] or command+' failed')

original_render = chat.render
def render(path,image,scratch):
    if path.suffix.lower() in ('.hwpx','.hwp'):
        rhwp('export-png',path,'-p','0','-o',scratch)
        shutil.copyfile(next(scratch.glob('*.png')), image)
        need(image.read_bytes().startswith(b'\x89PNG'), 'Bad preview')
        return True
    return original_render(path,image,scratch)
chat.render = render

def write(entries,dest):
    with zipfile.ZipFile(dest,'x') as z:
        z.writestr('mimetype',entries['mimetype'])
        for name,data in entries.items():
            if name!='mimetype':
                z.writestr(name,data,compress_type=zipfile.ZIP_DEFLATED)

def simple(title,body,dest):
    base = Path(__file__).with_name('base.js').read_text('utf8')
    files = json.loads(base.split('const base=',1)[1].strip().rstrip(';'))
    need(title.strip() and body.strip(),'Missing title or body')
    def para(i,p,c,text):
        return (f'<hp:p id="{1000000002+i}" paraPrIDRef="{p}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">'
                f'<hp:run charPrIDRef="{c}"><hp:t>{escape(text)}</hp:t></hp:run></hp:p>')
    rows = [(28,7,title),(29,0,'')]
    rows += [(29,8,x[3:]) if x.startswith('## ') else (24,0,x) for x in body.splitlines()]
    files['Contents/content.hpf'] = files['Contents/content.hpf'].replace('__TITLE__',escape(title))
    files['Contents/section0.xml'] += ''.join(para(i,*r) for i,r in enumerate(rows))+'</hs:sec>'
    files['Preview/PrvText.txt'] = '\r\n'.join(x[2] for x in rows)
    write(files,dest)

def children(node,name):
    return [x for x in node.childNodes if x.localName==name]

def parent(node,name):
    while node and node.localName!=name:
        node = node.parentNode
    return node

def parse(path):
    with zipfile.ZipFile(path) as z:
        items = z.infolist()
        need(len(items)<=3000 and sum(i.file_size for i in items)<=128*1024**2,'Oversized document')
        files = {i.filename:z.read(i) for i in items}
        need(len(files)==len(items) and files.get('mimetype',b'').strip()==b'application/hwp+zip','Invalid HWPX')
    sections = sorted((k for k in files if re.fullmatch(r'Contents/section\d+\.xml',k)),
                      key=lambda k:int(re.search(r'\d+',k)[0]))
    need(sections and sections[0]=='Contents/section0.xml','Missing section')
    rows,docs = [],{}
    for k in sections:
        xml = files[k].decode('utf-8-sig')
        need('<!DOCTYPE' not in xml.upper(),'DTD unsupported')
        doc = docs[k] = minidom.parseString(xml)
        tables = list(doc.getElementsByTagNameNS('*','tbl'))
        for p in doc.getElementsByTagNameNS('*','p'):
            runs = children(p,'run')
            ts = [t for run in runs for t in children(run,'t')]
            plain = all(n.nodeType==n.TEXT_NODE for t in ts for n in t.childNodes)
            ts_text = [''.join(n.data for n in t.childNodes if n.nodeType==n.TEXT_NODE) for t in ts]
            item = dict(id=len(rows),section=k,text=''.join(ts_text),editable=bool(runs) and plain and
                        all(all(x.localName in (None,'t') for x in run.childNodes) for run in runs))
            cell = parent(p,'tc')
            if cell:
                addr = children(cell,'cellAddr')[0]
                item.update(table=tables.index(parent(cell,'tbl')),row=int(addr.getAttribute('rowAddr')),
                            col=int(addr.getAttribute('colAddr')))
                if cell.getAttribute('protect')=='1':
                    item['editable'] = False
            rows.append((item,p,ts,ts_text))
    return files,docs,rows

def edit(source,changes,dest):
    files,docs,rows = parse(source)
    touched = set()
    need(isinstance(changes,list),'Use a list of changes')
    for idx,before,after in changes:
        need(type(idx)==int and 0<=idx<len(rows) and idx not in touched,'Invalid or repeated row')
        item,p,ts,parts = rows[idx]
        need(item['editable'] and item['text']==before,'Check original text and paragraph type for '+str(idx))
        need(isinstance(after,str) and not re.search(r'[\x00-\x1f]',after),'Use plain single-line text')
        touched.add(idx)
        # Keep unchanged prefix/suffix in their original character styles.
        start = 0
        while start<min(len(before),len(after)) and before[start]==after[start]:
            start += 1
        end = 0
        while end<min(len(before),len(after))-start and before[-1-end]==after[-1-end]:
            end += 1
        if not ts:
            run = children(p,'run')[0]
            t = p.ownerDocument.createElementNS(run.namespaceURI,(run.prefix+':' if run.prefix else '')+'t')
            run.appendChild(t)
            ts,parts = [t],['']
        pos,inserted = 0,False
        for t,part in zip(ts,parts):
            value = part[:max(0,start-pos)]
            if not inserted and pos+len(part)>=start:
                value += after[start:len(after)-end]
                inserted = True
            value += part[max(0,len(before)-end-pos):]
            pos += len(part)
            for child in list(t.childNodes):
                t.removeChild(child)
            t.appendChild(p.ownerDocument.createTextNode(value))
        for seg in children(p,'linesegarray'):
            p.removeChild(seg)
        item['text'] = after
        files[item['section']] = docs[item['section']].toxml(encoding='utf-8')
    if touched:
        files['Preview/PrvText.txt'] = '\r\n'.join(r['text'] for r,*_ in rows)
        for k in list(files):
            if k.startswith(('Preview/PrvImage','META-INF/rhwp-hwp5-origin')):
                del files[k]
    write(files,dest)
    need([r[0] for r in parse(dest)[2]]==[r[0] for r in rows],'Readback mismatch')

def build(spec,dest):
    if 'kind' not in spec:
        simple(spec['title'],spec['body'],dest)
        return
    need('skill' in ENV,'Advanced authoring not installed')
    spec['output'] = dest.name
    spec.setdefault('quality',{})['hancom'] = 'off'
    cfg = dest.with_name('request.json')
    cfg.write_text(json.dumps(spec,ensure_ascii=False),encoding='utf8')
    env = dict(os.environ,PYTHONPATH=PACKAGES,PYTHONUTF8='1')
    q = dest.with_name('quality.json')
    run = subprocess.run([sys.executable,Path(ENV['skill'])/'scripts/one_shot.py',cfg,'--report',q],
                         env=env,cwd=dest.parent,capture_output=True,timeout=160)
    need(run.returncode==0 and q.exists() and chat.read(q).get('ok'),
         'one_shot failed: '+(run.stderr or run.stdout).decode('utf8','replace')[-800:])

def test():
    with tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
        d = Path(tmp)
        a,b = d/'source.hwpx',d/'checked.hwpx'
        simple('문서 확인','## 일정\n월요일',a)
        edit(a,[[4,'월요일','화요일']],b)
        result = {'hwpx':'passed','hancom':'not_run','chat_ui':'unverified'}
        if 'rhwp' in ENV:
            render(b,d/'first.png',d/'preview')
            rhwp('export-pdf',b,'-o',d/'test.pdf')
            chat.validate(d/'test.pdf')
            result['png_pdf'] = 'passed'
        if 'skill' in ENV:
            build(dict(version=1,kind='markdown',template='report',markdown='# 문서 확인\n\n## 결과\n\n- 문서 작성 완료\n',
                       quality={'required_text':['문서 작성 완료']}),d/'report.hwpx')
            parse(d/'report.hwpx')
            result['one_shot'] = 'passed'
        return result

def main():
    if len(sys.argv)>1 and sys.argv[1] in ('begin','finish','status','review','revise'):
        return chat.main()
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='cmd',required=True)
    sub.add_parser('check')
    for cmd in ('inspect','edit','build','pdf'):
        p = sub.add_parser(cmd)
        p.add_argument('job')
        if cmd!='build':
            p.add_argument('source',help='Input index (0-based) or work filename')
        if cmd in ('build','edit'):
            p.add_argument('request',help='JSON file in work')
        if cmd!='inspect':
            p.add_argument('output')
    a = parser.parse_args()
    if a.cmd=='check':
        return test()
    state = chat.info(a.job)
    need('attachments' not in state,'Job closed')
    if a.cmd!='inspect':
        chat.require_review(a.job)
    work = Path(state['work'])
    def local(name):
        need(name not in ('','.','..','input.json','result.json') and Path(name).name==name and
             ':' not in name and (work/name).resolve()==work/name,'Expected a local work filename')
        return work/name
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        d = Path(tmp)
        if a.cmd!='build':
            src = Path(state['inputs'][int(a.source)]) if a.source.isdecimal() else local(a.source)
            need(src.suffix.lower() in ('.hwp','.hwpx'),'Expected HWP/HWPX')
            if src.suffix.lower()=='.hwp' and a.cmd!='pdf':
                rhwp('export-hwpx',src,d/'converted.hwpx')
                src = d/'converted.hwpx'
            if a.cmd=='inspect':
                return [r[0] for r in parse(src)[2]]
        out = local(a.output)
        ext = '.pdf' if a.cmd=='pdf' else '.hwpx'
        need(out.suffix.lower()==ext and not out.exists(),'Choose a new '+ext+' file')
        dest = d/out.name
        if a.cmd=='edit':
            edit(src,chat.read(local(a.request)),dest)
        elif a.cmd=='build':
            build(chat.read(local(a.request)),dest)
            parse(dest)
        else:
            rhwp('export-pdf',src,'-o',dest)
        chat.validate(dest)
        result = chat.copy(dest,work)
        if (d/'quality.json').exists():
            result['quality'] = chat.copy(d/'quality.json',work)['name']
        return result

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    try:
        print(json.dumps(main(),ensure_ascii=False,indent=2))
    except Exception as exc:
        print(json.dumps({'error':str(exc)},ensure_ascii=False))
        sys.exit(1)

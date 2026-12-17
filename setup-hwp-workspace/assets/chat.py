"""Turn-scoped file handoff for an agent. No network, mailbox or folder scanning."""
from pathlib import Path
from urllib.parse import quote
import argparse
import datetime
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
JOB = r'\d{8}-[0-9a-f]{12}'

def check(condition, message):
    if not condition:
        raise ValueError(message)

def folder(path):
    check(path.resolve() == path, 'Linked directory not allowed')
    path.mkdir(parents=True, exist_ok=True)
    return path

def sha(path):
    with path.open('rb') as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1024*1024), b''):
            digest.update(block)
        return digest.hexdigest()

def read(path):
    return json.loads(path.read_text('utf-8'))

def save(path, data):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)

def regular(path):
    check(path.is_file() and not path.is_symlink() and ':' not in path.name,
          'Expected a local regular file: '+path.name)
    return path.resolve(strict=True)

def copy(source, directory):
    filename = source.name
    number = 1
    while True:
        dest = directory / filename
        try:
            with dest.open('xb') as target, source.open('rb') as stream:
                shutil.copyfileobj(stream, target)
            break
        except FileExistsError:
            number += 1
            filename = f'{source.stem} ({number}){source.suffix}'
    digest = sha(dest)
    check(digest == sha(source), 'File changed while copying')
    return {'name':filename, 'bytes':dest.stat().st_size, 'sha256':digest}

def begin(paths,source=None):
    files = [regular(p) for p in paths]
    job = datetime.date.today().strftime('%Y%m%d-') + secrets.token_hex(6)
    work = folder(ROOT/'work'/'chat'/job)
    inputs = folder(ROOT/'input'/job)
    items = [copy(p, inputs) for p in files]
    data={'job':job,'inputs':items}
    if source:
        check(items[0]['sha256']==source['sha256'],'Revision source changed')
        data['source']=source
    save(work/'input.json',data)
    return info(job)

def verify(path, record):
    check(Path(record['name']).name == record['name'], 'Invalid file name')
    target = path / record['name']
    check(regular(target) == target and sha(target) == record['sha256'],
          'File changed since handoff: '+target.name)
    return str(target)

def locate(job):
    check(re.fullmatch(JOB,job), 'Invalid job ID')
    work = ROOT/'work'/'chat'/job
    inputs, output = ROOT/'input'/job, ROOT/'output'/job
    check(all(p.resolve()==p for p in (work,inputs,output)), 'Linked directory not allowed')
    return work,inputs,output

def manifest(path):
    check(regular(path)==path,'Invalid manifest path')
    return read(path)

def select(job, origin, index):
    work,inputs,output = locate(job)
    initial = manifest(work/'input.json')
    check(initial['job']==job, 'Job mismatch')
    if not origin:
        origin = 'output' if (work/'result.json').exists() else 'input'
    if origin=='output':
        records = manifest(work/'result.json')['files']
        directory = output
    else:
        records = initial['inputs']
        directory = inputs
    if index is None:
        editable = [i for i,r in enumerate(records)
                    if Path(r['name']).suffix.lower() in ('.hwpx','.hwp')]
        if len(records)==1:
            index=0
        elif len(editable)==1 and origin=='output' and all(
                Path(r['name']).suffix.lower()=='.pdf' and
                Path(r['name']).stem==Path(records[editable[0]]['name']).stem
                for i,r in enumerate(records) if i!=editable[0]):
            index=editable[0]
        else:
            raise ValueError('Choose a specific file with --'+origin+' INDEX (0-based)')
    check(0<=index<len(records),'File index out of range')
    record=records[index]
    source=Path(verify(directory,record))
    return source,dict(job=job,folder=origin,index=index,name=source.name,sha256=record['sha256'])

def revise(job, origin, index, extra):
    source,ref = select(job,origin,index)
    return begin([source,*extra],ref)

def hwpx_text(path):
    from xml.etree import ElementTree as ET
    def local(e):
        return e.tag.rsplit('}',1)[-1]
    paragraphs=[]
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        check(len(names)<=3000 and len(names)==len(set(names)) and
              sum(i.file_size for i in z.infolist())<=128*1024**2,'Invalid or oversized HWPX')
        check(z.read('mimetype').strip()==b'application/hwp+zip' and
              'Contents/section0.xml' in names,'Invalid HWPX')
        sections=sorted((k for k in names if re.fullmatch(r'Contents/section\d+\.xml',k)),
                        key=lambda k:int(re.search(r'\d+',k)[0]))
        for name in sections:
            xml=z.read(name).decode('utf-8-sig')
            check('<!DOCTYPE' not in xml.upper(),'DTD unsupported')
            root=ET.fromstring(xml)
            check(local(root)=='sec','Invalid section')
            parents={child:p for p in root.iter() for child in p}
            tables={t:i for i,t in enumerate(x for x in root.iter() if local(x)=='tbl')}
            for p in root.iter():
                if local(p)!='p':
                    continue
                text=''.join(''.join(t.itertext()) for run in p if local(run)=='run'
                             for t in run if local(t)=='t')
                item=dict(section=name,paragraph=len(paragraphs),text=text)
                node=parents.get(p)
                while node is not None:
                    if local(node)=='tc' and 'row' not in item:
                        addr=next((c for c in node if local(c)=='cellAddr'),None)
                        if addr is not None:
                            item.update(row=int(addr.get('rowAddr')),col=int(addr.get('colAddr')))
                    if node in tables:
                        item['table']=tables[node]
                        break
                    node=parents.get(node)
                paragraphs.append(item)
    check(paragraphs,'No readable document structure')
    return paragraphs

def hwp_text(path,work):
    if path.suffix.lower()=='.hwpx':
        return hwpx_text(path)
    binary=ROOT/'.hwp-tools/rhwp-0.9.0/rhwp'/('rhwp.exe' if os.name=='nt' else 'rhwp')
    check(binary.is_file(),'HWP conversion requires RHWP. Obtain the actual HWPX file.')
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        converted=Path(tmp)/'source.hwpx'
        subprocess.run([str(binary),'export-hwpx',str(path),str(converted)],
                       capture_output=True,check=True,timeout=90)
        return hwpx_text(converted)

def extract(path,work):
    ext=path.suffix.lower()
    if ext in ('.hwp','.hwpx'):
        rows=hwp_text(path,work)
        return {'paragraphs':rows} if any(r['text'].strip() for r in rows) else {'visual':True,'paragraphs':rows}
    if ext in ('.txt','.csv','.md','.tsv','.json'):
        if path.stat().st_size<=8*1024*1024:
            try:
                return {'text':path.read_text('utf-8-sig')}
            except UnicodeError:
                pass
    if ext=='.pdf':
        try:
            import pypdfium2 as pdfium
        except ImportError:
            return {'visual':True}
        pages=[]
        with pdfium.PdfDocument(str(path)) as doc:
            for page in doc:
                text=page.get_textpage()
                pages.append(text.get_text_bounded())
                text.close()
                page.close()
        return {'pages':pages,'visual':not pages or any(not p.strip() for p in pages)}
    return {'visual':True}

def signature(job,records):
    return {'job':job,'inputs':[{k:i[k] for k in ('name','sha256')} for i in records]}

def review(job,output=False,checked=()):
    work,inputs,outputs=locate(job)
    data=manifest(work/'input.json')
    check(data['job']==job,'Job mismatch')
    records=manifest(work/'result.json')['files'] if output else data['inputs']
    folder_path=outputs if output else inputs
    response={'job':job,'folder':'output' if output else 'input','documents':[]}
    pending=[]
    for i,record in enumerate(records):
        path=Path(verify(folder_path,record))
        doc=extract(path,work)
        if doc.get('visual') and i not in checked:
            pending.append(i)
        response['documents'].append(dict(index=i,path=str(path),sha256=record['sha256'],**doc))
    for record in records:
        verify(folder_path,record)
    response['needs_host_read']=pending
    if not output and not pending:
        proof=signature(job,records)
        path=work/'review.json'
        if path.exists():
            check(manifest(path)==proof,'Review record mismatch')
        else:
            save(path,proof)
    return response

def require_review(job):
    work,inputs,_=locate(job)
    data=manifest(work/'input.json')
    check(data['job']==job,'Job mismatch')
    if not data['inputs']:
        return
    proof=work/'review.json'
    check(proof.is_file() and manifest(proof)==signature(job,data['inputs']),
          'Read the actual files with review JOB before editing or publishing')
    for item in data['inputs']:
        verify(inputs,item)


def info(job):
    work,inputs,output=locate(job)
    data=manifest(work/'input.json')
    check(data['job']==job, 'Job mismatch')
    response = {'job':job,'work':str(work),'inputs':[verify(inputs,i) for i in data['inputs']]}
    if 'source' in data:
        response['source']=data['source']
    if (work/'result.json').exists():
        receipt = manifest(work/'result.json')
        response['attachments'] = [verify(output,i) for i in receipt['files']]
        response['previews'] = [verify(output/'preview',i) for i in receipt['previews']]
        response['warnings'] = receipt['warnings']
        response['delivery'] = 'ready_for_agent'
        def link(path, label):
            url = quote(Path(path).as_posix(), safe='/:')
            return '['+label+'](<'+url+'>)'
        response['markdown'] = '\n\n'.join(
            [link(p,'결과 '+str(i+1)+' · '+Path(p).suffix[1:].upper()) for i,p in enumerate(response['attachments'])] +
            ['!'+link(p,'미리보기 '+str(i+1)) for i,p in enumerate(response['previews'])])
    return response

def render(path, image, scratch):
    suffix = path.suffix.lower()
    if suffix in ('.hwpx','.hwp'):
        exe = ROOT/'.hwp-tools/rhwp-0.9.0/rhwp/rhwp.exe'
        check(exe.is_file(), 'RHWP unavailable')
        subprocess.run([str(exe),'export-png',str(path),'-p','0','-o',str(scratch)],
                       check=True,timeout=55,capture_output=True)
        shutil.copyfile(next(scratch.glob('*.png')),image)
    elif suffix == '.pdf':
        try:
            import pypdfium2 as pdfium
        except ImportError:
            import pymupdf
            with pymupdf.open(path) as doc:
                page = doc[0]
                scale = 1100/max(page.rect.width,page.rect.height)
                page.get_pixmap(matrix=pymupdf.Matrix(scale,scale)).save(str(image))
        else:
            with pdfium.PdfDocument(str(path)) as doc:
                page = doc[0]
                page.render(scale=1100/max(page.get_size())).to_pil().save(image)
                page.close()
    elif suffix in ('.jpeg','.jpg','.png','.webp'):
        from PIL import Image,ImageOps
        with Image.open(path) as im:
            im.thumbnail((1100,1100))
            ImageOps.exif_transpose(im).convert('RGB').save(image)
    else:
        return False
    with image.open('rb') as f:
        check(f.read(8)==b'\x89PNG\r\n\x1a\n','Preview failed')
    return True

def validate(path):
    check(path.stat().st_size>0, 'Empty result')
    ext = path.suffix.lower()
    with path.open('rb') as stream:
        head = stream.read(24)
    if ext=='.hwpx':
        with zipfile.ZipFile(path) as z:
            check(z.read('mimetype').strip()==b'application/hwp+zip' and
                  'Contents/section0.xml' in z.namelist() and z.testzip() is None,
                  'Invalid HWPX package')
    if ext=='.hwp':
        check(head.startswith((bytes.fromhex('d0cf11e0a1b11ae1'),b'HWP Document File')), 'Invalid HWP signature')
    if ext=='.pdf':
        check(head.startswith(b'%PDF-'), 'Invalid PDF signature')

def finish(job, paths, preview):
    state = info(job)
    work = Path(state['work'])
    output = folder(ROOT/'output')/job
    check(not output.exists() and 'attachments' not in state, 'Already published. Use status or start a revision.')
    require_review(job)
    candidates = []
    for p in paths:
        check(not p.is_absolute() and '..' not in p.parts, 'Use a path relative to this job')
        source = regular(work/p)
        check(work in source.parents and source not in (work/'input.json',work/'review.json'), 'Expected a result from this job')
        validate(source)
        candidates.append(source)
    receipt = {'files':[], 'previews':[], 'warnings':[]}
    with tempfile.TemporaryDirectory(dir=work) as folder_name:
        stage = Path(folder_name)
        for index,source in enumerate(candidates,1):
            item = copy(source, stage)
            if source.suffix.lower() in ('.hwpx','.hwp'):
                rows=hwp_text(stage/item['name'],work)
                item['paragraphs']=len(rows)
            receipt['files'].append(item)
            if not preview:
                continue
            try:
                with tempfile.TemporaryDirectory(dir=work) as tmp:
                    image = Path(tmp)/f'page-{index}.png'
                    if render(stage/item['name'], image, Path(tmp)/'pages'):
                        receipt['previews'].append(copy(image, folder(stage/'preview')))
            except Exception as error:
                receipt['warnings'].append(f"{item['name']} preview unavailable ({type(error).__name__})")
        info(job)
        require_review(job)
        try:
            stage.rename(output)
        except PermissionError:
            shutil.copytree(stage,output)
    save(work/'result.json',receipt)
    return info(job)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(required=True,dest='cmd')
    sub.add_parser('begin').add_argument('files',nargs='*',type=Path)
    sub.add_parser('status').add_argument('job')
    inspect=sub.add_parser('review')
    inspect.add_argument('job')
    inspect.add_argument('--output',action='store_true')
    inspect.add_argument('--checked',type=int,action='append',default=[])
    revision=sub.add_parser('revise')
    choice=revision.add_mutually_exclusive_group()
    choice.add_argument('--input',type=int)
    choice.add_argument('--output',type=int)
    revision.add_argument('job')
    revision.add_argument('files',nargs='*',type=Path)
    end=sub.add_parser('finish')
    end.add_argument('job')
    end.add_argument('files',nargs='+',type=Path)
    end.add_argument('--no-preview',action='store_true')
    args=parser.parse_args()
    if args.cmd=='begin':return begin(args.files)
    if args.cmd=='status':return info(args.job)
    if args.cmd=='review':return review(args.job,args.output,args.checked)
    if args.cmd=='revise':
        origin='input' if args.input is not None else 'output' if args.output is not None else None
        return revise(args.job,origin,args.input if args.input is not None else args.output,args.files)
    return finish(args.job,args.files,not args.no_preview)

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        print(json.dumps(main(),ensure_ascii=False,indent=2))
    except Exception as e:
        print(json.dumps({'error':str(e)},ensure_ascii=False))
        sys.exit(1)

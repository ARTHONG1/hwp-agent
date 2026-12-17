from pathlib import Path
import datetime, os, sys, subprocess, hashlib, json, runpy, tempfile, tomllib, traceback
root=Path(__file__).resolve().parents[1]
os.chdir(root)
tools=root/'tools'
h=root/'.hwp-tools'
skill=root/'.hwp-tools/hwpx/scripts'
out=Path(tempfile.mkdtemp(prefix='check-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-'),dir=root/'work'))
report={'core':'failed','hancom':'not_run','visual_review':'pending','host_mcp':'unverified','evidence':str(out)}
def run(*args):
    p=subprocess.run([sys.executable,'-B','-s','-X','utf8',*args],text=True,encoding='utf8',errors='replace',capture_output=True,timeout=160)
    if p.returncode:raise RuntimeError((p.stderr or p.stdout)[-1400:])
    return p.stdout
def need(condition,msg):
    if not condition:raise RuntimeError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def smoke():
    entries=list((root/'.agents/skills').glob('*/SKILL.md'))
    need(root/'.agents/skills/hwp-agent/SKILL.md' in entries and not any(
         x.parent.name in ('hwpx','hwp-chat') for x in entries),'Missing or duplicate HWP skill')
    report['entry']='hwp-agent'
    run('-m','pip','--disable-pip-version-check','check')
    import lxml.etree, jsonschema, PIL, win32com.client, hwpx, openpyxl, pypdf, reportlab, pypdfium2, qrcode, zxingcpp
    from PIL import Image
    cfg=tomllib.loads((root/'.codex/config.toml').read_text('utf8'))['mcp_servers']
    vs=json.loads((root/'.vscode/mcp.json').read_text('utf8'))['servers']
    m=runpy.run_path(str(tools/'hwp-mcp-client.py'))
    report['tools']={}
    clients=[]
    try:
        for n in ['kordoc','rhwp']:
            for group in (cfg,vs):
                need([group[n]['command'],*group[n]['args']]==m['COMMANDS'][n],n+' MCP paths differ')
            c=m['McpClient'](n)
            clients.append(c)
            names={t['name'] for t in c.request('tools/list')['tools']}
            need(not set(cfg[n].get('enabled_tools',[]))-names,'Missing MCP tools')
            report['tools'][n]=len(names)
        k,r=clients
        source=out/'원본.hwpx'; replace=out/'문구.hwpx'; edited=out/'결과.hwpx'
        k.call('generate_document',{'markdown':'# 한글 환경 검증\n\n가상 문서입니다.\n\n| 항목 | 값 |\n|---|---|\n| 기관 | 테스트학교 |\n| 상태 | 검증대기 |\n','output_path':str(source),'body_pt':11})
        initial=sha(source)
        r.call('hwp_replace_text',{'path':str(source),'find':'검증대기','replace':'검증완료','output':str(replace)})
        r.call('hwp_set_cell',{'path':str(replace),'table':0,'row':1,'col':1,'text':'샘플학교','output':str(edited)})
        body='\n'.join(x.get('text','') for x in k.call('parse_document',{'file_path':str(edited),'keep_layout_tables':True})['content'])
        need('검증완료' in body and '샘플학교' in body and '테스트학교' not in body and '검증대기' not in body and sha(source)==initial,'Readback mismatch')
        report['cross_readback']=report['original_preserved']=True
        k.call('render_document',{'file_path':str(edited),'format':'png','output_path':str(out/'kordoc.png'),'max_width_px':900})
        r.call('hwp_export_png',{'path':str(edited),'output':str(out/'rhwp')})
        for p in (out/'kordoc.png',next((out/'rhwp').glob('*.png'))):
            with Image.open(p) as im:im.verify()
        report['png']=True
    finally:
        for c in clients:c.close()
    spec={'version':1,'kind':'markdown','template':'report','markdown':'# 한글 설치 확인\n\n## 확인 내용\n\n- 가상 문서 생성 완료\n','output':'skill.hwpx','quality':{'hancom':'off','required_text':['가상 문서 생성 완료']}}
    specfile=out/'sample.json'
    specfile.write_text(json.dumps(spec,ensure_ascii=False),encoding='utf8')
    run(skill/'one_shot.py',specfile,'--report',out/'quality.json')
    q=json.loads((out/'quality.json').read_text('utf8'))
    need(q['published'] and q['ok'],'one_shot failed')
    report['one_shot']=True
    # Exercise the same handoff under a private fixture, without populating real input/output.
    import shutil
    demo=out/'handoff'
    (demo/'tools').mkdir(parents=True)
    helper=demo/'tools/chat.py'
    shutil.copyfile(tools/'chat.py', helper)
    ticket=json.loads(run(helper,'begin',source,source))
    need(len(set(ticket['inputs']))==2 and all(sha(Path(p))==initial for p in ticket['inputs']),'Attachment intake failed')
    actual=json.loads(run(helper,'review',ticket['job']))
    need(len(actual['documents'])==2 and not actual['needs_host_read'],'Source review failed')
    shutil.copyfile(edited,Path(ticket['work'])/'final.hwpx')
    result=json.loads(run(helper,'finish',ticket['job'],'--no-preview','final.hwpx'))
    need(len(result['attachments'])==1 and sha(Path(result['attachments'][0]))==sha(edited),'Chat delivery preparation failed')
    rev=json.loads(run(helper,'revise',ticket['job']))
    need(rev['source']['folder']=='output' and sha(Path(rev['inputs'][0]))==sha(edited),'Revision failed')
    report['source_review']='passed'
    report['chat_files']='passed'
    report['chat_ui']='unverified'
    report['core']='passed'
    if '--no-native' in sys.argv:
        report['native_note']='skipped by request'
        return
    name,msg=runpy.run_path(str(tools/'configure-native.py'))['configure']()
    if not name:
        report['native_note']=msg
        return
    report['hancom']='failed'
    native=tools/'hwp-native.py'
    hwp=out/'sample.hwp'
    pdf=out/'sample.pdf'
    need(json.loads(run(native,edited,hwp)).get('reopened'),'HWP reopen failed')
    run(native,hwp,pdf)
    need(pdf.read_bytes().startswith(b'%PDF'),'PDF output failed')
    run(skill/'render_hwpx.py',edited,'--output-dir',out/'native','--expected-pages','1')
    with Image.open(out/'native/page-0001.png') as im:im.verify()
    run(tools/'preview.py',hwp,pdf,'--test')
    report['hancom']='passed'
try:
    smoke()
except Exception as exc:
    report['error']=str(exc)
    traceback.print_exc()
finally:
    result=json.dumps(report,ensure_ascii=False,indent=2)
    (out/'result.json').write_text(result,encoding='utf8')
    (h/'health.json').write_text(result,encoding='utf8')
    print(result,flush=True)
sys.exit(1 if report['core']!='passed' else 3 if report['hancom']=='failed' else 0)

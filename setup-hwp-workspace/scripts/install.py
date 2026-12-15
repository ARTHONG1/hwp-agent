"""Install a private Windows x64 workspace. Standard library only."""
from pathlib import Path
import runpy, concurrent.futures, hashlib, json, os, shutil, subprocess, sys, tempfile, time, urllib.request, zipfile

ASSETS = Path(__file__).resolve().parents[1]/'assets'
ARCHIVES = {
 'node': ('https://nodejs.org/dist/v24.15.0/node-v24.15.0-win-x64.zip','cc5149eabd53779ce1e7bdc5401643622d0c7e6800ade18928a767e940bb0e62'),
 'rhwp': ('https://github.com/edwardkim/rhwp/releases/download/v0.9.0/rhwp-v0.9.0-windows-x86_64.zip','72a0c7122a07c46bd67872688057f99ff60c5240333c72ca8b4c5c5b6884ef6f'),
 'skill': ('https://codeload.github.com/jkf87/hwpx-skill/zip/ba90fc5ae15f4aead8dab4f9d69d4830b9569859','0667489807d21785a03c036a658d562afb120d77cca13de3b93e37f326095445')
}
def write(p,s):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(s,encoding='utf-8',newline='\r\n' if p.suffix=='.cmd' else '\n')

def unpack(box,name,dest,strip=False):
    with zipfile.ZipFile(box/(name+'.zip')) as z:
        for m in z.infolist():
            if strip:m.filename=m.filename.partition('/')[2]
            if m.filename:z.extract(m,dest)

def fetch(base,name):
    url,digest=ARCHIVES[name]
    file=base/(name+'.zip')
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=90) as src,file.open('wb') as dst:
                shutil.copyfileobj(src,dst)
            break
        except OSError:
            if attempt==2:raise
            time.sleep(2**attempt)
    if hashlib.sha256(file.read_bytes()).hexdigest()!=digest:
        raise ValueError('Checksum mismatch: '+name)
    print('Verified',name,flush=True)

def patch_skill(sd):
    worker=sd/'scripts/hancom_worker.py'
    t=worker.read_text('utf8')
    guard='    if pdf and pdf.exists():\n        return dict(ok=False, status="failed", unavailable=False, message="Choose a new PDF path.")\n'
    for line in ['    if not path.is_file():','    if pdf and (pdf.suffix.lower() != ".pdf" or pdf.resolve() == path.resolve()):']:
        if t.count(line)!=1:raise ValueError('Unexpected worker layout')
        t=t.replace(line,guard+line)
    t=t.replace('        hwp.RegisterModule("FilePathCheckDLL", "FilePathCheckerModule")','''        module = os.environ.get("HWP_FILEPATH_MODULE")
        if not module or not hwp.RegisterModule("FilePathCheckDLL", module):
            return dict(ok=False,status="not_run",unavailable=True,message="Hancom file-path module unavailable")''')
    if 'not hwp.RegisterModule(' not in t:raise ValueError('Worker patch failed')
    write(worker,t)
    # The same local PDF renderer also works on machines without Poppler.
    p=sd/'scripts/render_hwpx.py'
    t=p.read_text('utf8')
    t=t[:t.index('    poppler =')]+'    import pypdfium2 as pdfium\n'+t[t.index('    output.mkdir('):]
    t=t[:t.index('        subprocess.run(')]+'''        with pdfium.PdfDocument(str(pdf)) as doc:
            for i in range(len(doc)):
                page=doc[i]
                scale=1600/max(page.get_size())
                page.render(scale=scale).to_pil().save(output / f"page-{i+1:04d}.png")
                page.close()
'''+t[t.index('        report["page_images"]'):]
    write(p,t)
    p=sd/'SKILL.md'
    t=p.read_text('utf8').replace('Poppler가 없어도 한컴 네이티브 기능으로 자동 내보냄','이 설치본은 PDFium으로 PDF 페이지를 PNG로 변환')
    write(p,t.split('---',2)[-1].lstrip())
    p.rename(sd/'GUIDE.md')

def configs(root,final):
    h=final/'.hwp-tools'
    cfg={'kordoc':{'type':'stdio','command':str(h/'node/node.exe'),'args':[str(h/'kordoc/node_modules/kordoc/dist/cli.js'),'mcp']},
         'rhwp':{'type':'stdio','command':str(h/'rhwp-0.9.0/rhwp/rhwp.exe'),'args':['mcp-serve']}}
    def dump(v):return json.dumps(v,ensure_ascii=False,indent=2)
    write(root/'.vscode/mcp.json',dump({'servers':cfg}))
    items=[]
    for name,c in cfg.items():
        items.extend([f'[mcp_servers.{name}]','command = '+dump(c['command']),'args = '+dump(c['args']),'startup_timeout_sec = 45','tool_timeout_sec = 120'])
        if name=='rhwp':items.append('enabled_tools = '+(ASSETS/'rhwp-tools.json').read_text('utf8'))
        items.append('')
    write(root/'.codex/config.toml','\n'.join(items))

def install(final):
    if final.exists() and (not final.is_dir() or any(final.iterdir())):
        raise ValueError('Use a new empty directory')
    final.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(final.parent).free<2.5*1024**3:raise OSError('Need 2.5 GiB of free space')
    with tempfile.TemporaryDirectory(prefix='.hwps-',dir=final.parent,ignore_cleanup_errors=True) as temp:
        box=Path(temp)
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda n:fetch(box,n),ARCHIVES))
        root=final
        h=root/'.hwp-tools'
        root.mkdir(exist_ok=True)
        if any(root.iterdir()):raise ValueError('Target changed during setup')
        h.mkdir()
        for name in ['input','output','work','templates','tools','.agents/skills','.hwp-tools/kordoc']:
            (root/name).mkdir(parents=True,exist_ok=False)
        print('Extracting runtimes...',flush=True)
        unpack(box,'node',h/'node',True)
        unpack(box,'rhwp',h/'rhwp-0.9.0')
        skill=h/'hwpx'
        unpack(box,'skill',skill,True)
        patch_skill(skill)
        shutil.copytree(Path(sys.executable).parent,h/'python')
        py=h/'python/python.exe'
        node=h/'node/node.exe'
        for name in ['package.json','package-lock.json']:
            shutil.copyfile(ASSETS/name,h/'kordoc'/name)
        shutil.copyfile(ASSETS/'requirements.txt',h/'requirements.txt')
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(('PYTHON','PIP_','NODE_','NPM_CONFIG_'))}
        env.update(NPM_CONFIG_UPDATE_NOTIFIER='false',PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PIP_CONFIG_FILE=os.devnull)
        env['PATH']=str(node.parent)+os.pathsep+env.get('PATH','')
        def run(args,wd=root):
            subprocess.run(args,env=env,cwd=wd,check=True,timeout=900)
        print('Installing pinned wheels and npm packages...',flush=True)
        run([py,'-I','-B','-X','utf8','-m','pip','--isolated','--disable-pip-version-check','install','-q','--no-warn-script-location','--no-cache-dir','--no-compile','--only-binary=:all:','--require-hashes','-r',h/'requirements.txt'])
        run([node,h/'node/node_modules/npm/bin/npm-cli.js','ci','--no-fund','--no-audit','--ignore-scripts','--no-progress','--cache',box/'npm-cache','--userconfig',os.devnull,'--registry=https://registry.npmjs.org/'],h/'kordoc')
        for name in ['hwp-native.py','hwp-mcp-client.py','check.py','configure-native.py']:
            shutil.copyfile(ASSETS/name,root/'tools'/name)
        for name in ['AGENTS.md','index.html']:
            shutil.copyfile(ASSETS/name,root/name)
        shutil.copyfile(ASSETS/'preview.py',root/'tools/preview.py')
        write(root/'output/preview/current.js','window.PREVIEW=null;')
        write(root/'.gitignore','.hwp-tools/\nwork/\ninput/\noutput/\nOUTPUI/\n*.pyc\n__pycache__/\n.vscode/mcp.json\n.codex/config.toml\ntools/native.cmd\n')
        write(root/'tools/native.cmd','@set "HWP_FILEPATH_MODULE="\n')
        for name,cmd in {
            'hwp-python':'call "%~dp0native.cmd"\n"%~dp0..\\.hwp-tools\\python\\python.exe" -B -s -X utf8',
            'kordoc':'"%~dp0..\\.hwp-tools\\node\\node.exe" "%~dp0..\\.hwp-tools\\kordoc\\node_modules\\kordoc\\dist\\cli.js"',
            'rhwp':'"%~dp0..\\.hwp-tools\\rhwp-0.9.0\\rhwp\\rhwp.exe"',
            'check':'call "%~dp0hwp-python.cmd" "%~dp0check.py"',
            'preview':'call "%~dp0hwp-python.cmd" "%~dp0preview.py"'
        }.items():
            write(root/'tools'/(name+'.cmd'),'@echo off\nsetlocal DisableDelayedExpansion\nset "PYTHONHOME="\nset "PYTHONPATH="\nset "PYTHONNOUSERSITE=1"\nset "PYTHONUTF8=1"\nset "PYTHONDONTWRITEBYTECODE=1"\nset "PATH=%~dp0..\\.hwp-tools\\node;%PATH%"\n'+cmd+' %*\nexit /b %errorlevel%\n')
        configs(root,final)
        runpy.run_path(str(ASSETS.parent/'scripts/enable_chat.py'))['enable'](root)
        write(h/'setup.json',json.dumps({'format':1,'entry':'hwp-agent','release':'2.1.0','workspace':str(final),'python':'3.12.10','node':'24.15.0','kordoc':'4.24.63','rhwp':'0.9.0','archives':ARCHIVES,'patches':['hancom_worker: existing PDF protection, registered module','render_hwpx: PDFium']},ensure_ascii=False,indent=2))
    print('Verifying installed tools...',flush=True)
    run([final/'.hwp-tools/python/python.exe','-B','-s','-X','utf8',final/'tools/check.py'],final)

if __name__=='__main__':
    install(Path(sys.argv[1]).resolve())

"""Set up one private, user-writable VM workspace. No system installation."""
from pathlib import Path
import argparse, contextlib, hashlib, io, json, os, platform, runpy, shutil
import subprocess, sys, tarfile, tempfile, urllib.request

HERE = Path(__file__).resolve().parent
KIT = HERE / 'setup-hwp-workspace'
installer = runpy.run_path(str(KIT / 'scripts/install.py'))
LINUX = {
    'x86_64': '837910d858162537f3f04b35ae8f5ad65fb42cc8e3582b1e174ce605b6ac7952',
    'aarch64': '11b19a5e060621e517525b7818dc44d69dbf1cc16355fdf85f7e5a57f2e2c3ee',
}

def download(url, digest, dest):
    with urllib.request.urlopen(url, timeout=75) as source, dest.open('xb') as f:
        shutil.copyfileobj(source, f)
    if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
        raise ValueError('Checksum mismatch for '+dest.name)
    return dest

def native(root, tmp):
    tools = root/'.hwp-tools/rhwp-0.9.0'
    arch = platform.machine().lower()
    if sys.platform == 'win32' and arch in ('amd64','x86_64'):
        with contextlib.redirect_stdout(io.StringIO()):
            installer['fetch'](tmp,'rhwp')
        installer['unpack'](tmp,'rhwp',tools)
        exe = tools/'rhwp/rhwp.exe'
    elif sys.platform == 'linux' and arch in LINUX:
        url = 'https://github.com/edwardkim/rhwp/releases/download/v0.9.0/rhwp-v0.9.0-linux-'+arch+'.tar.gz'
        archive = download(url, LINUX[arch], tmp/'rhwp.tar.gz')
        exe = tools/'rhwp/rhwp'
        exe.parent.mkdir(parents=True)
        with tarfile.open(archive) as t:
            with t.extractfile('rhwp/rhwp') as f, exe.open('xb') as out:
                shutil.copyfileobj(f,out)
        exe.chmod(0o700)
        fonts = root/'.hwp-tools/fonts'
        fonts.mkdir()
        download('https://raw.githubusercontent.com/google/fonts/main/ofl/nanumgothic/NanumGothic-Regular.ttf',
                 '76f45ef4a6bcff344c837c95a7dcc26e017e38b5846d5ae0cdcb5b86be2e2d31', fonts/'NanumGothic.ttf')
    else:
        raise RuntimeError('No pinned RHWP build for this platform')
    subprocess.run([str(exe),'--help'],check=True,timeout=30,capture_output=True)
    return str(exe)

def authoring(root,tmp):
    with contextlib.redirect_stdout(io.StringIO()):
        installer['fetch'](tmp,'skill')
    skill = root/'.hwp-tools/hwpx'
    installer['unpack'](tmp,'skill',skill,True)
    installer['patch_skill'](skill)
    packages = root/'.hwp-tools/packages'
    deps = ['lxml>=4.9,<7','jsonschema>=4.18,<5','Pillow>=10,<14','pypdfium2>=4,<6']
    cmd = [sys.executable,'-m','pip','install','--disable-pip-version-check','--no-input',
           '--only-binary=:all:','--target',str(packages),*deps]
    subprocess.run(cmd,check=True,timeout=180,stdout=sys.stderr)
    return str(skill)

def setup():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',nargs='?',type=Path)
    parser.add_argument('--offline', action='store_true')
    args = parser.parse_args()
    root = args.directory or Path(tempfile.mkdtemp(prefix='hwp-agent-'))
    root = root.absolute()
    if root.exists() and (root.is_symlink() or any(root.iterdir())):
        parser.error('Choose a new or empty directory')
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    root = root.resolve()
    for d in ['input','output','work','tools','.agents/skills/hwp-agent']:
        (root/d).mkdir(parents=True)
    shutil.copyfile(HERE/'portable/agent.py',root/'tools/agent.py')
    shutil.copyfile(HERE/'docs/base.js',root/'tools/base.js')
    shutil.copyfile(HERE/'portable/GUIDE.md',root/'AGENTS.md')
    shutil.copyfile(HERE/'SKILL.md',root/'.agents/skills/hwp-agent/SKILL.md')
    shutil.copytree(HERE/'agents',root/'.agents/skills/hwp-agent/agents')
    shutil.copyfile(KIT/'assets/chat.py',root/'tools/chat.py')
    report = dict(workspace=str(root),agent=str(root/'tools/agent.py'),warnings=[],offline=args.offline)
    if not args.offline:
        with tempfile.TemporaryDirectory(dir=root/'work') as d:
            for key,func in [('rhwp',native),('skill',authoring)]:
                try:
                    report[key] = func(root,Path(d))
                except Exception as exc:
                    report['warnings'].append(key+' unavailable: '+str(exc))
    (root/'.hwp-tools').mkdir(exist_ok=True)
    (root/'.hwp-tools/session.json').write_text(json.dumps(report,ensure_ascii=False),encoding='utf-8')
    check = subprocess.run([sys.executable,report['agent'],'check'],capture_output=True,timeout=320)
    if check.returncode:
        raise RuntimeError(check.stdout.decode('utf8','replace')+check.stderr.decode('utf8','replace'))
    report['check'] = json.loads(check.stdout)
    (root/'.hwp-tools/ready.json').write_text(json.dumps(report,ensure_ascii=False),encoding='utf8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    setup()

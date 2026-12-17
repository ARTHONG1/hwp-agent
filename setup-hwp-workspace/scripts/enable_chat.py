"""Install a single entry point, retaining the legacy tool paths on upgrades."""
from pathlib import Path
import argparse, hashlib, json, os, tempfile

kit = Path(__file__).resolve().parents[1]
assets = kit/'assets'
legacy = {
    'hwpx': '6a5e84bd68d2aa09f7aeeb3181c6a4c3b7a54f9375f4ff7a970fc1f6b362ebf5',
    'hwp-chat': 'c32039a499c1557779785dab0f8b12d2d4d7709221db34658a7a37144b31ff42',
}
marker = '<!-- hwp-agent-v2.1 -->'
rule = marker+'''
## 한글 작업실

한글 문서에 관한 요청은 $hwp-agent 하나로 처리한다. 첨부 보관부터 완성본 전달까지 tools/CHAT.md를 따른다. 시작 도구가 이미 job과 inputs를 반환했으면 같은 작업에서 begin을 반복하지 않는다. 사용자가 파일을 따로 옮길 필요가 없도록 한다.
<!-- /hwp-agent -->'''

def normal(data):
    return data.replace(b'\r\n',b'\n')

# Only unmodified 2.1 files are upgraded automatically.
previous = {'CHAT.md': ['fe3d0531659f6d635cb45d96f361cb0b3a16120a3a7fab432de1699af4d21000',
             '1571642a2bb2d064e780efa41bf25ca3d5921078d087fa48852a2d6062d582d5'],
 'SKILL.md': ['4eebdcf245a23403781e553313faff85794f02a1e6792f3cdca76f603bb19ecf'],
 'chat.py': ['3bf68efc58353cc0330c6a82b3cde25a72ea317878b21a960a688c59065fe6e6'],
 'check.py': ['f86cbc80fd642f2bd83d60eaea682a26062607eccdbb422f0f1c7fbd935a2bc0']}

def enable(path):
    root = path.resolve(strict=True)
    agents = root/'AGENTS.md'
    skills = root/'.agents/skills'
    engine = root/'.hwp-tools/hwpx'
    if not (engine/'scripts/one_shot.py').is_file():
        engine = skills/'hwpx'
    if not all(p.is_file() for p in [agents,root/'tools/hwp-python.cmd',engine/'scripts/one_shot.py']):
        raise ValueError('Expected a trusted HWP workspace')
    old = {}
    for name,digest in legacy.items():
        path = skills/name/'SKILL.md'
        if path.exists():
            if path.resolve()!=path or hashlib.sha256(normal(path.read_bytes())).hexdigest()!=digest:
                raise ValueError('Custom skill preserved: '+name)
            old[path]=path.with_name('GUIDE.md')
    if not (engine/'GUIDE.md').is_file() and engine/'SKILL.md' not in old:
        raise ValueError('Authoring guide missing')
    primary = skills/'hwp-agent'
    manual = (assets/'CHAT.md').read_text('utf8').replace('.hwp-tools/hwpx',engine.relative_to(root).as_posix())
    targets = {root/'tools/chat.py':(assets/'chat.py').read_bytes(),
               root/'tools/CHAT.md':manual.encode('utf8'),
               primary/'SKILL.md':(kit.parent/'SKILL.md').read_bytes(),
               primary/'agents/openai.yaml':(kit.parent/'agents/openai.yaml').read_bytes()}
    diag=root/'tools/check.py'
    if diag.is_file() and hashlib.sha256(normal(diag.read_bytes())).hexdigest() in previous['check.py']:
        targets[diag]=(assets/'check.py').read_bytes()
    if any(p.resolve()!=p for p in [*targets,*old.values(),agents,root/'work']):
        raise ValueError('Unexpected linked path')
    upgrades={}
    for p,content in targets.items():
        if p.exists():
            current=p.read_bytes()
            if normal(current)!=normal(content):
                if hashlib.sha256(normal(current)).hexdigest() not in previous.get(p.name,()):
                    raise ValueError('Existing custom file preserved: '+p.name)
                upgrades[p]=current
    if any(p.exists() for p in old.values()):
        raise ValueError('A manual already exists, preserving both copies')
    before = agents.read_bytes()
    text = before.decode('utf-8-sig')
    if marker not in text:
        text = text.replace('.agents/skills/hwpx/SKILL.md','.agents/skills/hwpx/GUIDE.md')
        text = text.replace('.agents/skills/hwp-chat/SKILL.md','tools/CHAT.md')
        text = text.rstrip()+'\n\n'+rule+'\n'
    backup = None
    if old or upgrades or marker not in before.decode('utf-8-sig'):
        (root/'work').mkdir(exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix='before-hwp-agent-',dir=root/'work'))
        (backup/'AGENTS.md').write_bytes(before)
        for p in old:
            (backup/(p.parent.name+'.md.bak')).write_bytes(p.read_bytes())
        for p,current in upgrades.items():
            (backup/(p.relative_to(root).as_posix().replace('/','_')+'.bak')).write_bytes(current)
    for p,content in targets.items():
        if p in upgrades:
            if p.read_bytes()!=upgrades[p]:
                raise RuntimeError('Tool changed during upgrade')
            with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
                f.write(content)
            os.replace(f.name,p)
        elif not p.exists():
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as out:
                out.write(content)
    for p,guide in old.items():
        p.rename(guide)
    if marker not in before.decode('utf-8-sig'):
        with tempfile.NamedTemporaryFile(dir=root,delete=False) as f:
            f.write(text.encode('utf8'))
        if agents.read_bytes()!=before:
            raise RuntimeError('Workspace rules changed during installation')
        os.replace(f.name,agents)
    return {'skill':'hwp-agent','workspace':str(root),'backup':str(backup) if backup else None}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace',type=Path)
    print(json.dumps(enable(parser.parse_args().workspace),ensure_ascii=False))

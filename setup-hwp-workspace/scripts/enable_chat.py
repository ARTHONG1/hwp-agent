"""Enable the attachment handoff in an installed workspace, preserving existing rules."""
from pathlib import Path
import argparse, json, os, tempfile

assets=Path(__file__).resolve().parents[1]/'assets'
marker='<!-- hwp-chat-v1.1 -->'
rule=marker+'''
## 채팅 첨부와 결과 전달

사용자가 채팅에 파일을 첨부하거나 문서 생성·수정·변환·재전달을 지시하면 .agents/skills/hwp-chat/SKILL.md를 먼저 읽고 따른다. 채팅에 공개된 이번 첨부만 tools/chat.py begin으로 먼저 받아 input에 보관한다. 사용자에게 input으로 옮기라고 하지 않는다. 이번 job의 work에서 작업하고 검증한 완성본만 finish로 output에 저장한다. 같은 대화에 실제 파일 또는 열리는 링크와 가능한 첫 장을 보여 준다. 호스트의 접근·첨부 권한이 없으면 실제로 수행한 범위만 알린다.
<!-- /hwp-chat -->'''

def enable(path):
    root=path.resolve(strict=True)
    if not all((root/item).is_file() for item in ['tools/hwp-python.cmd','.agents/skills/hwpx/SKILL.md','AGENTS.md']):
        raise ValueError('Expected an installed HWP workspace')
    targets={root/'tools/chat.py':(assets/'chat.py').read_bytes(),
             root/'.agents/skills/hwp-chat/SKILL.md':(assets/'chat-skill.md').read_bytes()}
    agents=root/'AGENTS.md'
    if any(p.resolve()!=p for p in [*targets,agents,root/'work']):
        raise ValueError('Unexpected linked paths')
    for p,content in targets.items():
        if p.exists() and p.read_bytes().replace(b'\r\n', b'\n')!=content.replace(b'\r\n', b'\n'):
            raise ValueError(f'Existing custom file preserved: {p.name}')
    before=agents.read_bytes()
    changed=marker not in before.decode('utf-8-sig')
    for p,content in targets.items():
        if not p.exists():
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:f.write(content)
    backup=None
    if changed:
        work=root/'work'
        work.mkdir(exist_ok=True)
        backup=Path(tempfile.mkdtemp(prefix='chat-backup-',dir=work))/'AGENTS.md'
        backup.write_bytes(before)
        with tempfile.NamedTemporaryFile(dir=root,delete=False) as f:
            f.write(before+b'\n\n'+rule.encode('utf-8')+b'\n')
        if agents.read_bytes()!=before:raise RuntimeError('AGENTS.md changed during installation')
        os.replace(f.name,agents)
    return {'hwp_chat':'enabled','workspace':str(root),'instructions_backup':str(backup) if backup else None}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace',type=Path)
    print(json.dumps(enable(parser.parse_args().workspace),ensure_ascii=False))

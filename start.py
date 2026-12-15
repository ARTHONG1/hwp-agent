"""Prepare one workspace and accept this request's attachments in the same call."""
import argparse
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent

def run(*args):
    result = subprocess.run([sys.executable, '-B', '-X', 'utf8', *args],
                            stdout=subprocess.PIPE, timeout=600)
    if result.returncode:
        raise ValueError(result.stdout.decode('utf8','replace')[-1000:] or 'Workspace preparation failed')
    return json.loads(result.stdout)

def start():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace',type=Path)
    parser.add_argument('--windows',action='store_true',help=argparse.SUPPRESS)
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('files',type=Path,nargs='*')
    args = parser.parse_args()
    for file in args.files:
        if not file.is_file() or file.is_symlink():
            parser.error('Expected a regular attachment')
    target = args.workspace
    if target and target.is_symlink():
        parser.error('Choose an unlinked directory')
    root = target.resolve() if target else None
    warnings = []
    if args.windows:
        if not root or not (root/'.hwp-tools/setup.json').is_file():
            parser.error('Use start.ps1 on the Windows PC')
        runpy.run_path(str(HERE/'setup-hwp-workspace/scripts/enable_chat.py'))['enable'](root)
        agent = root/'tools/chat.py'
        health = root/'.hwp-tools/health.json'
        if health.is_file():
            check = json.loads(health.read_text('utf8'))
            if check.get('core')!='passed':
                parser.error('Workspace needs repair. Run tools/check.cmd')
            if check.get('hancom')!='passed':
                warnings.append('Hancom output not verified. Check the workspace report.')
    else:
        marker = root/'.hwp-tools/ready.json' if root else None
        if marker and marker.is_file():
            state = json.loads(marker.read_text('utf8'))
            if state['workspace']!=str(root):
                parser.error('Workspace location changed')
        else:
            state = run(HERE/'vm.py',*([root] if root else []),*(['--offline'] if args.offline else []))
            root = Path(state['workspace'])
        warnings = state['warnings']
        agent = root/'tools/agent.py'
    receipt = run(agent,'begin','--',*args.files)
    receipt.update(workspace=str(root),agent=str(agent),warnings=warnings)
    return receipt

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    print(json.dumps(start(),ensure_ascii=False,indent=2))

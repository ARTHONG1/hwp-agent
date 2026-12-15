"""Export a copy through installed Hancom; never attach to user documents."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent

def worker(source: Path, target: Path):
    import pythoncom
    import win32com.client
    import winreg
    pythoncom.CoInitialize()
    hwp = None
    try:
        hwp = win32com.client.DispatchEx('HWPFrame.HwpObject')
        hwp.XHwpWindows.Item(0).Visible = False
        registered = False
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\HNC\HwpAutomation\Modules') as key:
            for i in range(winreg.QueryInfoKey(key)[1]):
                name, location, _ = winreg.EnumValue(key, i)
                if name == os.environ.get('HWP_FILEPATH_MODULE') and isinstance(location, str) and Path(location).is_file():
                    if hwp.RegisterModule('FilePathCheckDLL', name):
                        registered = True
                        break
        if not registered:
            raise RuntimeError('No working pre-registered Hancom file-path module; no registry changes performed')
        fmt = {'.hwp': 'HWP', '.hwpx': 'HWPX'}[source.suffix.lower()]
        if not hwp.Open(str(source), fmt, ''):
            raise RuntimeError('Hancom Open returned false')
        source_pages = int(hwp.PageCount)
        output_format = {'.hwp': 'HWP', '.hwpx': 'HWPX', '.pdf': 'PDF'}[target.suffix.lower()]
        if not hwp.SaveAs(str(target), output_format, '') or not target.is_file():
            raise RuntimeError('Hancom SaveAs did not produce the requested file')
        reopened = None
        if target.suffix.lower() in ('.hwp', '.hwpx'):
            reopened = bool(hwp.Open(str(target), output_format, ''))
            if not reopened:
                raise RuntimeError('Saved document failed to reopen')
        return {'ok': True, 'pages': source_pages, 'output': str(target), 'reopened': reopened,
                'bytes': target.stat().st_size, 'engine': 'Hancom COM'}
    finally:
        if hwp is not None:
            hwp.Quit()
        pythoncom.CoUninitialize()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    source, target = args.source.resolve(), args.output.resolve()
    if not source.is_file() or source.suffix.lower() not in ('.hwp', '.hwpx'):
        raise ValueError('Expected an existing .hwp or .hwpx source')
    if source == target or target.exists() or target.suffix.lower() not in ('.hwp', '.hwpx', '.pdf'):
        raise ValueError('Choose a new .hwp, .hwpx or .pdf output path distinct from the source')
    target.parent.mkdir(parents=True, exist_ok=True)
    if args.worker:
        print(json.dumps(worker(source, target), ensure_ascii=False))
        return
    try:
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()), str(source), str(target), '--worker'],
            capture_output=True, text=True, encoding='utf-8', timeout=50,
            env={**os.environ, 'PYTHONUTF8': '1'}, creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or result.stdout.strip())
        print(result.stdout.strip())
    except subprocess.TimeoutExpired:
        print(json.dumps({'ok': False, 'status': 'timeout', 'message': 'Independent Hancom worker timed out; user processes were not terminated; COM cleanup not confirmed'}, ensure_ascii=False))
        sys.exit(2)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except Exception as exc:
        print(json.dumps({'ok': False, 'message': str(exc)}, ensure_ascii=False))
        sys.exit(1)

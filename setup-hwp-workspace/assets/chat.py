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

def begin(paths):
    files = [regular(p) for p in paths]
    job = datetime.date.today().strftime('%Y%m%d-') + secrets.token_hex(6)
    work = folder(ROOT/'work'/'chat'/job)
    inputs = folder(ROOT/'input'/job)
    items = [copy(p, inputs) for p in files]
    save(work/'input.json', {'job':job, 'inputs':items})
    return info(job)

def verify(path, record):
    check(Path(record['name']).name == record['name'], 'Invalid file name')
    target = path / record['name']
    check(regular(target) == target and sha(target) == record['sha256'],
          'File changed since handoff: '+target.name)
    return str(target)

def info(job):
    check(re.fullmatch(JOB, job), 'Invalid job ID')
    work = ROOT/'work'/'chat'/job
    inputs = ROOT/'input'/job
    output = ROOT/'output'/job
    check(all(p.resolve()==p for p in (work, inputs, output)), 'Linked directory not allowed')
    data = read(work/'input.json')
    check(data['job']==job, 'Job mismatch')
    response = {'job':job,'work':str(work),'inputs':[verify(inputs,i) for i in data['inputs']]}
    if (work/'result.json').exists():
        receipt = read(work/'result.json')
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
    candidates = []
    for p in paths:
        check(not p.is_absolute() and '..' not in p.parts, 'Use a path relative to this job')
        source = regular(work/p)
        check(work in source.parents and source != work/'input.json', 'Expected a result from this job')
        validate(source)
        candidates.append(source)
    receipt = {'files':[], 'previews':[], 'warnings':[]}
    with tempfile.TemporaryDirectory(dir=work) as folder_name:
        stage = Path(folder_name)
        for index,source in enumerate(candidates,1):
            item = copy(source, stage)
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
    end=sub.add_parser('finish')
    end.add_argument('job')
    end.add_argument('files',nargs='+',type=Path)
    end.add_argument('--no-preview',action='store_true')
    args=parser.parse_args()
    if args.cmd=='begin':return begin(args.files)
    if args.cmd=='status':return info(args.job)
    return finish(args.job,args.files,not args.no_preview)

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        print(json.dumps(main(),ensure_ascii=False,indent=2))
    except Exception as e:
        print(json.dumps({'error':str(e)},ensure_ascii=False))
        sys.exit(1)

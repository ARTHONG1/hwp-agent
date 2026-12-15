"""Link an explicit HWP/HWPX and its PDF. No automatic publication of private files."""
from pathlib import Path
import argparse,json,os,tempfile,hashlib,shutil
from urllib.parse import quote
import pypdfium2 as pdfium
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('doc',type=Path)
p.add_argument('pdf',type=Path,nargs='?')
p.add_argument('--test',action='store_true')
a=p.parse_args()
doc=a.doc.resolve()
pdf=(a.pdf or doc.with_suffix('.pdf')).resolve()
base=doc.parent if a.test else root/'output'
if a.test and not base.is_relative_to(root/'work'):p.error('test only under work/')
if not all(x.is_file() and x.is_relative_to(base) for x in (doc,pdf)):p.error('Use files in output/')
if doc.suffix.lower() not in ('.hwp','.hwpx') or pdf.suffix.lower()!='.pdf':p.error('Expected HWP/HWPX and PDF')
if pdf.stat().st_mtime_ns<doc.stat().st_mtime_ns:p.error('PDF is older. First export a new PDF from this exact version.')
def digest(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def url(x):return quote(x.relative_to(root).as_posix())
folder=base/'preview'
folder.mkdir(exist_ok=True)
pages=Path(tempfile.mkdtemp(dir=folder,prefix='pages-'))
entry=dict(title=doc.name,doc=url(doc),pdf=url(pdf),pages=[],doc_sha256=digest(doc),pdf_sha256=digest(pdf))
with pdfium.PdfDocument(str(pdf)) as pdfdoc:
    for i in range(len(pdfdoc)):
        page=pdfdoc[i]
        path=pages/f'p{i+1:04d}.png'
        page.render(scale=1600/max(page.get_size())).to_pil().save(path)
        page.close()
        entry['pages'].append(url(path))
if not entry['pages'] or digest(doc)!=entry['doc_sha256'] or digest(pdf)!=entry['pdf_sha256']:raise ValueError('Empty or changed input')
tmp=pages/'entry.tmp'
tmp.write_text('window.PREVIEW='+json.dumps(entry,ensure_ascii=True)+';',encoding='utf8')
os.replace(tmp,folder/'current.js')
print('Preview ready:',len(entry['pages']))

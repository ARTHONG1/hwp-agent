"""Exercise a clean installation and the agent's complete local file lifecycle."""
from pathlib import Path
import json, subprocess, sys, tempfile

repo = Path(__file__).resolve().parents[1]

def call(*args, fail=False):
    r = subprocess.run([sys.executable,*args], stdout=subprocess.PIPE,timeout=450)
    if bool(r.returncode)!=fail:
        raise RuntimeError(r.stdout.decode('utf8','replace')[-1600:])
    return json.loads(r.stdout)

def test(root):
    offline = '--offline' in sys.argv
    installed = call(repo/'vm.py',root/'한글 작업실',*(['--offline'] if offline else []))
    print(installed['check'],installed['warnings'],flush=True)
    assert installed['check']['hwpx']=='passed'
    if not offline:
        assert installed['check']['one_shot']==installed['check']['png_pdf']=='passed'
    agent = installed['agent']
    a = call(agent,'begin')
    spec = {'title':'독서 모임','body':'## 장소\n도서관'}
    if not offline:
        spec = dict(version=1,kind='markdown',template='report',
                    markdown='# 독서 모임\n\n| 항목 | 장소 |\n|---|---|\n| 모임 | 도서관 |\n',
                    quality={'required_text':['도서관']})
    (Path(a['work'])/'spec.json').write_text(json.dumps(spec),encoding='utf8')
    call(agent,'build',a['job'],'spec.json','안내.hwpx')
    doc = call(agent,'finish',a['job'],'안내.hwpx')['attachments'][0]
    b = call(agent,'begin','--',doc,doc)
    assert len(set(b['inputs']))==2
    j = b['job']
    src = call(agent,'inspect',j,'0')
    row = next(r for r in src if r['text']=='도서관')
    assert offline or 'col' in row
    c = Path(b['work'])/'edit.json'
    c.write_text(json.dumps([[row['id'],'다른 장소','강당']]),encoding='utf8')
    call(agent,'edit',j,'0','edit.json','결과.hwpx',fail=True)
    c.write_text(json.dumps([[row['id'],'도서관','강당']]),encoding='utf8')
    call(agent,'edit',j,'0','edit.json','결과.hwpx')
    assert call(agent,'inspect',j,'결과.hwpx')[row['id']]['text']=='강당'
    outputs = ['결과.hwpx']
    if not offline:
        call(agent,'pdf',j,'결과.hwpx','결과.pdf')
        outputs.append('결과.pdf')
    result = call(agent,'finish',j,'--',*outputs)
    assert len(result['attachments'])==len(outputs)
    assert offline or len(result['previews'])==2, result['warnings']
    assert call(agent,'status',j)==result
    assert Path(doc).read_bytes()==Path(b['inputs'][0]).read_bytes()
    call(agent,'finish',j,'결과.hwpx',fail=True)
    print('Attachment, editing, readback and delivery checks passed.')

with tempfile.TemporaryDirectory() as folder:
    test(Path(folder))

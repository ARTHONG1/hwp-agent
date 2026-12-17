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
    assert list(repo.rglob('SKILL.md'))==[repo/'SKILL.md']
    folder = root/'한글 작업실'
    first = call(repo/'start.py','--workspace',folder,*(['--offline'] if offline else []))
    assert first['inputs']==[]
    assert list(folder.rglob('SKILL.md'))==[folder/'.agents/skills/hwp-agent/SKILL.md']
    installed = json.loads((folder/'.hwp-tools/ready.json').read_text('utf8'))
    print(installed['check'],installed['warnings'],flush=True)
    assert installed['check']['hwpx']=='passed'
    if not offline:
        assert installed['check']['one_shot']==installed['check']['png_pdf']=='passed'
    agent = installed['agent']
    a = first
    spec = {'title':'독서 모임','body':'## 장소\n도서관'}
    if not offline:
        spec = dict(version=1,kind='markdown',template='report',
                    markdown='# 독서 모임\n\n| 항목 | 장소 |\n|---|---|\n| 모임 | 도서관 |\n',
                    quality={'required_text':['도서관']})
    (Path(a['work'])/'spec.json').write_text(json.dumps(spec),encoding='utf8')
    call(agent,'build',a['job'],'spec.json','안내.hwpx')
    doc = call(agent,'finish',a['job'],'안내.hwpx')['attachments'][0]
    b = call(repo/'start.py','--workspace',folder,'--',doc,doc)
    assert b['job']!=a['job'] and b['agent']==first['agent']
    assert len(set(b['inputs']))==2
    j = b['job']
    report=call(agent,'review',j)
    assert len(report['documents'])==2 and not report['needs_host_read']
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
    form = repo/'docs/sample.hwpx'
    t = call(agent,'begin','--',form)
    ambiguous=call(agent,'begin',doc,form)
    call(agent,'revise',ambiguous['job'],fail=True)
    assert call(agent,'revise',b['job'])['source']['name']=='결과.hwpx'
    original=call(agent,'review',t['job'])
    assert any(r['text']=='테스트학교' for r in original['documents'][0]['paragraphs'])
    edits = []
    for row in call(agent,'inspect',t['job'],'0'):
        if row.get('col')==1 and row['row'] in (1,2):
            edits.append([row['id'],row['text'],{1:'가상학교',2:'검증완료'}[row['row']]])
    assert len(edits)==2
    (Path(t['work'])/'form.json').write_text(json.dumps(edits),encoding='utf8')
    call(agent,'edit',t['job'],'0','form.json','테스트.hwpx')
    cells = [r['text'] for r in call(agent,'inspect',t['job'],'테스트.hwpx') if 'table' in r]
    assert cells==['항목','값','기관','가상학교','상태','검증완료']
    call(agent,'finish',t['job'],'테스트.hwpx')
    # A revision must start from the verified output, even when a newer job exists.
    other=call(agent,'begin',doc)
    revision=call(agent,'revise',t['job'],'--',doc)
    assert revision['source']['folder']=='output' and len(revision['inputs'])==2
    assert Path(revision['inputs'][0]).read_bytes()==Path(call(agent,'status',t['job'])['attachments'][0]).read_bytes()
    rj=revision['job']
    work=Path(revision['work'])
    (work/'edits.json').write_text('[]',encoding='utf8')
    (work/'bypass.hwpx').write_bytes(form.read_bytes())
    assert 'review' in call(agent,'finish',rj,'bypass.hwpx',fail=True)['error']
    assert 'review' in call(agent,'edit',rj,'0','edits.json','x.hwpx',fail=True)['error']
    reviewed=call(agent,'review',rj)
    rows=reviewed['documents'][0]['paragraphs']
    assert '가상학교' in [r['text'] for r in rows] and '테스트학교' not in [r['text'] for r in rows]
    out=call(agent,'review',t['job'],'--output')
    assert out['documents'][0]['paragraphs']==rows
    call(agent,'edit',rj,'0','edits.json','x.hwpx')
    chosen=call(agent,'revise','--input','0',t['job'])
    assert Path(chosen['inputs'][0]).read_bytes()==form.read_bytes()
    # Alter only synthetic temporary fixtures.
    Path(revision['inputs'][0]).write_bytes(form.read_bytes())
    call(agent,'finish',rj,'x.hwpx',fail=True)
    call(agent,'review',rj,fail=True)
    stale=Path(out['documents'][0]['path'])
    stale.write_bytes(form.read_bytes())
    call(agent,'revise',t['job'],fail=True)
    stale.unlink()
    call(agent,'revise',t['job'],fail=True)
    call(agent,'review',t['job'],'--output',fail=True)
    assert not (folder/'output'/rj).exists()
    print('Attachment, reading, editing, delivery, revision and mismatch checks passed.')

with tempfile.TemporaryDirectory() as folder:
    test(Path(folder))

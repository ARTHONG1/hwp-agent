'use strict';
const el=id=>document.getElementById(id);
const title=el('title'),body=el('body'),statusLine=el('status'),save=el('save');
const utf8=new TextEncoder();
const table=Array.from({length:256},(_,n)=>{
  for(let i=0;i<8;i++) n=n&1 ? (n>>>1)^0xedb88320 : n>>>1;
  return n>>>0;
});
function crc32(data){
  let n=-1;
  for(const x of data)n=(n>>>8)^table[(n^x)&255];
  return (n^-1)>>>0;
}
// ZIP, STORE method. HWPX requires mimetype at the first offset.
function zip(entries){
  const files=[],directory=[];
  let offset=0,dirBytes=0;
  const u16=n=>[n&255,(n>>>8)&255];
  const u32=n=>[...u16(n),...u16(n>>>16)];
  for(const [path,content] of Object.entries(entries)){
    const name=utf8.encode(path),data=typeof content==='string'?utf8.encode(content):content,len=data.length;
    const info=[...u16(20),...u16(2048),0,0,0,0,...u16(10273),
      ...u32(crc32(data)),...u32(len),...u32(len),...u16(name.length),0,0];
    const head=new Uint8Array([80,75,3,4,...info,...name]);
    const record=new Uint8Array([80,75,1,2,20,0,...info,0,0,0,0,0,0,0,0,0,0,...u32(offset),...name]);
    files.push(head,data);directory.push(record);
    offset+=head.length+len;dirBytes+=record.length;
  }
  const count=u16(directory.length);
  const end=new Uint8Array([80,75,5,6,0,0,0,0,...count,...count,...u32(dirBytes),...u32(offset),0,0]);
  return new Blob([...files,...directory,end],{type:'application/hwp+zip'});
}
function xml(s){
  if(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/u.test(s))throw Error('제어 문자를 제거한 뒤 다시 시도하세요.');
  return s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
}
function lines(){
  return body.value.split('\n').map(t=>({heading:t.startsWith('## '),text:t.replace(/^## /,'')}));
}
function makeFile(){
  let id=1000000002;
  function para(text,p,c){
    return '<hp:p id="'+id+++'" paraPrIDRef="'+p+'" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0"><hp:run charPrIDRef="'+c+'"><hp:t>'+xml(text)+'</hp:t></hp:run></hp:p>';
  }
  const name=title.value.trim(),rows=lines();
  const files={...base};
  files['Contents/content.hpf']=files['Contents/content.hpf'].replace('__TITLE__',()=>xml(name));
  files['Contents/section0.xml']+=para(name,28,7)+para('',29,0)+rows.map(r=>r.heading?para(r.text,29,8):para(r.text,24,0)).join('')+'</hs:sec>';
  files['Preview/PrvText.txt']=[name,...rows.map(r=>r.text)].join('\r\n');
  return zip(files);
}
function refresh(){
  const name=title.value.trim();
  save.disabled=!name||!body.value.trim()||typeof base==='undefined';
  el('newPng').disabled=el('newPdf').disabled=save.disabled;
  el('heading').textContent=name||'문서 제목';
  el('count').textContent=body.value.length.toLocaleString('ko-KR')+'자';
  const paper=el('paper');
  paper.replaceChildren();
  if(!body.value)paper.textContent='입력한 내용이 여기에 표시됩니다.';
  else for(const r of lines()){
    const elem=document.createElement(r.heading?'b':'span');
    elem.textContent=r.text+'\n';paper.append(elem);
  }
  statusLine.textContent=typeof base==='undefined'?'서식을 불러오지 못했습니다. 페이지를 다시 열어 주세요.':save.disabled?'제목과 본문을 모두 입력해 주세요.':'한글에서 편집 가능한 파일로 저장합니다.';
}
el('example').onclick=()=>{
  if((title.value||body.value)&&!confirm('작성 중인 내용을 예시로 바꿀까요?'))return;
  title.value='독서 모임 안내';
  body.value='함께 읽고 싶은 책을 한 권 골라 소개해 주세요.\n\n## 준비물\n소개할 책 한 권과 기억에 남는 문장\n\n## 진행 순서\n1. 서로 인사하기\n2. 책 소개하기\n3. 함께 읽을 책 정하기';
  refresh();
};
save.onclick=()=>{
  try{
    const link=document.createElement('a');
    let name=Array.from(title.value.trim().replace(/[\\/:*?"<>|]/g,'_')).slice(0,72).join('').replace(/[. ]+$/,'');
    if(/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)/i.test(name))name='문서_'+name;
    link.download=(name||'문서')+'.hwpx';
    link.href=URL.createObjectURL(makeFile());
    document.body.append(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(link.href),60000);
    statusLine.textContent='다운로드를 요청했습니다. 다운로드 목록에서 '+link.download+' 파일을 확인하세요.';
  }catch(e){statusLine.textContent='저장 실패 · '+e.message}
};
for(const x of [title,body])x.addEventListener('input',refresh);
refresh();

el('copyPrompt').onclick=async()=>{
  try{
    await navigator.clipboard.writeText(el('prompt').textContent);
    el('copyPrompt').textContent='복사했습니다';
  }catch{
    const r=document.createRange();
    r.selectNodeContents(el('prompt'));
    const selection=window.getSelection();
    selection.removeAllRanges();
    selection.addRange(r);
    el('copyPrompt').textContent='선택한 문구를 복사하세요';
  }
};

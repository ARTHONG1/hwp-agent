import init, { HwpDocument } from './rhwp/rhwp.js';

const $ = id => document.getElementById(id);
const decoder = new TextDecoder('utf-8',{fatal:true});
const meter = document.createElement('canvas').getContext('2d');
globalThis.measureTextWidth = (font,text) => {
  meter.font = font;
  return meter.measureText(text).width;
};
let ready;
async function openDoc(bytes) {
  ready ??= init();
  await ready;
  return new HwpDocument(bytes);
}
function need(ok,message='지원하지 않거나 손상된 문서입니다.') {
  if(!ok) throw Error(message);
}

// Read parts in memory. Never extract user-controlled paths onto a filesystem.
async function unpack(bytes) {
  const v = new DataView(bytes.buffer,bytes.byteOffset,bytes.length);
  const u16 = p => v.getUint16(p,true), u32 = p => v.getUint32(p,true);
  let end = bytes.length-22;
  while(end>=0 && end>=bytes.length-65557 && u32(end)!==0x06054b50) end--;
  need(end>=0 && u32(end)===0x06054b50);
  const count = u16(end+10), files = Object.create(null);
  let at = u32(end+16), budget = 48*1024*1024;
  need(count<=1800,'파일 내부 항목이 너무 많습니다.');
  for(let i=0;i<count;i++){
    need(u32(at)===0x02014b50 && !(u16(at+8)&1));
    const len = u16(at+28), name = decoder.decode(bytes.slice(at+46,at+46+len));
    const local = u32(at+42), raw = u32(at+24), size = u32(at+20), method = u16(at+10);
    need(u32(local)===0x04034b50 && !(name in files) && !name.startsWith('/') &&
         !name.split('/').includes('..') && !name.includes('\\') && !name.includes('\0'));
    const start = local+30+u16(local+26)+u16(local+28);
    need(start+size<=end && (method===0 || method===8) && raw<=budget);
    budget -= raw;
    let data = bytes.subarray(start,start+size);
    if(method===8){
      const stream = new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
      const reader = stream.getReader();
      data = new Uint8Array(raw);
      let n = 0;
      try {
        while(true){
          const part = await reader.read();
          if(part.done) break;
          data.set(part.value,n);
          n += part.value.length;
        }
        need(n===raw);
      } finally { await reader.cancel(); }
    }
    need(data.length===raw && crc32(data)===u32(at+16));
    files[name] = data;
    at += 46+len+u16(at+30)+u16(at+32);
  }
  need(files.mimetype && decoder.decode(files.mimetype).trim()==='application/hwp+zip' && files['Contents/section0.xml']);
  return {mimetype:files.mimetype,...files};
}

const kids = (e,n) => [...e.children].filter(x=>x.localName===n);
const all = (e,n) => [...e.getElementsByTagNameNS('*',n)];
function scan(files) {
  const rows = [];
  const sections = Object.keys(files).filter(n=>/^Contents\/section\d+\.xml$/.test(n))
    .sort((a,b)=>a.localeCompare(b,'en',{numeric:true}));
  for(const name of sections){
    const xml = decoder.decode(files[name]);
    need(!/<!DOCTYPE/i.test(xml));
    const doc = new DOMParser().parseFromString(xml,'application/xml');
    need(!all(doc,'parsererror').length);
    const tables = all(doc,'tbl');
    for(const p of all(doc,'p')){
      const runs = kids(p,'run'), ts = runs.flatMap(r=>kids(r,'t'));
      const text = ts.map(t=>t.textContent).join('');
      let cell = p.parentElement;
      while(cell && cell.localName!=='tc') cell = cell.parentElement;
      const canEdit = runs.length>0 && runs.every(r=>[...r.children].every(t=>t.localName==='t' && !t.children.length))
        && cell?.getAttribute('protect')!=='1' && !/[\r\n]/.test(text);
      if(!text && !canEdit) continue;
      let label = '문단 '+(rows.length+1);
      if(cell) {
        const addr = kids(cell,'cellAddr')[0];
        let tbl = cell.parentElement;
        while(tbl && tbl.localName!=='tbl') tbl = tbl.parentElement;
        label = '표 '+(1+tables.indexOf(tbl))+' · '+(1+Number(addr.getAttribute('rowAddr')))+'행 '+
          (1+Number(addr.getAttribute('colAddr')))+'열';
      }
      if(sections.length>1) label = (sections.indexOf(name)+1)+'구역 · '+label;
      rows.push({name,doc,p,runs,ts,text,canEdit,label});
      need(rows.length<=1200,'문단이 많은 문서는 VM 또는 PC에서 작업하세요.');
    }
  }
  return rows;
}
function replaceText(row,value) {
  const {doc,p,runs,ts,text} = row;
  need(row.canEdit && !/[\u0000-\u001f]/.test(value));
  if(!ts.length) {
    const r = runs[0];
    ts.push(r.appendChild(doc.createElementNS(r.namespaceURI,r.prefix?r.prefix+':t':'t')));
  }
  let left = 0, right = 0, pos = 0, inserted = false;
  const min = Math.min(text.length,value.length);
  while(left<min && text[left]===value[left]) left++;
  while(right<min-left && text.at(-1-right)===value.at(-1-right)) right++;
  if(/[\uD800-\uDBFF]/.test(text[left-1]||'')) left--;
  if(/[\uDC00-\uDFFF]/.test(text[text.length-right]||'')) right--;
  for(const t of ts) {
    const old = t.textContent;
    let next = old.slice(0,Math.max(0,left-pos));
    if(!inserted && pos+old.length>=left) {
      next += value.slice(left,value.length-right);
      inserted = true;
    }
    t.textContent = next+old.slice(Math.max(0,text.length-right-pos));
    pos += old.length;
  }
  for(const seg of kids(p,'linesegarray')) seg.remove();
}

function download(blob,name) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = name.replace(/[\\/:*?"<>|]/g,'_');
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(()=>URL.revokeObjectURL(a.href),60000);
}
function paint(doc,index,canvas,scale) {
  const info = JSON.parse(doc.getPageInfo(index));
  need(info.width>0 && info.height>0 && info.width*info.height*scale*scale<12000000,'쪽 크기를 확인하세요.');
  doc.renderPageToCanvas(index,canvas,scale);
  const ctx = canvas.getContext('2d');
  ctx.save();
  ctx.setTransform(1,0,0,1,0,0);
  ctx.globalCompositeOperation = 'destination-over';
  ctx.fillStyle = 'white';
  ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.restore();
}
const asBlob = (c,type) => new Promise((resolve,reject)=>c.toBlob(
  b=>b?resolve(b):reject(Error('이미지 변환 실패')),type,.93));

// One JPEG per page. The editable original remains a separate HWPX.
async function makePdf(doc) {
  const n = doc.pageCount();
  need(n>0 && n<=30,'웹 PDF는 30쪽까지 지원합니다.');
  const chunks = [], offsets = [0], encoder = new TextEncoder();
  let length = 0;
  const push = s => {
    const b = typeof s==='string'?encoder.encode(s):s;
    chunks.push(b);
    length += b.length;
  };
  const obj = (id,s) => {
    offsets[id] = length;
    push(id+' 0 obj\n'+s+'\nendobj\n');
  };
  push('%PDF-1.4\n');
  obj(1,'<< /Type /Catalog /Pages 2 0 R >>');
  obj(2,'<< /Type /Pages /Count '+n+' /Kids ['+Array.from({length:n},(_,i)=>(3+i*3)+' 0 R').join(' ')+'] >>');
  const canvas = document.createElement('canvas');
  for(let i=0;i<n;i++) {
    paint(doc,i,canvas,2);
    const jpg = await asBlob(canvas,'image/jpeg');
    const id = 3+i*3, w = canvas.width*0.375, h = canvas.height*0.375;
    obj(id,'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+w+' '+h+'] /Resources << /XObject << /Im '+(id+2)+' 0 R >> >> /Contents '+(id+1)+' 0 R >>');
    const s = 'q '+w+' 0 0 '+h+' 0 0 cm /Im Do Q\n';
    obj(id+1,'<< /Length '+s.length+' >>\nstream\n'+s+'endstream');
    offsets[id+2] = length;
    push((id+2)+' 0 obj\n<< /Type /XObject /Subtype /Image /Width '+canvas.width+' /Height '+canvas.height+
      ' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length '+jpg.size+' >>\nstream\n');
    push(new Uint8Array(await jpg.arrayBuffer()));
    push('\nendstream\nendobj\n');
  }
  const xref = length;
  push('xref\n0 '+offsets.length+'\n0000000000 65535 f \n');
  offsets.slice(1).forEach(o=>push(String(o).padStart(10,'0')+' 00000 n \n'));
  push('trailer\n<< /Size '+offsets.length+' /Root 1 0 R >>\nstartxref\n'+xref+'\n%%EOF\n');
  return new Blob(chunks,{type:'application/pdf'});
}

let source, original, current, result, page = 0, stem, busy = false;
const message = s => { $('feedback').textContent = s; };
function buttons() {
  const n = current?.pageCount()||0;
  $('page').textContent = (n?page+1:0)+' / '+n;
  $('prev').disabled = busy || !result || !current || !page;
  $('next').disabled = busy || !result || page+1>=n;
  $('source').disabled = busy;
  $('apply').disabled = busy || !source;
  $('download').disabled = busy || !result;
  $('pdf').disabled = $('png').disabled = busy || !result || !current;
  $('fields').inert = busy;
}
async function run(action) {
  if(busy) return;
  busy = true;
  buttons();
  try { await action(); }
  catch(e) { message('처리 실패 · '+(e.message||e)); }
  finally { busy = false; buttons(); }
}
function draw() {
  paint(current,page,$('sheet'),1.4);
  $('sheet').hidden = false;
}
async function preview() {
  current?.free();
  current = undefined;
  $('sheet').hidden = true;
  const doc = await openDoc(new Uint8Array(await result.arrayBuffer()));
  try {
    need(doc.pageCount()>0);
    current = doc;
    page = Math.min(page,doc.pageCount()-1);
    draw();
  } catch(e) {
    doc.free();
    current = undefined;
    throw e;
  }
}
$('source').onchange = () => run(async()=>{
  const file = $('source').files[0];
  if(!file) return;
  message('문서를 읽는 중입니다.');
  current?.free();
  current = source = result = undefined;
  page = 0;
  $('sheet').hidden = true;
  $('fields').replaceChildren();
  need(file.size<=16*1024*1024 && /\.hwpx?$/i.test(file.name),'16 MB 이하의 HWP 또는 HWPX를 선택하세요.');
  stem = file.name.replace(/\.hwpx?$/i,'')+'_편집';
  let bytes = new Uint8Array(await file.arrayBuffer());
  if(/\.hwp$/i.test(file.name)){
    const doc = await openDoc(bytes);
    try { bytes = doc.exportHwpx(); } finally { doc.free(); }
  }
  const files = await unpack(bytes);
  original = scan(files);
  source = files;
  original.forEach((r,i)=>{
    const label = document.createElement('label'), field = document.createElement('input');
    field.id = label.htmlFor = 'item'+i;
    label.textContent = r.label+(r.canEdit?'':' · 읽기 전용');
    field.value = r.text;
    field.readOnly = !r.canEdit;
    field.autocomplete = 'off';
    field.oninput = ()=>{
      result = undefined;
      current?.free();
      current = undefined;
      field.classList.toggle('changed',field.value!==r.text);
      $('sheet').hidden = true;
      message('수정 내용 확인을 눌러 새 미리보기를 만드세요.');
      buttons();
    };
    $('fields').append(label,field);
  });
  result = new Blob([bytes],{type:'application/hwp+zip'});
  await preview();
  message('편집할 수 있는 문단 '+original.filter(x=>x.canEdit).length+'개를 찾았습니다.');
});
$('apply').onclick = ()=>run(async()=>{
  result = undefined;
  const files = {...source}, rows = scan(files), modified = new Set();
  const expected = [];
  let n = 0;
  rows.forEach((r,i)=>{
    const value = r.canEdit?$('item'+i).value:r.text;
    expected.push(value);
    if(value===r.text) return;
    replaceText(r,value);
    modified.add(r.name);
    n++;
  });
  for(const name of modified) {
    files[name] = new XMLSerializer().serializeToString(rows.find(r=>r.name===name).doc);
    files[name] = new TextEncoder().encode(files[name]);
  }
  if(n) {
    files['Preview/PrvText.txt'] = expected.join('\r\n');
    for(const k of Object.keys(files)) if(/^(Preview\/PrvImage|META-INF\/rhwp-hwp5-origin)/.test(k)) delete files[k];
  }
  const blob = zip(files);
  const check = scan(await unpack(new Uint8Array(await blob.arrayBuffer())));
  need(JSON.stringify(check.map(r=>r.text))===JSON.stringify(expected),'수정한 문단을 다시 읽지 못했습니다.');
  result = blob;
  await preview();
  message(n+'개 문단을 수정하고 다시 읽어 확인했습니다.');
});
$('download').onclick = ()=>download(result,stem+'.hwpx');
$('prev').onclick = ()=>run(()=>{page--; draw();});
$('next').onclick = ()=>run(()=>{page++; draw();});
$('pdf').onclick = ()=>run(async()=>download(await makePdf(current),stem+'.pdf'));
$('png').onclick = ()=>run(async()=>download(await asBlob($('sheet'),'image/png'),stem+'_'+(page+1)+'.png'));
for(const kind of ['newPdf','newPng']) $(kind).onclick = async()=>{
  try {
    const doc = await openDoc(new Uint8Array(await makeFile().arrayBuffer()));
    try {
      const name = $('title').value.trim();
      if(kind==='newPdf') download(await makePdf(doc),name+'.pdf');
      else {
        const canvas = document.createElement('canvas');
        paint(doc,0,canvas,1.4);
        download(await asBlob(canvas,'image/png'),name+'_1.png');
      }
    }
    finally { doc.free(); }
  } catch(e) { $('status').textContent = '변환 실패 · '+(e.message||e); }
};
for(const id of ['newMode','formMode']) $(id).onclick = ()=>{
  $('oldDoc').hidden = id!=='formMode';
  $('newDoc').hidden = id!=='newMode';
  for(const key of ['newMode','formMode']) $(key).setAttribute('aria-pressed',String(id===key));
};
buttons();

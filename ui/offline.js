'use strict';
const byId = id => document.getElementById(id);
let file = null, inspected = null, report = null, busy = false, comparison = null;
let victoryBase = null, victoryBusy = false, ps5Base = null, wardrobePreview = null, presetPreview = null;
const victoryIds = ['victory-local','victory-zip','victory-slot','victory-load','victory-visual','victory-backup','victory-export','victory-compare','victory-convert','victory-extract','victory-template','victory-chives','victory-replacement'];
function controls() {
  const blocked = busy || victoryBusy;
  byId('inspect').disabled = !file || blocked;
  byId('probe').disabled = !file || blocked;
  byId('compare').disabled = !file || !byId('compare-file').files.length || blocked;
  byId('compare-download').disabled = !comparison || blocked;
  byId('compare-file').disabled = blocked;
  byId('compare-section').disabled = blocked;
  byId('backup').disabled = !file || blocked;
  byId('export').disabled = !inspected?.editable || blocked;
  byId('manifest').disabled = !report || blocked;
  byId('file').disabled = blocked;
  victoryControls();
  wardrobeControls();
  presetControls();
}
function status(text) { byId('status').textContent = text; }
function choose(next) {
  if (busy) return;
  file = null; inspected = null; report = null; clearComparison(); clearWardrobe(); clearPresets();
  byId('info').textContent = ''; byId('report').textContent = ''; byId('fields').replaceChildren();
  byId('edits').value = '{}'; byId('early').checked = false;
  if (next && next.size > 0 && next.size <= 64 * 1024 * 1024) {
    file = next; byId('file-info').textContent = next.name + ' · ' + next.size.toLocaleString() + ' bytes';
    status('');
  } else { byId('file-info').textContent = 'Choose a non-empty file up to 64 MiB.'; }
  controls();
}
byId('file').addEventListener('change', e => choose(e.target.files[0]));
const drop = byId('drop');
for (const event of ['dragenter','dragover']) drop.addEventListener(event, e => { e.preventDefault(); drop.classList.add('active'); });
for (const event of ['dragleave','drop']) drop.addEventListener(event, e => { e.preventDefault(); drop.classList.remove('active'); });
drop.addEventListener('drop', e => choose(e.dataTransfer.files[0]));
function download(blob, name) {
  // Never navigate to an imported file's MIME type or arbitrary URL. Only a
  // browser-generated, same-origin UUID is accepted as the download target.
  const url = URL.createObjectURL(new Blob([blob], {type:'application/octet-stream'}));
  const prefix = 'blob:' + location.origin + '/';
  const id = url.slice(prefix.length);
  if (!url.startsWith(prefix) || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id)) {
    URL.revokeObjectURL(url); throw new Error('Invalid download URL');
  }
  const a = document.createElement('a');
  a.download = String(name).replace(/[^a-zA-Z0-9._ -]/g, '_').slice(0, 180);
  a.href = 'blob:' + location.origin + '/' + encodeURIComponent(id);
  a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}
byId('backup').onclick = () => { if (file) download(file, file.name + '.backup'); };
byId('manifest').onclick = () => { if (report) download(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}),file.name + '.verification.json'); };
function preset(category, values) {
  try {
    const edits = JSON.parse(byId('edits').value);
    edits[category] = {...edits[category], ...values};
    byId('edits').value = JSON.stringify(edits,null,2);
  } catch(e) { status('Fix the edit JSON first: ' + e.message); }
}
byId('cheats').onclick = () => preset('completion',{cheats:{cheats:'all',story_flag:byId('early').checked}});
byId('early').onchange = () => {
  try {
    const edits = JSON.parse(byId('edits').value);
    if (edits.completion?.cheats) preset('completion',{cheats:{...edits.completion.cheats,story_flag:byId('early').checked}});
  } catch(e) { status('Fix the edit JSON first: ' + e.message); }
};
byId('health').onclick = () => preset('world',{health:250,armour:'full'});
byId('reset').onclick = () => { byId('edits').value = '{}'; byId('early').checked = false; renderFields(); };
function renderFields() {
  const box = byId('fields'); box.replaceChildren();
  if (!inspected?.editable) return;
  for (const category of ['money','ammo']) {
    const rows = inspected[category] || [];
    if (!rows.length) continue;
    const heading = document.createElement('h3');
    heading.textContent = category === 'money' ? 'Money' : 'Ammunition';
    box.append(heading);
    for (const row of rows) {
      const field = document.createElement('div'); field.className = 'field-row';
      const label = document.createElement('label');
      const input = document.createElement('input'); input.type = 'number';
      input.id = category + '-' + row.inv + '-' + row.idx;
      label.htmlFor = input.id;
      label.textContent = (row.inv === 0 ? 'Lucia' : row.inv === 1 ? 'Jason' : 'Inventory ' + row.inv) + ' · ' + (row.label || row.kind);
      input.min = category === 'ammo' ? 1 : 0; input.max = row.max; input.step = 1; input.value = row.value;
      input.addEventListener('change', () => {
        if (!input.checkValidity() || !Number.isSafeInteger(input.valueAsNumber)) { status('Value is outside the supported range.'); return; }
        try {
          const edits = JSON.parse(byId('edits').value);
          const list = (edits[category] || []).filter(x => x.inv !== row.inv || x.idx !== row.idx);
          if (input.valueAsNumber !== row.value) list.push({inv:row.inv, idx:row.idx, value:row.value, newValue:input.valueAsNumber});
          edits[category] = list;
          byId('edits').value = JSON.stringify(edits,null,2); status('');
        } catch(e) { status('Fix the edit JSON first: ' + e.message); }
      });
      field.append(label,input); box.append(field);
    }
  }
}

async function run(action) {
  if (!file || busy || victoryBusy) return;
  busy = true; controls(); status('Validating locally…');
  try {
    let edits = {};
    if (action === 'edit') edits = JSON.parse(byId('edits').value);
    let body = file;
    if (action === 'edit') {
      const metadata = new TextEncoder().encode(JSON.stringify({edits, format:byId('format').value}));
      if (metadata.length > 1024 * 1024) throw new Error('Edit instructions exceed 1 MiB.');
      const prefix = new ArrayBuffer(4); new DataView(prefix).setUint32(0, metadata.length, true);
      body = new Blob([prefix, metadata, file]);
    }
    const response = await fetch('/api/offline/' + action, {
      method:'POST', headers:{'Content-Type':'application/octet-stream'}, body
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || data.error || 'Request failed');
    if (action === 'probe') {
      byId('info').textContent = JSON.stringify(data,null,2); status('File type identified.');
    } else if (action === 'inspect') {
      inspected = data; const {money,ammo,...info} = data; byId('info').textContent = JSON.stringify(info,null,2); renderFields(); status('File inspected.');
    } else {
      report = data.report;
      const bytes = Uint8Array.from(atob(data.output), c => c.charCodeAt(0));
      download(new Blob([bytes],{type:'application/octet-stream'}),file.name + '.edited.' + report.format.toLowerCase());
      byId('report').textContent = JSON.stringify(report,null,2); status('Verified copy exported. Original unchanged.');
    }
  } catch(e) { status(e.message); if(action === 'inspect') inspected = null; }
  finally { busy = false; controls(); }
}
byId('inspect').onclick = () => run('inspect');
byId('probe').onclick = () => run('probe');
byId('export').onclick = () => run('edit');
function clearWardrobe() {
  wardrobePreview=null;
  byId('wardrobe-item').replaceChildren(new Option('Select a garment',''));
  byId('wardrobe-status').textContent='';
}
function wardrobeControls() {
  const block=busy||victoryBusy;
  for(const id of ['wardrobe-donor','wardrobe-character','wardrobe-item'])byId(id).disabled=block;
  byId('wardrobe-list').disabled=block||!file||!byId('wardrobe-donor').files.length;
  byId('wardrobe-export').disabled=block||!wardrobePreview||!byId('wardrobe-item').value;
}
for(const id of ['wardrobe-donor','wardrobe-character'])byId(id).addEventListener('change',()=>{clearWardrobe();controls();});
byId('wardrobe-item').addEventListener('change',controls);
async function wardrobeAction(importing) {
  const donor=byId('wardrobe-donor').files[0], character=byId('wardrobe-character').value;
  if(!file||!donor||busy||victoryBusy||importing&&(!wardrobePreview||!byId('wardrobe-item').value))return;
  if(donor.size<1||donor.size>64*1024*1024){byId('wardrobe-status').textContent='Choose a reference save up to 64 MiB.';return;}
  if(!importing)clearWardrobe();
  const headers={'Content-Type':'application/octet-stream','X-ViceHex-Character':character};
  if(importing)Object.assign(headers,{'X-ViceHex-Item':byId('wardrobe-item').value,'X-ViceHex-Target-Sha':wardrobePreview.targetSha256,'X-ViceHex-Donor-Sha':wardrobePreview.donorSha256});
  busy=true;controls();byId('wardrobe-status').textContent='Checking locally…';
  try {
    const response=await fetch('/api/offline/wardrobe/'+(importing?'import':'list'),{method:'POST',headers,body:pair(file,donor)});
    const result=await response.json();
    if(!response.ok)throw new Error(result.detail||result.error||'Wardrobe import failed');
    if(importing){
      if(!result.report?.verified||typeof result.output!=='string')throw new Error('Unverified output');
      download(Uint8Array.from(atob(result.output),c=>c.charCodeAt(0)),'ViceHex-wardrobe.'+result.report.format.toLowerCase());
      byId('wardrobe-status').textContent='Verified copy downloaded. Originals unchanged. Test in-game.';
    }else{
      wardrobePreview=result.report;
      byId('wardrobe-item').replaceChildren(new Option('Select a garment',''),...wardrobePreview.options.map(r=>new Option(r.name+' · '+r.id,r.id)));
      byId('wardrobe-status').textContent=wardrobePreview.options.length+' compatible missing garments.';
    }
  }catch(e){byId('wardrobe-status').textContent=e.message;}
  finally{busy=false;controls();}
}
byId('wardrobe-list').onclick=()=>wardrobeAction(false);
byId('wardrobe-export').onclick=()=>wardrobeAction(true);

function currentPolicy(){
  return {version:1,...Object.fromEntries([...document.querySelectorAll('[data-max-key]')].map(e=>[e.dataset.maxKey,e.checked]))};
}
function clearPresets(){
  presetPreview=null;
  byId('preset-selection').replaceChildren(new Option('Select a preset',''));
  byId('preset-details').textContent='';
  byId('preset-status').textContent='';
}
function presetControls(){
  const blocked=busy||victoryBusy, max=byId('preset-mode').value==='max';
  byId('preset-reference').hidden=max;byId('preset-policy').hidden=!max;
  for(const id of ['preset-mode','preset-donor','preset-character','preset-selection','preset-save','preset-load'])byId(id).disabled=blocked;
  document.querySelectorAll('[data-max-key]').forEach(e=>e.disabled=blocked);
  byId('preset-preview').disabled=blocked||!file||(!max&&!byId('preset-donor').files.length);
  byId('preset-export').disabled=blocked||!presetPreview||!byId('preset-selection').value;
}
for(const id of ['preset-mode','preset-donor','preset-character'])byId(id).addEventListener('change',()=>{clearPresets();controls();});
document.querySelectorAll('[data-max-key]').forEach(e=>e.addEventListener('change',()=>{clearPresets();controls();}));
byId('preset-save').onclick=()=>download(JSON.stringify(currentPolicy(),null,2),'ViceHex-profile.json');
byId('preset-load').onchange=async e=>{
  const selected=e.target.files[0];if(!selected||busy||victoryBusy)return;
  try{
    if(selected.size>4096)throw new Error('Profile too large');
    const p=JSON.parse(await selected.text()),keys=Object.keys(currentPolicy());
    if(!p||Array.isArray(p)||typeof p!=='object'||Object.keys(p).length!==keys.length||p.version!==1||keys.filter(k=>k!=='version').some(k=>typeof p[k]!=='boolean'))throw new Error('Invalid version 1 profile');
    document.querySelectorAll('[data-max-key]').forEach(e=>e.checked=p[e.dataset.maxKey]);
    clearPresets();controls();byId('preset-status').textContent='Profile loaded. Preview before applying.';
  }catch(err){byId('preset-status').textContent=err.message;}
  finally{e.target.value='';}
};
byId('preset-selection').onchange=()=>{
  const selected=presetPreview?.options.find(x=>x.id===byId('preset-selection').value);
  byId('preset-details').textContent=selected?JSON.stringify({changes:selected.edits,excluded:selected.skipped},null,2):'';
  controls();
};
async function presetAction(importing){
  const mode=byId('preset-mode').value, character=byId('preset-character').value;
  const reference=mode==='max'?new Blob([JSON.stringify(currentPolicy())]):byId('preset-donor').files[0];
  if(!file||!reference||busy||victoryBusy||importing&&(!presetPreview||!byId('preset-selection').value))return;
  if(reference.size<1||reference.size>64*1024*1024){byId('preset-status').textContent='Invalid reference size.';return;}
  if(!importing)clearPresets();
  const headers={'Content-Type':'application/octet-stream','X-ViceHex-Mode':mode,'X-ViceHex-Character':character};
  if(importing)Object.assign(headers,{'X-ViceHex-Item':byId('preset-selection').value,'X-ViceHex-Target-Sha':presetPreview.targetSha256,'X-ViceHex-Donor-Sha':presetPreview.donorSha256});
  busy=true;controls();byId('preset-status').textContent='Checking locally…';
  try{
    const response=await fetch('/api/offline/presets/'+(importing?'import':'list'),{method:'POST',headers,body:pair(file,reference)});
    const result=await response.json();
    if(!response.ok)throw new Error(result.detail||result.error||'Preset failed');
    if(importing){
      if(!result.report?.verified||typeof result.output!=='string')throw new Error('Unverified output');
      download(Uint8Array.from(atob(result.output),c=>c.charCodeAt(0)),'ViceHex-'+mode+'-preset.'+result.report.format.toLowerCase());
      byId('preset-status').textContent='Verified copy downloaded. Originals unchanged. Test in-game.';
    }else{
      presetPreview=result.report;
      byId('preset-selection').replaceChildren(new Option('Select a preset',''),...presetPreview.options.map(r=>new Option(r.name,r.id)));
      if(presetPreview.options.length===1){byId('preset-selection').value=presetPreview.options[0].id;byId('preset-selection').onchange();}
      byId('preset-status').textContent=presetPreview.options.length+' compatible presets. Check the preview and exclusions.';
    }
  }catch(e){byId('preset-status').textContent=e.message;}
  finally{busy=false;controls();}
}
byId('preset-preview').onclick=()=>presetAction(false);
byId('preset-export').onclick=()=>presetAction(true);

function clearComparison() {
  comparison = null;
  byId('compare-summary').textContent = '';
  byId('compare-result').textContent = '';
}
for (const id of ['compare-file','compare-section']) byId(id).addEventListener('change', () => { clearComparison(); controls(); });
byId('compare').onclick = async () => {
  const other = byId('compare-file').files[0];
  if (!file || !other || busy || victoryBusy) return;
  if (other.size < 1 || other.size > 64 * 1024 * 1024) { status('Choose a second file up to 64 MiB.'); return; }
  clearComparison(); busy = true; controls(); status('Comparing locally…');
  try {
    const prefix = new ArrayBuffer(4); new DataView(prefix).setUint32(0,file.size,true);
    const response = await fetch('/api/offline/compare',{method:'POST',
      headers:{'Content-Type':'application/octet-stream','X-ViceHex-Section':byId('compare-section').value},
      body:new Blob([prefix,file,other])});
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || result.error || 'Comparison failed');
    comparison = result;
    const law = result.scriptLaw;
    byId('compare-summary').textContent = result.changedSections.length + ' changed sections; ' +
      result.unchangedSections + ' unchanged sections in selected scope. ScriptLaw: ' +
      (law.identical === null ? 'not present in both' : law.identical ? 'byte-identical' : 'different') + '.';
    byId('compare-result').textContent = JSON.stringify(result,null,2);
    status('Comparison complete. Originals unchanged.');
  } catch(e) { status(e.message); }
  finally { busy = false; controls(); }
};
byId('compare-download').onclick = () => {
  if (comparison) download(new Blob([JSON.stringify(comparison,null,2)],{type:'application/json'}),'ViceHex-comparison.json');
};
controls();

async function heartbeat() {
  try {
    const response = await fetch('/api/offline/status', {cache:'no-store'});
    if (response.ok && (await response.json()).offlineOnly) {
      for (const a of document.querySelectorAll('a[href="/"]')) a.hidden = true;
    }
  } catch (_) { /* A stopped local server will be reported on the next action. */ }
}
heartbeat(); setInterval(heartbeat, 30000);

function victoryControls() {
  ps5Controls();
  for (const id of victoryIds) byId(id).disabled = victoryBusy || busy;
  if (victoryBusy || busy) return;
  byId('victory-backup').disabled = !victoryBase;
  byId('victory-load').disabled = !victoryBase || !byId('victory-slot').value;
  byId('victory-visual').disabled = !file;
  byId('victory-export').disabled = !victoryBase || !byId('victory-replacement').files[0];
  for (const id of ['victory-compare','victory-convert']) byId(id).disabled = !file || !byId('victory-template').files[0];
  byId('victory-extract').disabled = !byId('victory-chives').files[0];
}
function pair(a,b) {
  const prefix = new ArrayBuffer(4); new DataView(prefix).setUint32(0,a.size,true);
  return new Blob([prefix,a,b]);
}
async function victoryRequest(op, body, headers={}) {
  const r = await fetch('/api/offline/victory/'+op,body ? {method:'POST',headers:{'Content-Type':'application/octet-stream',...headers},body} : {cache:'no-store'});
  if (!r.ok) {
    let detail; try { const j=await r.json(); detail=j.detail||j.error; } catch (_) {}
    throw new Error(detail || 'Request failed');
  }
  return r;
}
async function victoryAction(fn) {
  if (victoryBusy || busy) return;
  victoryBusy=true; controls(); status('Checking local data...');
  try { await fn(); } catch(e) { status(e.message); }
  finally { victoryBusy=false; controls(); }
}
async function selectArchive(blob) {
  victoryBase=null; byId('victory-slot').replaceChildren();
  const r=await victoryRequest('slots',blob), info=await r.json();
  if (!info.slots.length) throw new Error('No valid story slots found');
  for (const s of info.slots) {
    const option=document.createElement('option'); option.value=s.slot;
    option.textContent=s.slot+' - '+s.header.title+' (v'+s.version+')'; byId('victory-slot').append(option);
  }
  victoryBase=blob; status('Profile loaded. Choose a story slot.');
}
byId('victory-local').onclick=()=>victoryAction(async()=>selectArchive(await (await victoryRequest('snapshot')).blob()));
byId('victory-zip').onchange=()=>victoryAction(async()=>{const f=byId('victory-zip').files[0]; if(f) await selectArchive(f);});
byId('victory-load').onclick=()=>victoryAction(async()=>{
  const slot=byId('victory-slot').value;
  const r=await victoryRequest('extract',victoryBase,{'X-ViceHex-Slot':slot});
  choose(new File([await r.blob()],slot+'.asav')); status('Slot selected. Inspect or open the full visual editor.');
});
byId('victory-visual').onclick=()=>victoryAction(async()=>{
  const r=await fetch('/api/offline/import',{method:'POST',headers:{'Content-Type':'application/octet-stream','X-ViceHex-Name':encodeURIComponent(file.name)},body:file});
  if(!r.ok){const j=await r.json();throw new Error(j.detail||j.error);}
  location.href='/';
});
byId('victory-backup').onclick=()=>{if(victoryBase) download(victoryBase,'victory-original.zip');};
byId('victory-export').onclick=()=>victoryAction(async()=>{
  const replacement=byId('victory-replacement').files[0];
  const r=await victoryRequest('replace',pair(victoryBase,replacement));
  download(await r.blob(),'ViceHex-VIctory-import.zip');
  status('Verified full profile exported; original ZIP automatically backed up on this computer.');
});
byId('victory-compare').onclick=()=>victoryAction(async()=>{
  const r=await victoryRequest('compare',pair(file,byId('victory-template').files[0]));
  byId('victory-info').textContent=JSON.stringify(await r.json(),null,2); status('Comparison complete.');
});
byId('victory-convert').onclick=()=>victoryAction(async()=>{
  const r=await victoryRequest('convert',pair(file,byId('victory-template').files[0]));
  download(await r.blob(),'ViceHex-converted.asav'); status('Verified inner ASAV exported; in-game compatibility is untested.');
});
byId('victory-extract').onclick=()=>victoryAction(async()=>{
  const r=await victoryRequest('chives',byId('victory-chives').files[0]);
  const b=await r.blob(); download(b,'PS5-original.asav'); choose(new File([b],'PS5-original.asav')); status('PS5 inner ASAV extracted.');
});
for(const id of ['victory-slot','victory-template','victory-chives','victory-replacement','file']) byId(id).addEventListener('change',victoryControls);
drop.addEventListener('drop',victoryControls);
fetch('/api/offline/status',{cache:'no-store'}).then(r=>r.json()).then(s=>{if(s.offlineOnly){byId('victory-tools').hidden=false;byId('wardrobe-import').hidden=false;byId('save-presets').hidden=false;controls();}}).catch(()=>{});

function ps5Controls() {
  const blocked = busy || victoryBusy;
  for (const id of ['ps5-source','ps5-local','ps5-profile','ps5-target']) byId(id).disabled = blocked;
  byId('ps5-convert').disabled = blocked || !ps5Base || !byId('ps5-source').files[0] || !byId('ps5-target').value;
}
function ps5Status(message) { byId('ps5-status').textContent = message; }
async function ps5Action(fn) {
  if (busy || victoryBusy) return;
  victoryBusy=true; controls(); ps5Status('Checking local files...');
  try { await fn(); } catch(e) { ps5Status(e.message); }
  finally { victoryBusy=false; controls(); }
}
async function ps5SelectProfile(blob) {
  ps5Base=null;
  const select=byId('ps5-target'); select.replaceChildren(new Option('Select a slot',''));
  const info=await (await victoryRequest('slots',blob)).json();
  if (!info.slots.length) throw new Error('No valid VIctory story slots found');
  for (const s of info.slots) select.append(new Option(s.slot+' - '+s.header.title,s.slot));
  ps5Base=blob; ps5Status('Profile ready. Choose the destination slot.');
}
byId('ps5-local').onclick=()=>ps5Action(async()=>{
  ps5Base=null; byId('ps5-target').replaceChildren(new Option('Select a slot',''));
  await ps5SelectProfile(await (await victoryRequest('snapshot')).blob());
});
byId('ps5-profile').onchange=()=>ps5Action(async()=>{
  ps5Base=null; byId('ps5-target').replaceChildren(new Option('Select a slot',''));
  const f=byId('ps5-profile').files[0]; if(f) await ps5SelectProfile(f);
});
byId('ps5-convert').onclick=()=>ps5Action(async()=>{
  const slot=byId('ps5-target').value, source=byId('ps5-source').files[0];
  const r=await victoryRequest('ps5-to-victory',pair(ps5Base,source),{'X-ViceHex-Slot':slot});
  download(await r.blob(),'ViceHex-PS5-to-VIctory-'+slot+'.zip');
  ps5Status('Verified ZIP downloaded and original profile backed up. Place the ZIP in the game Saves folder, then F1 > IMPORT SAVE and restart. In-game compatibility is unverified.');
});
for(const id of ['ps5-source','ps5-target']) byId(id).addEventListener('change',ps5Controls);
fetch('/api/offline/status',{cache:'no-store'}).then(r=>r.json()).then(s=>{if(s.offlineOnly){byId('ps5-to-victory').hidden=false;ps5Controls();}}).catch(()=>{});

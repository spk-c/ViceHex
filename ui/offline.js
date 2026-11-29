'use strict';
const byId = id => document.getElementById(id);
let file = null, inspected = null, report = null, busy = false, comparison = null;
function controls() {
  byId('inspect').disabled = !file || busy;
  byId('probe').disabled = !file || busy;
  byId('compare').disabled = !file || !byId('compare-file').files.length || busy;
  byId('compare-download').disabled = !comparison || busy;
  byId('compare-file').disabled = busy;
  byId('compare-section').disabled = busy;
  byId('backup').disabled = !file || busy;
  byId('export').disabled = !inspected?.editable || busy;
  byId('manifest').disabled = !report || busy;
  byId('file').disabled = busy;
}
function status(text) { byId('status').textContent = text; }
function choose(next) {
  if (busy) return;
  file = null; inspected = null; report = null; clearComparison();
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
  if (!file || busy) return;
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
function clearComparison() {
  comparison = null;
  byId('compare-summary').textContent = '';
  byId('compare-result').textContent = '';
}
for (const id of ['compare-file','compare-section']) byId(id).addEventListener('change', () => { clearComparison(); controls(); });
byId('compare').onclick = async () => {
  const other = byId('compare-file').files[0];
  if (!file || !other || busy) return;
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

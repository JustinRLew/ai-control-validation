import {create, insertMultiple, search} from '@orama/orama';

const $ = id => document.getElementById(id);
function node(tag, text, cls = '') {
  const el = document.createElement(tag);
  el.textContent = text;
  el.className = cls;
  return el;
}
const text = (id, value) => { $(id).textContent = value; };
const badge = row => node('span', row.state, 'badge ' + row.state);
let data, rows, selected, db, passages = [], additions = [], decisions = [];
const width = 512;

// Sparse lexical embeddings. Do not interpret similarity as probability.
function vector(input) {
  const values = Array(width).fill(0);
  for (const word of input.toLowerCase().match(/[\p{L}\p{N}]+/gu) || []) {
    let hash = 2166136261;
    for (const ch of word) hash = Math.imul(hash ^ ch.codePointAt(0), 16777619);
    values[hash >>> 0 & (width - 1)] += 1;
  }
  return values;
}
function mentions(body, id) {
  const escaped = id.replace(/[.]/g, '\\.');
  return new RegExp('(?<![\\w.@-])' + escaped + '(?![\\w@-]|\\.[\\w])').test(body);
}
function split(body, source) {
  const result = [];
  const words = body.trim().split(/\s+/);
  for (let i = 0; i < words.length; i += 60) {
    const passage = words.slice(i, i + 75).join(' ');
    if (passage) result.push({body: passage, source: source + ' · §' + (result.length + 1)});
    if (i + 75 >= words.length) break;
  }
  return result;
}
async function reindex(items) {
  if (items.length > 600) throw Error('Limit of 600 passages reached. Reload to reset.');
  const next = create({schema:{body:'string', source:'string', embedding:'vector[512]'}});
  if (items.length) await insertMultiple(next, items.map(p => ({...p, embedding:vector(p.body)})));
  db = next;
  passages = items;
  text('count', items.length + ' passages indexed in memory · PDF or TXT, 5 MB per file, 30 pages per PDF');
}
function retrieve(row, query = '') {
  if (!passages.length || row.state === 'Design gap') return [];
  const input = query || row.issue + ' ' + row.action;
  const hits = search(db, {mode:'vector', vector:{property:'embedding',
    value:vector(row.account + ' ' + input)}, similarity:0, limit:passages.length});
  const terms = query.toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];
  return hits.hits.map(h => h.document).filter(p => mentions(p.body, row.account)
    && (!terms.length || terms.some(t => p.body.toLowerCase().includes(t)))).slice(0, 3);
}
function showMatches() {
  const found = retrieve(selected, $('query').value.trim());
  $('matches').replaceChildren();
  if (!found.length) $('matches').append(node('p','No matching excerpt. Check the original records.'));
  for (const passage of found) {
    const entry = node('div','');
    entry.append(node('code',passage.source),node('p',passage.body));
    $('matches').append(entry);
  }
}
function detail(row) {
  selected = row;
  document.querySelectorAll('.row').forEach(b => b.setAttribute('aria-pressed', rows[b.value] === row));
  $('query').value = '';
  const top = node('div','','bar');
  top.append(node('small',row.account),badge(row));
  const source = node('details','');
  source.append(node('summary','Inspect source records'));
  for (const path of row.refs) {
    const value = path.slice(1).split('/').reduce((obj, k) => obj?.[k], data.input);
    source.append(node('code',path),node('pre',JSON.stringify(value,null,2) ?? 'Not supplied'));
  }
  $('detail').replaceChildren(top,node('h2',row.issue),node('p',row.action),source);
  $('evidence').hidden = row.state === 'Design gap';
  showMatches();
}
function queue() {
  const choice = $('filter').value;
  const visible = rows.filter(r => choice === 'all' || (choice === 'open' ? r.state !== 'Supported' : choice === r.state));
  $('queue').replaceChildren();
  document.querySelector('.detail').hidden = !visible.length;
  if (!visible.length) $('queue').append(node('p','No findings in this category.'));
  for (const row of visible) {
    const button = node('button','','row');
    button.value = rows.indexOf(row);
    const line = node('div','');
    line.append(node('strong',row.account),badge(row));
    button.append(line,node('p',row.issue));
    button.onclick = () => {
      detail(row);
      if (innerWidth <= 800) $('detail').scrollIntoView({block:'start'});
    };
    $('queue').append(button);
  }
  if (visible.length) detail(visible[0]);
}
async function extract(file, number) {
  if (!file.size || file.size > 5000000) throw Error('Choose a nonempty file under 5 MB.');
  const name = 'D' + number + ' · ' + file.name;
  if (/\.txt$/i.test(file.name)) return split(await file.text(),name);
  if (!/\.pdf$/i.test(file.name)) throw Error('Choose PDF or TXT evidence.');
  const pdf = await import('./pdf.min.mjs');
  pdf.GlobalWorkerOptions.workerSrc = new URL('pdf.worker.min.mjs', location.href).href;
  const task = pdf.getDocument({data:await file.arrayBuffer(), isEvalSupported:false,
    useWorkerFetch:false, disableFontFace:true, enableXfa:false});
  try {
    const doc = await task.promise;
    if (doc.numPages > 30) throw Error('Use a PDF with 30 pages or fewer.');
    const parts = [];
    for (let i = 1; i <= doc.numPages; i++) {
      const page = await doc.getPage(i);
      const content = await page.getTextContent();
      parts.push(...split(content.items.map(t => t.str).join(' '), name + ' · p.' + i));
      if (parts.length > 600) throw Error('Too many passages.');
    }
    return parts;
  } finally { await task.destroy(); }
}
function download(name, content) {
  const a = node('a','');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(content,null,2)], {type:'application/json'}));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
async function start() {
  const response = await fetch('./case.json');
  if (!response.ok) throw Error('Cannot load this case.');
  data = await response.json();
  rows = data.rows.sort((a,b) => Number(a.state === 'Supported') - Number(b.state === 'Supported'));
  text('mode',data.demo ? 'Synthetic demo' : 'Local case');
  text('title', data.input.case);
  text('meta','Evidence through ' + data.input.as_of + ' · ' + (data.input.policy.owner || "Owner missing"));
  const open = rows.filter(r => !['Supported','Design gap'].includes(r.state));
  for (const [label,n] of [['Accounts in scope', data.input.accounts.length],
    ['Supported',rows.filter(r => r.state === 'Supported').length],
    ['Need follow-up',new Set(open.map(r => r.account)).size],
    ['Policy gaps',rows.filter(r => r.state === 'Design gap').length]]) {
    const card = node('div',label);
    card.append(node('strong',n));
    $('metrics').append(card);
  }
  await reindex((data.input.notes || []).flatMap((note,i) => split(note,'/notes/' + i)));
  $('filter').onchange = queue;
  $('search').onsubmit = e => { e.preventDefault(); showMatches(); };
  queue();
  let serial = 0;
  $('upload').onchange = async e => {
    const input = e.target;
    input.disabled = true;
    text('notice','Reading evidence…');
    try {
      const batch = [];
      for (const file of input.files) {
        const chunks = await extract(file, ++serial);
        if (!chunks.length) throw Error('No readable text. Scanned PDFs require OCR first.');
        batch.push(...chunks);
        if (batch.length + passages.length > 600) throw Error('Reduce the selection to 600 passages.');
      }
      await reindex([...passages, ...batch]);
      additions.push(...batch);
      showMatches();
      text('notice',batch.length + ' passages added. Findings are unchanged.');
    } catch (err) { text('notice','Nothing added. ' + err.message); }
    finally { input.value = ''; input.disabled = false; }
  };
  $('export').onclick = () => {
    // Only retrieved passages are supplied to the optional model, never whole documents.
    const matched = new Set();
    for (const row of open) for (const p of retrieve(row)) matched.add(p.source);
    const notes = passages.filter(p => matched.has(p.source)).map(p => p.body);
    const sources = passages.filter(p => matched.has(p.source)).map(p => p.source);
    download('retrieved-case.json',{...data.input,notes,note_sources:sources});
  };
  $('decide').disabled = false;
  $('decide').onclick = () => $('modal').showModal();
  $('close').onclick = () => $('modal').close();
  $('decision').onsubmit = e => {
    e.preventDefault();
    const reason = $('why').value.trim();
    if (!reason) return $('why').focus();
    const item = {reviewer:$('reviewer').value, outcome:$('outcome').value, reason, utc:new Date().toISOString()};
    decisions.push(item);
    $('modal').close();
    $('history').hidden = false;
    const save = node('button','Download history','light');
    save.onclick = () => download('review-history.json',{input_sha256:data.digest, rows, decisions,
      additional_passages:additions});
    $('history').replaceChildren(node('h2','Decision history'),...decisions.map(d =>
      node('p',[d.utc,d.reviewer,d.outcome,d.reason].join(' · '))),save);
    $('decide').textContent = 'Record another decision';
    $('history').scrollIntoView({block:'nearest'});
  };
}
start().catch(err => { text('title','Review unavailable'); text('status',err.message); });

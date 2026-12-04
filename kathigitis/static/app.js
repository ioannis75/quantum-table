const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
let LANG = 'el', CARDS = [], UNITS = [], LABELS = {}, NMRBOX = { el: '', en: '' };
try { LANG = localStorage.getItem('lang') || 'el'; } catch (e) {}
const T = (el, en) => (LANG === 'el' ? el : en);
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;');
const PILLARS = { computing: ['Υπολογισμός', 'Computing'], simulation: ['Προσομοίωση', 'Simulation'], communication: ['Επικοινωνία', 'Communication'], sensing: ['Αισθητήρες', 'Sensing'], foundations: ['Θεμέλια', 'Foundations'], ml: ['Μηχανική μάθηση', 'ML'] };
const MODE = { H: ['υλικό', 'hardware'], E: ['υλικό με επιφύλαξη', 'hardware with caveat'], S: ['προσομοίωση', 'simulation'], K: ['θεωρία', 'theory'] };

// ---- Lessons: units, "where you left off", progress (kept only in this browser)
const getDone = () => { try { return new Set(JSON.parse(localStorage.getItem('kq_done') || '[]')); } catch (e) { return new Set(); } };
const saveDone = (d) => { try { localStorage.setItem('kq_done', JSON.stringify([...d])); } catch (e) {} };
const getLast = () => { try { return localStorage.getItem('kq_last') || ''; } catch (e) { return ''; } };
const setLast = (id) => { try { localStorage.setItem('kq_last', id); } catch (e) {} };
const cardById = (id) => CARDS.find((c) => c.id === id);
const unitOf = (id) => UNITS.find((u) => u.cards.includes(id));
const unitDone = (u, d) => u.cards.filter((i) => d.has(i)).length;
const pct = (u, d) => Math.round((100 * unitDone(u, d)) / u.cards.length);
const bar = (n) => `<span class="pbar" role="img" aria-label="${n}%"><span style="width:${n}%"></span></span>`;
function nextLesson(after) {              // the next lesson not done yet, starting after `after` (or from the last visited unit)
  const d = getDone(), order = UNITS.flatMap((u) => u.cards);
  if (!order.length) return null;
  const start = after ? order.indexOf(after) + 1 : Math.max(0, order.indexOf(getLast()));
  for (let k = 0; k < order.length; k++) { const id = order[(start + k) % order.length]; if (!d.has(id) && id !== after) return id; }
  return null;
}
function lessonRow(id, d, here) {
  const c = cardById(id);
  return `<a class="lesson${d.has(id) ? ' done' : ''}${id === here ? ' here' : ''}" href="#card/${id}"><span class="tick">${d.has(id) ? '✓' : '○'}</span><span class="lt">${esc(title(c))}</span><span class="min">${c.minutes} ${T('λ', 'min')}</span></a>`;
}
function renderToday() {
  const el = $('#today'); if (!el || !UNITS.length) return;
  const d = getDone(), nid = nextLesson(), last = getLast();
  if (!nid) { el.innerHTML = `<div class="today"><h2>${T('Τα έκανες όλα ✓', 'You did everything ✓')}</h2><p><a class="btn" href="#learn">${T('Δες τα μαθήματα', 'See the lessons')}</a></p></div>`; return; }
  const c = cardById(nid), u = unitOf(nid), n = pct(u, d);
  el.innerHTML = `<div class="today"><div class="tcol"><div class="kicker">${last ? T('Από εκεί που έμεινες', 'Where you left off') : T('Ξεκίνα εδώ', 'Start here')}</div>
    <h2>${esc(title(c))}</h2><p class="muted">${esc(T(u.title_el, u.title_en))} · ${c.minutes} ${T('λεπτά', 'min')}</p>
    <p>${bar(n)} <span class="muted">${unitDone(u, d)} ${T('από', 'of')} ${u.cards.length}</span></p>
    <a class="btn primary big" href="#card/${nid}">${T('Συνέχισε', 'Continue')} →</a> <a class="btn" href="#learn">${T('Όλα τα μαθήματα', 'All lessons')}</a></div>
    <div class="tcol list">${u.cards.map((i) => lessonRow(i, d, nid)).join('')}</div></div>`;
}
function renderUnits() {
  const el = $('#unitList'); if (!el) return;
  const d = getDone(), nid = nextLesson();
  el.innerHTML = UNITS.map((u, k) => `<details class="unit"${unitOf(nid || '') === u ? ' open' : ''}><summary><b>${k + 1}. ${esc(T(u.title_el, u.title_en))}</b> <span class="muted">${u.minutes} ${T('λεπτά', 'min')}</span> ${bar(pct(u, d))}</summary>${u.cards.map((i) => lessonRow(i, d, nid)).join('')}</details>`).join('');
}
$('#resetProgress').onclick = () => { if (confirm(T('Να μηδενιστεί η πρόοδος;', 'Reset your progress?'))) { saveDone(new Set()); try { localStorage.removeItem('kq_last'); } catch (e) {} renderToday(); renderUnits(); } };

function applyLang() {
  document.documentElement.lang = LANG;
  $$('[data-el]').forEach((n) => { n.textContent = n.dataset[LANG]; });
  $$('[data-ph-el]').forEach((n) => { n.placeholder = LANG === 'el' ? n.dataset.phEl : n.dataset.phEn; });
  $('#langBtn').textContent = LANG === 'el' ? 'EN' : 'ΕΛ';
  renderAll();
}
$('#langBtn').onclick = () => { LANG = LANG === 'el' ? 'en' : 'el'; try { localStorage.setItem('lang', LANG); } catch (e) {} applyLang(); route(); };

function route() {
  const h = location.hash.slice(1) || 'home';
  const [page, arg] = h.split('/');
  $$('.page').forEach((p) => { p.hidden = p.id !== page; });
  $$('nav a').forEach((a) => a.classList.toggle('on', a.getAttribute('href') === '#' + page));
  if (page === 'card') showCard(arg);
  if (page === 'learn' || page === 'home') { renderToday(); renderUnits(); }
  if (page === 'home') { renderCloud(); const f = $('#introFrame'); if (f && !f.src) f.src = f.dataset.src; }
  if (page === 'login') { location.replace('#account'); return; }
  if (page === 'account') showAccount();
  if (page === 'ai') showAI();
  if (page === 'teacher') fetch('/api/health').then((r) => r.json()).then((j) => {
    const m = j.model, rows = m.targets.map((t) => t.reachable
      ? `✓ Ollama ${t.url}\n   ${T('εγκατεστημένα', 'installed')}: ${t.installed.join(', ') || '—'}\n   ${T('θα χρησιμοποιηθεί', 'will use')}: ${t.will_use || '—'}${t.fix ? '\n   → ' + t.fix : ''}`
      : `✗ Ollama ${t.url}: ${t.error}\n   → ${t.fix}`);
    const last = m.last_call.ok === null ? T('καμία κλήση ακόμη', 'no call yet') : m.last_call.ok ? `✓ ${m.last_call.model}, ${m.last_call.seconds} s` : `✗ ${m.last_call.error}`;
    $('#health').textContent = `${T('Μοντέλο', 'Model')}\n${rows.join('\n')}\n${T('Τελευταία κλήση', 'Last call')}: ${last}\n${T('Όριο χρόνου', 'Timeout')}: ${m.timeout_s} s\n\nSpinQ: ${j.hardware.enabled ? (j.hardware.ok ? '✓ ' + T('διαθέσιμο', 'available') + ` · ${T('ουρά', 'queue')} ${j.hardware.queue_length}` : '✗ ' + (j.hardware.reason || T('μη διαθέσιμο', 'not available'))) : T('απενεργοποιημένο (HARDWARE_ENABLED=false)', 'off (HARDWARE_ENABLED=false)')}`;
  });
  window.scrollTo(0, 0);
}
window.addEventListener('hashchange', route);

const title = (c) => (LANG === 'el' ? c.title_el : c.title_en);
const cardTile = (c) => `<a class="c" href="#card/${c.id}"><div class="id">${c.id} · ${c.rung}</div><b>${esc(title(c))}</b><div>${c.engines.map((e) => `<span class="tag">${esc(LABELS[e] ? e : e)}</span>`).join('')}<span class="tag">${esc(T(...MODE[c.mode]))}</span></div></a>`;

function renderAll() {
  if (!CARDS.length) return;
  renderToday(); renderUnits();
  const rungs = ['L0', 'L1', 'L2', 'L3', 'L4'];
  $('#ladderList').innerHTML = rungs.map((r) => {
    const cs = CARDS.filter((c) => c.rung === r);
    const empty = r === 'L3' ? T('Έρχονται κάρτες από το USE_CASES_2QUBIT.md.', 'Cards from USE_CASES_2QUBIT.md are coming.') : '';
    return `<div class="rung"><h3>${r}</h3>${cs.length ? `<div class="grid">${cs.map(cardTile).join('')}</div>` : `<p class="muted">${empty}</p>`}</div>`;
  }).join('');
  const fp = $('#fPillar'), fe = $('#fEngine');
  const pv = fp.value, ev = fe.value;
  fp.innerHTML = `<option value="">${T('Όλοι οι πυλώνες', 'All pillars')}</option>` + Object.entries(PILLARS).map(([k, v]) => `<option value="${k}">${T(...v)}</option>`).join('');
  fe.innerHTML = `<option value="">${T('Όπου τρέχει', 'Where it runs')}</option><option value="spinq">${T('Μηχάνημα', 'Hardware')}</option><option value="nmr_twin">NMR sim</option><option value="aer">Aer</option>`;
  fp.value = pv; fe.value = ev;
  const list = CARDS.filter((c) => (!fp.value || c.pillar === fp.value) && (!fe.value || c.engines.includes(fe.value)));
  $('#cardGrid').innerHTML = list.map(cardTile).join('') || `<p class="muted">${T('Καμία κάρτα.', 'No cards.')}</p>`;
}
$('#fPillar').onchange = renderAll; $('#fEngine').onchange = renderAll;

const gateStr = (g) => (g.g === 'CNOT' ? `CNOT(${g.c ?? 0}→${g.t ?? 1 - (g.c ?? 0)})` : g.g === 'CCX' ? `CCX(${g.c}→${g.t})` : ['CZ', 'SWAP'].includes(g.g) ? g.g : `${g.g}${g.theta != null ? '(' + g.theta.toFixed(2) + ')' : ''}·q${g.q ?? 0}`);

function bars(p) {
  return `<div class="bars">${Object.entries(p).sort(([a], [b]) => a.localeCompare(b)).map(([k, v]) => `<span>|${k}⟩</span><span><span class="bar" style="display:block;width:${(v * 100).toFixed(1)}%"></span></span><span>${(v * 100).toFixed(1)}%</span>`).join('')}</div>`;
}

// "|00⟩ 50%, |10⟩ 50%" (the card's expected text) -> {"00": .5, "10": .5}, filled with zeros for the other outcomes
function expectedProbs(txt, fallback) {
  const out = {}; let n = 2;
  for (const m of String(txt || '').matchAll(/\|([01]+)⟩\s*(\d+(?:[.,]\d+)?)\s*%/g)) { out[m[1]] = parseFloat(m[2].replace(',', '.')) / 100; n = Math.max(n, m[1].length); }
  if (!Object.keys(out).length) return fallback && Object.keys(fallback).length ? fallback : null;
  for (let i = 0; i < 2 ** n; i++) { const k = i.toString(2).padStart(n, '0'); if (!(k in out)) out[k] = 0; }
  return out;
}

function showCard(id) {
  const c = CARDS.find((x) => x.id === id);
  if (!c) { $('#cardBody').innerHTML = '<p>?</p>'; return; }
  const variants = c.variants ? Object.keys(c.variants) : null;
  $('#cardBody').innerHTML = `
    <h2>${esc(title(c))} <span class="muted">${c.id} · ${c.rung} · ${esc(c.mode_label || c.mode)}</span></h2>
    ${unitOf(c.id) ? `<p class="chip">${esc(T(unitOf(c.id).title_el, unitOf(c.id).title_en))} · ${T('μάθημα', 'lesson')} ${c.lesson_no} ${T('από', 'of')} ${unitOf(c.id).cards.length} · ~${c.minutes} ${T('λεπτά', 'min')}</p>` : ''}
    ${(c.wall || (c.engines.length && !(c.engines.includes('nmr_twin') || c.engines.includes('spinq')))) ? `<p class="simonly">${c.wall ? '🛑 ' + T('Εδώ σταματά το μηχάνημα. Από εδώ και πέρα: μόνο προσομοίωση.', 'The machine stops here. From here on: simulation only.') : '💻 ' + T('Μόνο προσομοίωση, όχι στο NMR.', 'Simulation only, not on the NMR.')}</p>` : ''}
    <p><b>${esc(LANG === 'el' ? c.question_el : c.question_en)}</b></p>
    ${c.quote_el ? `<blockquote>${esc(c.quote_el)}</blockquote>` : ''}
    ${c.public ? `<p>${esc(LANG === 'el' ? c.explain_el : c.explain_en)}</p>${(LANG === 'el' ? c.misconception_el : c.misconception_en) ? `<p class="honest">${esc(LANG === 'el' ? c.misconception_el : c.misconception_en)}</p>` : ''}` : ''}
    <p class="note">${esc(c.source)}</p>
    ${c.circuit_svg ? `<div class="circpic" id="circPic">${c.circuit_svg}</div>` : ''}
    ${c.circuit.length && !c.circuit_svg ? `<p>${T('Κύκλωμα', 'Circuit')}: <span class="circ">${c.circuit.map(gateStr).join('  →  ')}</span></p>` : ''}
    ${variants ? `<label>${T('Παραλλαγή', 'Variant')} <select id="variant">${variants.map((v) => `<option>${esc(v)}</option>`).join('')}</select></label>` : ''}
    ${c.public ? '' : `<p>${T('Αναμενόμενο', 'Expected')}: ${esc(c.expected_el)}</p>`}
    <div id="idealBars"></div>
    ${(c.facts || []).map((f) => `<p class="note">🔢 ${esc(LANG === 'el' ? f.el : f.en)}</p>`).join('')}
    <p class="honest">${esc(LANG === 'el' || !c.limit_en ? c.limit_el : c.limit_en)}</p>
    ${(c.references || []).length ? `<p class="note">${T('Βιβλιογραφία', 'References')}: ${c.references.map(esc).join(' · ')}</p>` : ''}
    ${c.engines.includes('nmr_twin') ? `<p class="note"><a href="https://ioannis75.github.io/bits-to-qubits/" target="_blank" rel="noopener">${T('Περισσότερα για την προσομοίωση NMR (δημόσια σελίδα)', 'More on the NMR simulation (public page)')}</a></p>` : ''}
    ${c.nmr_box && c.id !== 'F01' ? `<p class="honest">${esc(LANG === 'el' ? NMRBOX.el : NMRBOX.en)}</p>` : ''}
    ${c.sdk_check ? `<p class="simonly">${T('Ετικέτα SDK?: δεν τρέχει ακόμα· χρειάζεται χρονισμένες καθυστερήσεις που το SDK ίσως δεν έχει.', 'Label SDK?: does not run yet; it needs timed delays the SDK may not have.')}</p>` : ''}
    ${c.qbook ? `<p class="note">📖 ${esc(LANG === 'el' ? c.qbook.note_el : c.qbook.note_en)} <a href="${esc(c.qbook.url)}" target="_blank" rel="noopener">QBook101 · ${esc(c.qbook.title)}</a> <span class="muted">(QWorld, CC BY 4.0)</span></p>` : ''}
    <div class="actions">
      ${c.circuit.length ? `<button class="btn primary" id="runSim">${T('Τρέξε στον προσομοιωτή', 'Run on simulator')}</button>` : ''}
      ${c.engines.includes('spinq') ? `<button class="btn" id="runHw" disabled title="${T('Ενεργοποιείται μετά από επιτυχημένη προσομοίωση, όταν συνδεθεί το μηχάνημα', 'Enabled after a passing simulation, once the machine is connected')}">${T('Στείλε στο SpinQ', 'Send to SpinQ')}</button>` : ''}
      <a class="btn" href="#ask" id="askAbout">${T('Ρώτα γι’ αυτό', 'Ask about this')}</a>
    </div>
    <div id="runOut"></div>
    ${unitOf(c.id) ? `<p><button class="btn primary big" id="doneBtn" type="button">✓ ${T('Το κατάλαβα · επόμενο μάθημα', 'Got it · next lesson')} →</button></p>` : ''}
    ${c.choices ? `<div class="adv"><h3>${T('Και τώρα;', 'What next?')}</h3>${c.choices.map((x) => `<a class="btn choice" href="#card/${esc(x.to)}">${esc(LANG === 'el' ? x.el : x.en)} →</a>`).join('')}</div>` : ''}`;
  const circ = () => (c.variants ? c.variants[$('#variant').value] : c.circuit);
  const drawIdeal = () => {
    const txt = c.ideal_variants && $('#variant') ? c.ideal_variants[$('#variant').value] : c.expected_el;
    const pr = expectedProbs(txt, c.ideal);
    $('#idealBars').innerHTML = pr ? `<div class="result"><div class="engine">${T('Ιδανικό αποτέλεσμα (πιθανότητες)', 'Ideal result (probabilities)')}</div>${bars(pr)}</div>` : '';
  };
  drawIdeal(); if ($('#variant')) $('#variant').addEventListener('change', drawIdeal);
  if ($('#variant') && c.variants_svg) $('#variant').addEventListener('change', () => { $('#circPic').innerHTML = c.variants_svg[$('#variant').value] || ''; });
  if ($('#variant') && c.variants_svg) $('#circPic').innerHTML = c.variants_svg[$('#variant').value] || c.circuit_svg;
  setLast(c.id);
  if ($('#doneBtn')) $('#doneBtn').onclick = () => { const d = getDone(); d.add(c.id); saveDone(d); const n = nextLesson(c.id); location.hash = n ? '#card/' + n : '#learn'; };
  $('#askAbout').onclick = () => { setTimeout(() => { $('#askText').value = LANG === 'el' ? c.question_el : c.question_en; }, 0); };
  let HW = { enabled: false };
  fetch('/api/hw').then((r) => r.json()).then((j) => { HW = j; });
  const post = (u, b) => fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) });
  const hwCol = (inner) => `<div class="result" id="hwOut"><div class="engine">SpinQ Gemini Mini Pro (hardware, ensemble NMR)</div>${inner}</div>`;
  const Ecorr = (p) => p['00'] + p['11'] - p['01'] - p['10'];
  if ($('#runSim')) $('#runSim').onclick = async () => {
    $('#runOut').innerHTML = `<p class="muted">${T('Εκτέλεση…', 'Running…')}</p>`;
    const twoQ = c.engines.includes('nmr_twin');
    if (c.chsh) {  // all four terms, then S
      const res = []; for (const k of Object.keys(c.variants)) { res.push(await (await post('/api/run', { circuit: c.variants[k], engine: 'compare', shots: 0 })).json()); }
      const S = (f) => res.reduce((s, r, i) => s + c.chsh[i] * Ecorr(f(r)), 0);
      $('#runOut').innerHTML = `<div class="cols"><div class="result"><div class="engine">${esc(res[0].ideal.engine)}</div><p><b>S = ${S((r) => r.ideal.probabilities).toFixed(3)}</b></p></div>
        <div class="result"><div class="engine">${esc(res[0].nmr_twin.engine)}</div><p><b>S = ${S((r) => r.nmr_twin.probabilities).toFixed(3)}</b></p></div>
        ${hwCol(`<p class="muted">${T('Στείλε τους 4 όρους στο μηχάνημα με το κουμπί πάνω.', 'Send the 4 terms to the machine with the button above.')}</p>`)}</div>
        <p class="note">${T('Κλασικό όριο', 'Classical limit')} S ≤ 2 · ${T('κβαντικό μέγιστο', 'quantum maximum')} 2√2 ≈ 2,83</p>`;
      armHw(); return;
    }
    const r = await post('/api/run', { circuit: circ(), engine: twoQ ? 'compare' : 'aer', shots: 0 });
    const j = await r.json();
    if (!r.ok) { $('#runOut').innerHTML = `<p class="honest">${esc(j.detail)}</p>`; return; }
    if (!twoQ) { $('#runOut').innerHTML = `<div class="result"><div class="engine">${esc(j.engine)}</div>${bars(j.probabilities)}</div>`; return; }
    $('#runOut').innerHTML = `<div class="cols">
      <div class="result"><div class="engine">${esc(j.ideal.engine)}</div>${bars(j.ideal.probabilities)}</div>
      <div class="result"><div class="engine">${esc(j.nmr_twin.engine)} · ${esc(j.nmr_twin.device)}</div>${bars(j.nmr_twin.probabilities)}
        <p class="note">${T('Πιστότητα', 'Fidelity')} F = ${j.nmr_twin.fidelity.toFixed(3)} · D = ${j.D_twin.toFixed(3)} · ${j.nmr_twin.pulses} ${T('παλμοί', 'pulses')} · ${(j.nmr_twin.duration_s * 1000).toFixed(2)} ms</p></div>
      <div class="result" id="hwOut"><div class="engine">SpinQ Gemini Mini Pro (hardware, ensemble NMR)</div><p class="muted">${HW.enabled && HW.ok ? T('Έτοιμο: πάτα «Στείλε στο SpinQ».', 'Ready: press "Send to SpinQ".') : T('Το μηχάνημα NMR δεν είναι διαθέσιμο αυτή τη στιγμή.', 'The NMR machine is not available right now.')}</p></div></div>`;
    armHw();
  };
  // "Send to SpinQ": enabled only after a passing simulation and when the portal reports the machine
  function armHw() {
    const b = $('#runHw'); if (!b) return;
    b.disabled = !(HW.enabled && HW.ok);
    b.onclick = async () => {
      b.disabled = true;
      const list = c.chsh ? Object.values(c.variants) : [circ()];
      const out = [];
      for (let i = 0; i < list.length; i++) {
        const show = (msg) => { const el = $('#hwOut') || $('#runOut'); el.innerHTML = `<div class="engine">SpinQ Gemini Mini Pro (hardware, ensemble NMR)</div><p class="muted">${msg}</p>`; };
        const r = await post('/api/hw', { circuit: list[i], shots: 1024 }); let j = await r.json();
        if (!r.ok) { show(r.status === 401 ? `${T('Για το πραγματικό μηχάνημα χρειάζεται σύνδεση.', 'The real machine needs a sign-in.')} <a class="btn" href="#account">${T('Σύνδεση', 'Sign in')}</a>` : esc(j.detail)); b.disabled = false; return; }
        while (j.status === 'queued' || j.status === 'running') {
          show(`${list.length > 1 ? `${T('Όρος', 'Term')} ${i + 1}/4 · ` : ''}${j.status === 'queued' ? T('Στην ουρά', 'Queued') : T('Τρέχει', 'Running')}${j.queue_length != null ? ` · ${T('θέσεις στην ουρά', 'jobs in queue')}: ${j.queue_length}` : ''}${j.estimated_wait_seconds ? ` · ~${Math.round(j.estimated_wait_seconds)} s` : ''}`);
          j = await (await fetch(`/api/hw/${j.job_id}?circuit=${encodeURIComponent(JSON.stringify(list[i]))}`)).json();
        }
        if (j.status !== 'done') { show(esc(j.error || j.status)); b.disabled = false; return; }
        out.push(j);
      }
      const el = $('#hwOut');
      if (c.chsh) {
        const S = out.reduce((s, r, i) => s + c.chsh[i] * Ecorr(r.probabilities), 0);
        el.innerHTML = `<div class="engine">${esc(out[0].engine)}</div><p><b>S = ${S.toFixed(3)}</b> ${S > 2 ? T('> 2: πάνω από το κλασικό όριο (με την επιφύλαξη NMR).', '> 2: above the classical limit (with the NMR caveat).') : T('≤ 2', '≤ 2')}</p>`;
      } else if (el) {
        const j = out[0];
        el.innerHTML = `<div class="engine">${esc(j.engine)}</div>${bars(j.probabilities)}<p class="note">D = ${j.D_measured?.toFixed(3)} (${T('προσομοίωση', 'simulation')}: ${j.D_twin?.toFixed(3)}) · ${j.seconds ?? ''} s</p>
          ${j.recalibrate ? `<p class="honest">${T('Η απόκλιση είναι πολύ μεγαλύτερη από την αναμενόμενη: ίσως χρειάζεται βαθμονόμηση του μηχανήματος (§11).', 'The deviation is much larger than expected: the machine may need recalibration (§11).')}</p>` : ''}`;
      }
      b.disabled = false;
    };
  }
}

$('#askForm').onsubmit = async (e) => {
  e.preventDefault();
  const msg = $('#askText').value.trim(); if (!msg) return;
  const pb = $('#planBox'), ab = $('#answerBox');
  pb.hidden = false; ab.hidden = false; ab.innerHTML = `<p class="muted">${T('El Professor σκέφτεται…', 'The professor is thinking…')}</p>`;
  const body = JSON.stringify({ message: msg });
  const p = await (await fetch('/api/plan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body })).json();
  pb.innerHTML = `<b>${T('Το σχέδιο', 'The plan')}</b><dl>
    <dt>${T('Επίπεδο', 'Level')}</dt><dd>${p.level === 'basic' ? T('βασικό', 'basic') : T('προχωρημένο', 'advanced')}</dd>
    <dt>${T('Βαθμίδα', 'Rung')}</dt><dd>${p.rung || '—'}${p.ladder.down ? ' ↓' + p.ladder.down : ''}${p.ladder.up ? ' ↑' + p.ladder.up : ''}</dd>
    <dt>${T('Κάρτες', 'Cards')}</dt><dd>${p.cards.map((id) => `<a href="#card/${id}">${id}</a>`).join(', ') || '—'}</dd>
    <dt>${T('Πού τρέχει', 'Where it runs')}</dt><dd>${p.where_to_run.map((w) => esc(w.engine + ': ' + w.reason)).join('<br>') || '—'}</dd>
    ${p.blockers.length ? `<dt>${T('Εμπόδια', 'Blockers')}</dt><dd>${esc(p.blockers.join(', '))}</dd>` : ''}</dl>`;
  const j = await (await fetch('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body })).json();
  const a = j.answer;
  ab.innerHTML = `<p>${esc(a.summary)}</p>
    ${(a.steps || []).length ? `<ol>${a.steps.map((s) => `<li><b>${esc(s.title)}</b> ${s.card ? `<a href="#card/${esc(s.card)}">${esc(s.card)}</a>` : ''} <span class="tag">${esc(s.engine || '')}</span></li>`).join('')}</ol>` : ''}
    ${a.check_question ? `<p><b>${T('Ερώτηση ελέγχου', 'Check question')}:</b> ${esc(a.check_question)}</p>` : ''}
    ${a.next ? `<a class="btn" href="#card/${esc(a.next)}">${T('Επόμενο', 'Next')}: ${esc(a.next)}</a>` : ''}
    <div class="result" id="explain" ${p.cards.length ? '' : 'hidden'}><div class="engine">${T('El Professor εξηγεί (τοπικό μοντέλο)', 'The professor explains (local model)')}</div><p id="explainText" class="muted">${T('γράφει…', 'writing…')}</p></div>`;
  if (!p.cards.length) return;
  const quick = await streamInto($('#explainText'), { message: msg });
  if (!quick) return;
  // "Better answer": the bigger model gets both cards, the small model's instructions and its answer
  const est = await (await api('/api/estimate', { message: msg, deep: true, prior: quick })).json();
  if (!est.available) return;
  const wait = est.saved ? T('άμεσα', 'instant') : est.seconds < 90 ? `~${est.seconds} s` : `~${Math.round(est.seconds / 60)} ${T('λεπτά', 'min')}`;
  $('#explain').insertAdjacentHTML('afterend', `<p><button class="btn" id="deepBtn">${T('Καλύτερη απάντηση', 'Better answer')} (${wait})</button>
    <span class="note">${esc(est.model)} · ${T('μεγαλύτερο μοντέλο, πιο αργό', 'bigger model, slower')}${est.ahead ? ' · ' + est.ahead + ' ' + T('σε αναμονή', 'waiting') : ''}${est.measured ? '' : ' · ' + T('πρώτη εκτίμηση', 'first estimate')}</span></p>
    <div class="result" id="deep" hidden><div class="engine">${T('Καλύτερη απάντηση', 'Better answer')} · <span id="deepClock"></span></div><p id="deepText" class="muted">${T('φορτώνει το μεγάλο μοντέλο…', 'loading the bigger model…')}</p></div>`);
  $('#deepBtn').onclick = async () => {
    $('#deepBtn').disabled = true; $('#deep').hidden = false;
    let left = est.seconds; const clock = $('#deepClock');
    const tick = setInterval(() => { left -= 1; clock.textContent = left > 0 ? `${T('περίπου', 'about')} ${left} s` : T('σχεδόν έτοιμο…', 'almost done…'); }, 1000);
    await streamInto($('#deepText'), { message: msg, deep: true, prior: quick });
    clearInterval(tick); clock.textContent = '';
  };
};

// fetch helper (the sign-in and the demo pass travel as cookies)
function api(url, data) {
  const h = { 'Content-Type': 'application/json' };
  return fetch(url, data === undefined ? { headers: h } : { method: 'POST', headers: h, body: JSON.stringify(data) });
}

// stream /api/explain into an element; returns the text, or '' if no model answered
async function streamInto(et, data) {
  const t0 = performance.now();
  try {
    const r = await api('/api/explain', data);
    if (r.status === 401 || r.status === 429) { const j = await r.json(); showLimit(et, j, r.status); return ''; }
    const saved = r.headers.get('X-Saved-Answer') === '1';
    const rd = r.body.getReader(), dec = new TextDecoder(); let txt = '', first = true;
    for (;;) {
      const { value, done } = await rd.read(); if (done) break;
      txt += dec.decode(value, { stream: true });
      const k = txt.indexOf('\u0000');
      if (k >= 0) { et.className = 'note'; et.textContent = (txt.slice(0, k) ? txt.slice(0, k) + ' · ' : '') + T('απάντηση χωρίς μοντέλο', 'answer without a model') + ': ' + txt.slice(k + 1); return ''; }
      if (first && txt.trim()) { first = false; et.className = ''; }
      et.textContent = txt;
    }
    et.insertAdjacentHTML('afterend', `<p class="note">${saved ? '⚡ ' + T('αποθηκευμένη απάντηση', 'saved answer') : ((performance.now() - t0) / 1000).toFixed(1) + ' s'}</p>`);
    return txt;
  } catch (err) { et.className = 'note'; et.textContent = T('απάντηση χωρίς μοντέλο', 'answer without a model'); return ''; }
}

function showLimit(et, j, status) {
  et.className = 'note';
  const msg = status === 429 ? T('Το σημερινό όριο απαντήσεων τελείωσε. Ξανά αύριο.', j.detail)
    : T('Οι δωρεάν απαντήσεις του μοντέλου για σήμερα τελείωσαν. Συνδέσου για να συνεχίσεις (οι κάρτες και οι προσομοιωτές μένουν ελεύθεροι).', j.detail);
  et.innerHTML = esc(msg) + (status === 401 ? ' <a class="btn" href="#account">' + T('Σύνδεση', 'Sign in') + '</a>' : '');
}

// ---- Question cloud: what people who are not quantum specialists ask most (cards/question_bank.json)
let BANK = null, CLOUD_GROUP = '', CLOUD_OPEN = '';
const GROUP_HUE = { basics: 210, physics: 265, real: 25, security: 350, use: 150, start: 180, money: 45 };
function renderCloud() {
  const box = $('#cloud'); if (!box || !BANK) return;
  const qs = BANK.questions, G = BANK.meta.groups, lo = Math.log10(20), hi = Math.log10(33100);
  const rem = (r) => (r.volume ? 0.88 + 0.62 * Math.max(0, (Math.log10(r.volume) - lo) / (hi - lo)) : 0.85).toFixed(2);
  const shown = qs.filter((r) => !CLOUD_GROUP || r.group === CLOUD_GROUP);
  const open = qs.find((r) => r.id === CLOUD_OPEN);
  const vol = (r) => (r.volume
    ? T(`Αναζητήσεις: περίπου ${r.volume.toLocaleString('el')} τον μήνα (ΗΠΑ, «${r.proxy}»)${r.volume_el ? ` · στα ελληνικά ~${r.volume_el}` : ''}`,
        `About ${r.volume.toLocaleString('en')} searches a month (US, “${r.proxy}”)${r.volume_el ? ` · in Greek ~${r.volume_el}` : ''}`)
    : T('Εμφανίζεται συχνά στα «Οι άνθρωποι ρωτούν επίσης» και στις σχετικές αναζητήσεις.', 'Often seen in “People also ask” and related searches.'));
  box.innerHTML = `<h2>${esc(T(BANK.meta.title_el, BANK.meta.title_en))}</h2>
    <p class="note">${T('Πάτα μια ερώτηση. Μεγαλύτερο γράμμα = πιο συχνή αναζήτηση.', 'Tap a question. Bigger text = searched more often.')}</p>
    <div class="cfilters">${[['', T('Όλες', 'All')], ...Object.entries(G).map(([k, v]) => [k, T(...v)])].map(([k, n]) => `<button type="button" class="btn small${CLOUD_GROUP === k ? ' primary' : ''}" data-g="${k}">${esc(n)}</button>`).join('')}</div>
    <div class="qcloud" role="list">${shown.map((r) => `<button type="button" role="listitem" class="qchip${r.id === CLOUD_OPEN ? ' on' : ''}" data-q="${r.id}" style="--hue:${GROUP_HUE[r.group] ?? 210};font-size:${rem(r)}rem">${esc(LANG === 'el' ? r.q_el : r.q_en)}</button>`).join('')}</div>
    <div id="qAnswer" class="qanswer" aria-live="polite">${open ? `<h3>${esc(LANG === 'el' ? open.q_el : open.q_en)}</h3>
      <p>${esc(LANG === 'el' ? open.a_el : open.a_en)}</p>
      <p class="note">${vol(open)}</p>
      <div class="actions">${open.cards.map((id, i) => { const c = cardById(id); return c ? `<a class="btn${i ? '' : ' primary'}" href="#card/${id}">${i ? '' : T('Άνοιξε την κάρτα: ', 'Open the card: ')}${esc(title(c))} →</a>` : ''; }).join('')}
        <button type="button" class="btn" id="qAsk">${T('Ρώτα τον Καθηγητή', 'Ask the Professor')}</button></div>` : `<p class="muted">${T('Διάλεξε μια ερώτηση για να δεις μια σύντομη απάντηση και την κάρτα της.', 'Pick a question to see a short answer and its card.')}</p>`}</div>
    <details class="note"><summary>${T('Πώς φτιάχτηκε η λίστα', 'How this list was made')}</summary><p>${esc(T(BANK.meta.method_el, BANK.meta.method_en))}</p></details>`;
  $$('.cfilters button', box).forEach((b) => { b.onclick = () => { CLOUD_GROUP = b.dataset.g; renderCloud(); }; });
  $$('.qchip', box).forEach((b) => { b.onclick = () => { CLOUD_OPEN = b.dataset.q; renderCloud(); const a = $('#qAnswer'); if (a && a.scrollIntoView) a.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }; });
  if ($('#qAsk')) $('#qAsk').onclick = () => { const q = open; location.hash = '#ask'; setTimeout(() => { $('#askText').value = LANG === 'el' ? q.q_el : q.q_en; $('#askText').focus(); }, 0); };
}
fetch('/api/questions').then((r) => r.json()).then((j) => { BANK = j; renderCloud(); }).catch(() => {});

fetch('/api/cards').then((r) => r.json()).then((j) => { CARDS = j.cards; UNITS = j.units || []; LABELS = j.labels; NMRBOX = j.nmr_box || NMRBOX; applyLang(); route(); });

$('#modelTest').onclick = async () => {
  $('#modelTestOut').textContent = T('Περιμένετε (έως 3 λεπτά την πρώτη φορά)…', 'Wait (up to 3 minutes the first time)…');
  const j = await (await fetch('/api/model-test')).json();
  $('#modelTestOut').textContent = j.ok ? `✓ ${j.model} · ${T('πρώτη λέξη', 'first word')} ${j.first_word_s} s · ${T('σύνολο', 'total')} ${j.total_s} s · ${j.words} ${T('λέξεις', 'words')}` : `✗ ${j.error} (${j.total_s} s)`;
};

// ---------- account: who am I, sign-in buttons, API tokens ----------
let ME = null;
async function loadMe() {
  try { ME = await (await fetch('/api/me')).json(); } catch (e) { return; }
  $('#navMe').textContent = ME.kind === 'user' ? ME.name : ME.kind === 'guest' ? T('Σύνδεση', 'Sign in') : ME.kind;
}
async function showAccount() {
  await loadMe(); if (!ME) return;
  const box = $('#meBox');
  if (ME.kind === 'demo' || ME.kind === 'team') box.innerHTML = `<p><b>${T('Λειτουργία επίδειξης της ομάδας', 'Team demo mode')}</b>: ${T('χωρίς όρια, χωρίς σύνδεση, σε αυτόν τον φυλλομετρητή.', 'no limits, no sign-in, in this browser.')} <a href="/auth/logout">${T('έξοδος', 'leave')}</a></p>`;
  else if (ME.kind === 'user') box.innerHTML = `<p>${T('Συνδεδεμένος/η ως', 'Signed in as')} <b>${esc(ME.name)}</b> (${ME.provider === 'link' ? T('προσωπικός σύνδεσμος', 'personal link') : esc(ME.provider)}). ${ME.limit == null ? `${T('Σήμερα', 'Today')}: ${ME.used} ${T('χρήσεις, χωρίς όριο προς το παρόν.', 'uses, no limit for now.')}` : `${T('Σήμερα', 'Today')}: ${ME.used}/${ME.limit} · ${T('μια «καλύτερη απάντηση» μετράει', 'a "better answer" counts')} ${ME.costs.better_answer}, ${T('μια εκτέλεση στο SpinQ', 'a SpinQ run')} ${ME.costs.hardware}.`}</p>`;
  else box.innerHTML = ME.limit == null
    ? `<p>${T('Επισκέπτης: χωρίς όριο προς το παρόν. Αν σου έδωσαν προσωπικό σύνδεσμο, άνοιξέ τον σε αυτόν τον φυλλομετρητή.', 'Guest: no limit for now. If you were given a personal link, open it in this browser.')}</p>`
    : `<p>${T('Επισκέπτης', 'Guest')}: ${ME.left} ${T('από', 'of')} ${ME.limit} ${T('δωρεάν απαντήσεις μοντέλου σήμερα.', 'free model answers left today.')}</p>`;
  $('#loginBox').hidden = ME.kind !== 'guest' || !ME.providers.length;
  $('#providerBtns').innerHTML = ME.providers.length ? ME.providers.map((p) => `<a class="btn primary" href="/auth/login/${p.id}">${esc(p.label)}</a>`).join(' ')
    : `<span class="note">${T('Η σύνδεση δεν έχει ρυθμιστεί ακόμη σε αυτόν τον υπολογιστή (βλ. .env).', 'Sign-in is not set up on this server yet (see .env).')}</span>`;
  $('#tokenBox').hidden = ME.kind !== 'user';
  if (ME.kind === 'user') listTokens();
}
async function listTokens() {
  const l = await (await fetch('/api/tokens')).json();
  $('#tokList').innerHTML = l.map((t) => `<li>${esc(t.label)} · ${new Date(t.created * 1000).toLocaleDateString()} · ${t.last_used ? T('χρήση', 'used') + ' ' + new Date(t.last_used * 1000).toLocaleDateString() : T('αχρησιμοποίητο', 'unused')} <button class="btn" data-tok="${esc(t.id)}">${T('διαγραφή', 'delete')}</button></li>`).join('');
  $$('[data-tok]').forEach((b) => { b.onclick = async () => { await fetch('/api/tokens/' + b.dataset.tok, { method: 'DELETE' }); listTokens(); }; });
}
$('#tokMake').onclick = async () => {
  const j = await (await api('/api/tokens', { label: $('#tokLabel').value || 'agent' })).json();
  const n = $('#tokNew'); n.hidden = false;
  n.textContent = `${T('Αντέγραψέ το τώρα, δεν θα ξαναφανεί', 'Copy it now, it will not be shown again')}:\n${j.token}\n\ncurl -H "Authorization: Bearer ${j.token}" -H "Content-Type: application/json" -d '{"message":"What is a Bell state?"}' ${location.origin}/api/explain\n\n${T('Διεύθυνση MCP με το κλειδί (για Claude/ChatGPT χωρίς πεδίο κεφαλίδας)', 'MCP address with this token (for Claude/ChatGPT connectors with no header field)')}:\n${location.origin}/mcp/k/${j.token}`;
  listTokens();
};
loadMe();

// ---------- for AI assistants: the MCP address and how to add it ----------
function showAI() {
  const url = location.origin + '/mcp';
  $('#mcpUrl').textContent = url;
  $('#mcpCopy').onclick = () => { try { navigator.clipboard.writeText(url); } catch (e) { /* no clipboard */ } };
  const cfg = { url };
  const vsc = 'vscode:mcp/install?' + encodeURIComponent(JSON.stringify({ name: 'nmr-lab', type: 'http', url }));
  const cur = 'cursor://anysphere.cursor-deeplink/mcp/install?name=nmr-lab&config=' + btoa(JSON.stringify(cfg));
  const rows = [
    ['Claude (claude.ai, Desktop)', T('Ρυθμίσεις → Connectors → Add custom connector → επικόλλησε τη διεύθυνση.', 'Settings → Connectors → Add custom connector → paste the address.')],
    ['Claude Code', `<code>claude mcp add --transport http nmr-lab ${esc(url)}</code>`],
    ['ChatGPT', T('Ρυθμίσεις → Apps & Connectors → Developer mode → Create → επικόλλησε τη διεύθυνση, χωρίς αυθεντικοποίηση.', 'Settings → Apps & Connectors → Developer mode → Create → paste the address, no authentication.')],
    ['VS Code', `<a class="btn" href="${esc(vsc)}">${T('Προσθήκη στο VS Code', 'Add to VS Code')}</a>`],
    ['Cursor', `<a class="btn" href="${esc(cur)}">${T('Προσθήκη στο Cursor', 'Add to Cursor')}</a>`],
    ['Gemini CLI, …', `<code>{"mcpServers": {"nmr-lab": {"httpUrl": "${esc(url)}"}}}</code>`],
  ];
  $('#aiHow').innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('');
}

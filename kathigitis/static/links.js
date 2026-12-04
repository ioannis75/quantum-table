// Teacher page: personal links (the team token is typed here and never stored).
// Uses $, $$, T, esc from app.js (loaded first).
(() => {
  const H = () => ({ Authorization: 'Bearer ' + $('#admTok').value.trim(), 'Content-Type': 'application/json' });
  const bad = () => { $('#linkOut').textContent = T('Λάθος ή κενό κλειδί ομάδας.', 'Wrong or empty team token.'); };
  const list = async () => {
    const r = await fetch('/api/admin/links', { headers: H() });
    if (!r.ok) { bad(); return; }
    const rows = await r.json();
    $('#linkList').innerHTML = rows.length
      ? rows.map((x) => `<div class="lesson"><span class="lt"><b>${esc(x.name)}</b> <span class="muted">${T('σήμερα', 'today')}: ${x.used_today} · ${x.last_used ? T('τελευταία χρήση', 'last used') + ' ' + new Date(x.last_used * 1000).toLocaleDateString() : T('δεν έχει ανοιχτεί', 'not opened yet')}</span></span><button class="btn small" data-id="${esc(x.id)}">${T('Ανάκληση', 'Revoke')}</button></div>`).join('')
      : `<p class="muted">${T('Κανένας σύνδεσμος ακόμη.', 'No links yet.')}</p>`;
    $$('#linkList button').forEach((b) => { b.onclick = async () => { await fetch('/api/admin/links/' + b.dataset.id, { method: 'DELETE', headers: H() }); list(); }; });
  };
  $('#linkMake').onclick = async () => {
    const name = $('#linkName').value.trim();
    if (!name) { $('#linkOut').textContent = T('Γράψε ένα όνομα.', 'Type a name.'); return; }
    const r = await fetch('/api/admin/links', { method: 'POST', headers: H(), body: JSON.stringify({ name, days: parseInt($('#linkDays').value || '0', 10) || 0 }) });
    if (!r.ok) { bad(); return; }
    const j = await r.json();
    $('#linkOut').innerHTML = `${T('Στείλε αυτόν τον σύνδεσμο στον/στην', 'Send this link to')} <b>${esc(name)}</b> (${T('φαίνεται μόνο τώρα', 'shown only now')}):<br><code id="linkUrl">${esc(j.url)}</code> <button class="btn small" id="linkCopy" type="button">${T('Αντιγραφή', 'Copy')}</button>`;
    $('#linkCopy').onclick = () => { if (navigator.clipboard) navigator.clipboard.writeText(j.url); $('#linkCopy').textContent = '✓'; };
    $('#linkName').value = '';
    list();
  };
  $('#linkShow').onclick = list;
})();

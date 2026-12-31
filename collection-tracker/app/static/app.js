/* Collection Tracker UI. All URLs are relative so the app works behind HA ingress. */
(function () {
'use strict';

// ── Helpers ─────────────────────────────────────────────────────────────────
function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'value') el.value = v;
    else if (k === 'style') Object.entries(v).forEach(([p, x]) => el.style.setProperty(p, x));
    else el.setAttribute(k, v === true ? '' : v);
  }
  el.append(...children.flat(3).filter(c => c !== null && c !== undefined && c !== false));
  return el;
}
const icon = name => h('i', { class: 'lucide lucide-' + name, 'aria-hidden': 'true' });
const iconBtn = (name, label, onclick, cls = '', extra = {}) =>
  h('button', { type: 'button', class: 'icon-btn ' + cls, title: label, 'aria-label': label, onclick, ...extra }, icon(name));
const btn = (label, onclick, cls = '', ic) => h('button', { type: 'button', class: 'btn ' + cls, onclick }, ic && icon(ic), label);
const { LANG, tr } = window.CT;
const LOCALE = LANG === 'de' ? 'de-CH' : /^en\b/i.test(navigator.language) ? navigator.language : 'en-GB';
const $ = id => document.getElementById(id);
const store = {
  get(key, fallback) { return localStorage.getItem('ct-' + key) || fallback; },
  set(key, value) { localStorage.setItem('ct-' + key, value); },
};

async function api(path, method = 'GET', payload) {
  const opts = { method, headers: { 'X-Requested-With': 'fetch', 'X-Language': LANG } };
  if (payload instanceof FormData) opts.body = payload;
  else if (payload !== undefined) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(payload);
  }
  let res;
  try { res = await fetch('api/' + path, opts); }
  catch (e) { throw new Error(tr('Keine Verbindung zum Add-on')); }
  const json = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(json.error || tr('Fehler {n}', { n: res.status })), { status: res.status, info: json });
  return json;
}

let toastTimer;
function toast(message, { undo, error } = {}) {
  const el = $('toast');
  // A modal dialog covers everything outside it, so the toast moves into it.
  (document.querySelector('dialog[open]:last-of-type') || document.body).append(el);
  el.className = 'toast' + (error ? ' error' : '');
  el.replaceChildren(h('span', {}, message), undo ? h('button', {
    type: 'button', onclick: () => { el.hidden = true; guard(undo)(); },
  }, tr('Rückgängig')) : '');
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, undo ? 8000 : 4000);
}
/** Wrap an async handler so failures are shown instead of swallowed. */
const guard = fn => async (...args) => {
  try { return await fn(...args); } catch (e) { console.error(e); toast(e.message, { error: true }); }
};
/** Like guard, and keeps the button disabled while running (no double submit). */
const busy = fn => guard(async ev => {
  const b = ev.currentTarget;
  b.disabled = true;
  try { await fn(ev); } finally { b.disabled = false; }
});

function openDialog(title, { small, onclose, canClose } = {}) {
  const head = h('div', { class: 'dlg-head' }, h('h2', {}, title));
  const content = h('div', { class: 'dlg-body' });
  const foot = h('div', { class: 'dlg-foot' });
  const dlg = h('dialog', { class: small ? 'small' : '' }, head, content, foot);
  const tryClose = async () => { if (!canClose || await canClose()) dlg.close(); };
  head.append(iconBtn('x', tr('Schliessen'), tryClose));
  dlg.addEventListener('cancel', ev => { ev.preventDefault(); tryClose(); });
  dlg.addEventListener('close', () => {
    if (dlg.contains($('toast'))) document.body.append($('toast'));
    dlg.remove();
    if (onclose) onclose();
  });
  document.body.append(dlg);
  dlg.showModal();
  return { dlg, head, content, foot, close: () => dlg.close() };
}
function ask(title, lines, action, danger = true) {
  return new Promise(resolve => {
    let answer = false;
    const d = openDialog(title, { small: true, onclose: () => resolve(answer) });
    d.content.append(...[lines].flat().map(l => h('p', {}, l)));
    d.foot.append(btn(tr('Abbrechen'), d.close), btn(action, () => { answer = true; d.close(); }, danger ? 'danger' : 'primary'));
  });
}

// ── State & formatting ──────────────────────────────────────────────────────
let S;
const loadState = async () => { S = await api('state'); };
const catById = id => S.categories.find(c => c.id === Number(id));
const visible = cat => cat.fields.filter(f => !f.hidden);
const num = (v, opts) => Number(v).toLocaleString(LOCALE, opts);
const money = v => S.currency + ' ' + num(v, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const day = iso => LANG === 'de' ? iso.slice(0, 10).split('-').reverse().join('.')
  : new Date(iso.slice(0, 10) + 'T00:00').toLocaleDateString(LOCALE, { day: 'numeric', month: 'short', year: 'numeric' });
const units = (cat, n) => num(n) + ' ' + (n === 1 ? cat.unit_one : cat.unit_many);
const catIcon = (c, small) => h('span', { class: 'cat-icon' + (small ? ' small' : ''), style: { '--cat': c.color } }, icon(c.icon));
const stars = n => h('span', { class: 'stars', role: 'img', 'aria-label': tr('{n} von 5 Sternen', { n }) },
  [1, 2, 3, 4, 5].map(i => icon(i <= n ? 'star-filled' : 'star')));
const STATUS = { expired: tr('Abgelaufen'), soon: tr('Läuft bald ab'), low: tr('Nachkaufen') };
const photoUrl = name => 'uploads/' + name;

function text(f, v) {
  if (v === undefined || v === null) return '';
  if (f.type === 'bool') return v ? tr('Ja') : '';
  if (f.type === 'price') return money(v);
  if (f.type === 'date' || f.type === 'expiry') return day(v);
  if (f.type === 'number' || f.type === 'minstock') return num(v, { maximumFractionDigits: 6 }) + (f.unit ? ' ' + f.unit : '');
  if (Array.isArray(v)) return v.join(', ');
  return String(v) + (f.unit ? ' ' + f.unit : '');
}
function rich(f, v) {
  if (f.type === 'rating') return stars(v);
  if (f.type === 'url') return h('a', { href: v, target: '_blank', rel: 'noopener noreferrer' }, v.replace(/^https?:\/\/(www\.)?/, ''));
  if (f.type === 'tags') return h('span', {}, v.map(t => h('span', { class: 'chip tag' }, t)));
  return text(f, v);
}
function dueClass(cat, f, v) {
  const today = new Date(); today.setHours(0, 0, 0, 0);
  if (f.type === 'expiry_year') return v < today.getFullYear() ? 'expired' : v === today.getFullYear() ? 'soon' : '';
  if (f.type !== 'expiry') return '';
  const days = Math.round((new Date(v + 'T00:00') - today) / 864e5);
  return days < 0 ? 'expired' : days <= cat.warn_days ? 'soon' : '';
}
function chip(cat, item, f) {
  const v = item.data[f.key];
  if (v === undefined) return null;
  if (f.type === 'textarea') return h('span', { class: 'note' }, v);
  if (f.type === 'rating') return stars(v);
  if (f.type === 'bool') return h('span', { class: 'chip' }, '✓ ' + f.label);
  if (f.type === 'url') return h('span', { class: 'chip' }, f.label);
  const labelled = ['date', 'expiry', 'expiry_year', 'price', 'minstock'].includes(f.type) || (f.type === 'number' && !f.unit);
  return h('span', { class: 'chip ' + (f.type === 'price' ? 'price' : item.quantity > 0 ? dueClass(cat, f, v) : ''), title: f.label },
    (labelled ? f.label + ': ' : '') + text(f, v));
}

// ── Router ──────────────────────────────────────────────────────────────────
const ROUTES = [
  [/^$/, pageHome], [/^k\/(\d+)$/, pageCategory], [/^neu$/, pageTemplates], [/^neu\/(\w+)$/, id => pageEditor(null, id)],
  [/^anpassen\/(\d+)(?:\/(ki))?$/, (id, part) => pageEditor(id, null, part)], [/^verlauf$/, pageTimeline], [/^statistik(?:\/(\d+))?$/, pageStats],
  [/^einstellungen$/, pageSettings], [/^assistent(?:\/(\d+)(?:\/(\d+))?)?$/, pageAssistant], [/^hinweise$/, pageAlerts],
];
const go = hash => { if (location.hash === '#' + hash) render(); else location.hash = hash; };
let renderId = 0, leaveCheck = null, currentHash = null;

async function render() {
  const path = location.hash.replace(/^#\/?/, '');
  if (leaveCheck && currentHash !== null && location.hash !== currentHash) {
    const target = location.hash;
    history.replaceState(null, '', currentHash || '#');
    if (!await ask(tr('Änderungen verwerfen?'), tr('Die Kategorie wurde noch nicht gespeichert.'), tr('Verwerfen'))) return;
    leaveCheck = null;
    location.hash = target;
    return;
  }
  document.querySelectorAll('dialog[open]').forEach(d => d.close());
  leaveCheck = null;
  currentHash = location.hash;
  const id = ++renderId;
  const [, page, args] = ROUTES.map(([re, p]) => [re, p, path.match(re)]).find(r => r[2]) || [null, pageHome, []];
  try {
    await loadState();
    if (id !== renderId) return;
    const out = await page(...args.slice(1));
    if (id !== renderId) return;
    header(path);
    const main = $('main');
    main.className = out.narrow ? 'narrow' : '';
    main.replaceChildren(...out.nodes.flat().filter(Boolean));
    window.scrollTo(0, 0);
  } catch (e) {
    console.error(e);
    if (id !== renderId) return;
    header(path);
    $('main').replaceChildren(h('div', { class: 'empty-state' }, icon('triangle-alert'), h('p', {}, e.message),
      btn(tr('Erneut versuchen'), render), h('a', { href: '#' }, tr('Zur Übersicht'))));
  }
}
function header(path) {
  const link = (hash, ic, label, active) => h('a', { href: '#' + hash, class: active ? 'active' : '', 'aria-label': label,
    'aria-current': active ? 'page' : null }, icon(ic), h('span', {}, label));
  $('header').replaceChildren(
    h('a', { href: '#', 'aria-label': tr('Übersicht') }, h('img', { src: 'static/logo.png', alt: '', class: 'logo' })),
    h('nav', {},
      link('', 'layout-grid', tr('Sammlungen'), !path || /^(k|neu|anpassen)/.test(path)),
      link('assistent', 'message-circle', tr('Assistent'), path.startsWith('assistent')),
      link('verlauf', 'history', tr('Verlauf'), path === 'verlauf'),
      link('statistik', 'chart-column', tr('Statistik'), path.startsWith('statistik')),
      link('einstellungen', 'settings', tr('Einstellungen'), path === 'einstellungen')));
}
const missing = () => { throw new Error(tr('Diese Kategorie gibt es nicht (mehr).')); };

// ── Overview ────────────────────────────────────────────────────────────────
function pageHome() {
  const results = h('div', { hidden: true });
  const tiles = h('div', { class: 'tiles' });
  const alerts = h('div', { class: 'bar' });
  let sorting = false, searchId = 0, timer;

  function draw() {
    tiles.replaceChildren(...S.categories.map((c, i) => {
      const content = [catIcon(c), h('strong', {}, c.name),
        h('span', { class: 'sub' }, units(c, c.quantity) + ' · ' + c.item_count + (c.item_count === 1 ? tr(' Eintrag') : tr(' Einträge'))),
        h('span', { class: 'badges' }, Object.keys(STATUS).filter(s => c.alerts[s]).map(s =>
          h('span', { class: 'chip ' + s }, c.alerts[s] + ' ' + STATUS[s].toLowerCase())))];
      if (!sorting) return h('a', { class: 'tile', style: { '--cat': c.color }, href: '#k/' + c.id }, content);
      const move = by => guard(async () => {
        S.categories.splice(i + by, 0, S.categories.splice(i, 1)[0]);
        draw();
        await api('categories/order', 'POST', { ids: S.categories.map(x => x.id) });
      });
      return h('div', { class: 'tile', style: { '--cat': c.color } }, content, h('span', { class: 'move' },
        iconBtn('arrow-up', tr('{name} nach vorne', { name: c.name }), move(-1), '', { disabled: i === 0 }),
        iconBtn('arrow-down', tr('{name} nach hinten', { name: c.name }), move(1), '', { disabled: i === S.categories.length - 1 })));
    }), h('a', { class: 'tile add', href: '#neu' }, h('span', { class: 'cat-icon' }, icon('plus')),
      h('strong', {}, tr('Kategorie hinzufügen')), h('span', { class: 'sub' }, tr('Aus Vorlage oder ganz eigene'))));
  }
  draw();
  const total = S.categories.reduce((n, c) => n + c.alerts.expired + c.alerts.soon + c.alerts.low, 0);
  if (total) alerts.append(h('a', { class: 'btn wrap', href: '#hinweise' }, icon('triangle-alert'),
    total + (total === 1 ? tr(' Hinweis') : tr(' Hinweise')) + tr(': abgelaufen, bald fällig oder nachkaufen')));

  const search = h('input', { type: 'search', class: 'search', placeholder: tr('In allen Sammlungen suchen'), 'aria-label': tr('In allen Sammlungen suchen'),
    oninput: () => { clearTimeout(timer); timer = setTimeout(guard(run), 200); } });
  async function run() {
    const q = search.value.trim(), id = ++searchId;
    if (!q) { results.hidden = true; tiles.hidden = alerts.hidden = false; return; }
    const found = await api('search?q=' + encodeURIComponent(q));
    if (id !== searchId) return;
    results.replaceChildren(found.items.length ? itemList(found.items) : h('div', { class: 'empty-state' }, icon('search'), h('p', {}, tr('Nichts gefunden'))),
      found.total > found.items.length ? h('p', { class: 'sub' }, tr('{n} von {total} Treffern', { n: found.items.length, total: found.total })) : '');
    results.hidden = false; tiles.hidden = alerts.hidden = true;
  }
  const sortBtn = S.categories.length > 1 && btn(tr('Sortieren'), () => {
    sorting = !sorting; sortBtn.lastChild.textContent = sorting ? tr('Fertig') : tr('Sortieren'); draw();
  });
  return { nodes: [h('div', { class: 'bar' }, h('h1', {}, tr('Meine Sammlungen')), S.categories.length ? search : null, sortBtn), alerts, results, tiles] };
}
/** Compact list of items from different categories. */
function itemList(items) {
  return h('div', { class: 'list' }, items.map(item => {
    const cat = catById(item.category_id);
    return itemCard(cat, item, { compact: true });
  }));
}
async function pageAlerts() {
  const { items } = await api('alerts');
  const nodes = [h('div', { class: 'bar' }, h('h1', {}, tr('Hinweise')))];
  for (const [s, label] of Object.entries(STATUS)) {
    const hit = items.filter(i => i.status.includes(s));
    if (hit.length) nodes.push(h('h2', {}, `${label} (${hit.length})`), itemList(hit));
  }
  if (nodes.length === 1) nodes.push(h('div', { class: 'empty-state' }, icon('check'), h('p', {}, tr('Alles in Ordnung.'))));
  return { nodes, narrow: true };
}

// ── Items in a category ─────────────────────────────────────────────────────
function itemCard(cat, item, { compact } = {}) {
  const step = by => guard(async () => { await changeQuantity(item, by); render(); });
  const photo = item.image ? h('img', { src: photoUrl(item.image), alt: '', loading: 'lazy' }) : icon(cat.icon);
  const fields = visible(cat).filter(f => f.card);
  return h('article', { class: 'card' + (item.quantity ? '' : ' empty'), style: { '--cat': cat.color } },
    h('button', { type: 'button', class: 'open', onclick: () => viewItem(cat, item) },
      h('span', { class: 'photo' }, photo),
      h('span', { class: 'text' }, h('span', { class: 'name' }, item.name),
        compact ? h('span', { class: 'chip' }, cat.name + ' · ' + units(cat, item.quantity)) : null,
        item.status.map(s => h('span', { class: 'chip ' + s }, STATUS[s])),
        fields.map(f => chip(cat, item, f)))),
    h('span', { class: 'badge-top' }, units(cat, item.quantity)),
    compact ? null : h('div', { class: 'stepper' },
      iconBtn('minus', tr('{name}: eins weniger', { name: item.name }), step(-1), '', { disabled: item.quantity === 0 }),
      h('span', { class: 'count' }, num(item.quantity)),
      iconBtn('plus', tr('{name}: eins mehr', { name: item.name }), step(1))));
}
async function changeQuantity(item, delta) {
  const res = await api(`items/${item.id}/quantity`, 'POST', { delta });
  Object.assign(item, res.item);
  return item;
}
async function removeItem(item) {
  await api('items/' + item.id, 'DELETE');
  await render();
  toast(tr('«{name}» gelöscht', { name: item.name }), { undo: async () => { await api(`items/${item.id}/restore`, 'POST', {}); await render(); } });
}

const filterMemory = {};
async function pageCategory(id) {
  const cat = catById(id) || missing();
  const { items } = await api(`categories/${cat.id}/items`);
  const fields = visible(cat);
  const mem = filterMemory[id] = filterMemory[id] || { q: '', values: {}, open: false };
  let view = store.get('view-' + id, 'cards');
  let [sortKey, sortDir] = store.get('sort-' + id, 'name:1').split(':');
  const valueOf = (item, key) => key.startsWith('.') ? item.data[key.slice(1)] : item[key];
  const area = h('div', { class: 'items' });
  const count = h('small', {});

  const filterable = fields.filter(f => f.filter && !['textarea', 'url'].includes(f.type)).map(f => {
    const values = new Set(items.flatMap(i => i.data[f.key] ?? []));
    let options = [...values].sort((a, b) => typeof a === 'number' ? a - b : String(a).localeCompare(String(b), LANG));
    if (f.type === 'select') options = [...f.options.filter(o => values.has(o)), ...options.filter(o => !f.options.includes(o))];
    if (f.type === 'bool') options = values.size ? [true, false] : [];
    return { f, options };
  }).filter(x => x.options.length);
  const filterKeys = new Set(['status', 'stock', ...filterable.map(x => x.f.key)]);
  Object.keys(mem.values).forEach(k => { if (!filterKeys.has(k)) delete mem.values[k]; });

  function matches(item) {
    const q = mem.q.toLowerCase().split(/\s+/).filter(Boolean);
    const hay = [item.name, ...fields.map(f => item.data[f.key] === true ? f.label : text(f, item.data[f.key]))].join(' ').toLowerCase();
    if (!q.every(w => hay.includes(w))) return false;
    if (mem.values.status && !item.status.includes(mem.values.status)) return false;
    if (mem.values.stock === 'in' && !item.quantity) return false;
    if (mem.values.stock === 'out' && item.quantity) return false;
    return filterable.every(({ f, options }) => {
      const want = options.find(o => String(o) === mem.values[f.key]);
      if (want === undefined) return true;
      const v = item.data[f.key];
      return f.type === 'bool' ? Boolean(v) === want : Array.isArray(v) ? v.includes(want) : v === want;
    });
  }
  function sorted(list) {
    const dir = Number(sortDir);
    return [...list].sort((a, b) => {
      const x = valueOf(a, sortKey), y = valueOf(b, sortKey);
      if (x === undefined || y === undefined) return (x === undefined) - (y === undefined);
      const r = typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), LANG, { numeric: true });
      return r * dir || a.name.localeCompare(b.name, LANG);
    });
  }
  function draw() {
    const shown = sorted(items.filter(matches));
    count.textContent = units(cat, shown.reduce((n, i) => n + i.quantity, 0));
    const active = Object.values(mem.values).filter(Boolean).length;
    filterBtn.classList.toggle('on', active > 0);
    if (!shown.length) {
      area.className = '';
      area.replaceChildren(h('div', { class: 'empty-state' }, icon(items.length ? 'search' : cat.icon),
        h('p', {}, items.length ? tr('Kein Eintrag passt zu Suche und Filter.') : tr('Noch nichts erfasst.')),
        items.length ? btn(tr('Filter zurücksetzen'), () => { mem.q = ''; mem.values = {}; render(); }) : btn(tr('Ersten Eintrag erfassen'), () => editItem(cat, items), 'primary', 'plus')));
      return;
    }
    area.className = view === 'list' ? 'list' : view === 'cards' ? 'grid' : 'table-wrap';
    area.replaceChildren(...(view === 'table' ? [table(shown)] : shown.map(i => itemCard(cat, i))));
  }
  function setSort(key, dir) {
    sortKey = key; sortDir = dir; store.set('sort-' + id, key + ':' + dir); sortSel.value = key + ':' + dir; draw();
  }
  function table(shown) {
    const cols = [{ key: 'name', label: cat.name_label }, { key: 'quantity', label: tr('Menge'), num: true },
      ...fields.filter(f => f.card && f.type !== 'textarea').map(f => ({ key: '.' + f.key, label: f.label, f, num: ['number', 'price', 'minstock'].includes(f.type) }))];
    return h('table', {}, h('thead', {}, h('tr', {}, cols.map(c => {
      const on = sortKey === c.key;
      return h('th', { class: c.num ? 'num' : '', 'aria-sort': on ? (sortDir === '1' ? 'ascending' : 'descending') : null },
        h('button', { type: 'button', onclick: () => setSort(c.key, on && sortDir === '1' ? '-1' : '1') }, c.label + (on ? (sortDir === '1' ? ' ↑' : ' ↓') : '')));
    }))), h('tbody', {}, shown.map(i => h('tr', {}, cols.map(c => {
      if (c.key === 'name') return h('td', {}, h('button', { type: 'button', class: 'linkish', onclick: () => viewItem(cat, i) }, i.name));
      const v = valueOf(i, c.key);
      return h('td', { class: c.num ? 'num' : '' }, !c.f ? num(v) : v === undefined ? '' :
        dueClass(cat, c.f, v) && i.quantity ? h('span', { class: 'chip ' + dueClass(cat, c.f, v) }, text(c.f, v)) : rich(c.f, v));
    })))));
  }

  const search = h('input', { type: 'search', class: 'search', placeholder: tr('Suchen'), 'aria-label': tr('Suchen'), value: mem.q,
    oninput: () => { mem.q = search.value; draw(); } });
  const select = (key, label, options) => h('div', { class: 'field' }, h('label', { for: 'flt-' + key }, label),
    h('select', { id: 'flt-' + key, onchange: ev => { mem.values[key] = ev.target.value; draw(); } },
      h('option', { value: '' }, tr('Alle')), options.map(([v, l]) => h('option', { value: v, selected: mem.values[key] === String(v) }, l))));
  const panel = h('div', { class: 'filters', hidden: !mem.open },
    select('stock', tr('Bestand'), [['in', tr('Vorhanden')], ['out', tr('Aufgebraucht')]]),
    fields.some(f => ['expiry', 'expiry_year', 'minstock'].includes(f.type)) ? select('status', tr('Hinweis'), Object.entries(STATUS)) : null,
    filterable.map(({ f, options }) => select(f.key, f.label, options.map(o => [String(o), o === true ? tr('Ja') : o === false ? tr('Nein') : f.type === 'rating' ? '★'.repeat(o) : text(f, o)]))));
  const filterBtn = iconBtn('list-filter', tr('Filter'), () => { mem.open = panel.hidden; panel.hidden = !panel.hidden; }, 'bordered');
  const sortable = fields.filter(f => !['textarea', 'tags', 'url', 'bool'].includes(f.type));
  const sortOptions = [['name:1', cat.name_label + ' A–Z'], ['name:-1', cat.name_label + ' Z–A'], ['added:-1', tr('Zuletzt erfasst')], ['added:1', tr('Zuerst erfasst')],
    ['quantity:-1', tr('Menge ↓')], ['quantity:1', tr('Menge ↑')], ...sortable.flatMap(f => [[`.${f.key}:1`, f.label + ' ↑'], [`.${f.key}:-1`, f.label + ' ↓']])];
  if (!sortOptions.some(o => o[0] === sortKey + ':' + sortDir)) [sortKey, sortDir] = ['name', '1'];
  const sortSel = h('select', { 'aria-label': tr('Sortierung'), style: { width: 'auto', 'max-width': '190px' },
    onchange: () => { const at = sortSel.value.lastIndexOf(':'); setSort(sortSel.value.slice(0, at), sortSel.value.slice(at + 1)); } },
    sortOptions.map(([v, l]) => h('option', { value: v }, l)));
  sortSel.value = sortKey + ':' + sortDir;
  const views = h('div', { class: 'segment' }, [['cards', 'layout-grid', tr('Karten')], ['list', 'list', tr('Liste')], ['table', 'table', tr('Tabelle')]].map(([v, ic, l]) =>
    iconBtn(ic, l, ev => {
      view = v; store.set('view-' + id, v);
      views.querySelectorAll('button').forEach(b => { b.classList.toggle('on', b === ev.currentTarget); b.setAttribute('aria-pressed', b === ev.currentTarget); });
      draw();
    }, v === view ? 'on' : '', { 'aria-pressed': String(v === view) })));
  draw();
  return { nodes: [
    h('div', { class: 'bar' }, h('h1', {}, catIcon(cat, true), cat.name, count),
      S.ai ? h('a', { class: 'btn', href: '#assistent/' + cat.id }, icon('message-circle'), tr('Assistent')) : null,
      h('a', { class: 'btn', href: '#anpassen/' + cat.id }, icon('pencil'), tr('Kategorie anpassen'))),
    items.length ? h('div', { class: 'bar' }, search, filterBtn, sortSel, views) : null, panel, area,
    h('button', { type: 'button', class: 'fab', 'aria-label': tr('Eintrag hinzufügen'), title: tr('Eintrag hinzufügen'), onclick: () => editItem(cat, items) }, icon('plus'))] };
}

function viewItem(cat, item) {
  let changed = false;
  const d = openDialog(item.name, { onclose: () => { if (changed) render(); } });
  const count = h('span', { class: 'count' });
  const show = () => { count.textContent = units(cat, item.quantity); minus.disabled = item.quantity === 0; };
  const step = by => guard(async () => { await changeQuantity(item, by); changed = true; show(); });
  const minus = iconBtn('minus', tr('Eins weniger'), step(-1));
  show();
  const rows = visible(cat).filter(f => item.data[f.key] !== undefined);
  d.content.append(...[
    item.image && h('a', { href: photoUrl(item.image), target: '_blank', rel: 'noopener' }, h('img', { class: 'view-photo', src: photoUrl(item.image), alt: tr('Foto: ') + item.name })),
    item.status.length > 0 && h('div', {}, item.status.map(s => h('span', { class: 'chip tag ' + s }, STATUS[s]))),
    h('div', { class: 'stepper', style: { border: '1px solid var(--border)', 'border-radius': '8px' } }, minus, count, iconBtn('plus', tr('Eins mehr'), step(1))),
    h('dl', {}, rows.map(f => [h('dt', {}, f.label), h('dd', {}, rich(f, item.data[f.key]))]), h('dt', {}, tr('Erfasst am')), h('dd', {}, day(item.added))),
  ].filter(Boolean));
  const edit = copy => guard(async () => {
    const { items } = await api(`categories/${cat.id}/items`);
    changed = false; d.close(); editItem(cat, items, item, copy);
  });
  d.foot.append(btn(tr('Löschen'), guard(async () => { changed = false; d.close(); await removeItem(item); }), '', 'trash-2'),
    btn(tr('Duplizieren'), edit(true), '', 'copy'), btn(tr('Bearbeiten'), edit(false), 'primary', 'pencil'));
}

// ── Item form ───────────────────────────────────────────────────────────────
let fieldNo = 0;
/** Input for one field: { node, get, set }. get() returns the raw value. */
function fieldInput(f, value, items) {
  const id = 'fld-' + (++fieldNo);
  const wrap = (input, ...more) => h('div', { class: 'field' + (['textarea', 'tags'].includes(f.type) ? ' wide' : '') }, h('label', { for: id }, f.label), input, ...more);
  const simple = (input, ...more) => ({ node: wrap(f.unit ? h('div', { class: 'with-unit' }, input, h('span', {}, f.unit)) : input, ...more),
    get: () => input.value, set: v => { input.value = v ?? ''; }, focus: () => input.focus() });
  if (f.type === 'textarea') return simple(h('textarea', { id, rows: 3, value: value ?? '' }));
  if (f.type === 'select') {
    const options = [...f.options];
    if (value !== undefined && !options.includes(value)) options.push(value);
    return simple(h('select', { id }, h('option', { value: '' }, '–'), options.map(o => h('option', { value: o, selected: o === value }, o))));
  }
  if (f.type === 'bool') {
    const input = h('input', { type: 'checkbox', id, checked: value === true });
    return { node: h('div', { class: 'field' }, h('span', { class: 'label' }, '\u00a0'), h('label', { class: 'check' }, input, f.label)),
      get: () => input.checked, set: v => { input.checked = v === true; }, focus: () => input.focus() };
  }
  if (f.type === 'rating') {
    let current = value || 0;
    const row = h('div', { class: 'star-input', role: 'group', 'aria-label': f.label });
    const draw = () => row.replaceChildren(...[1, 2, 3, 4, 5].map(n => h('button', { type: 'button', 'aria-label': tr('{n} Sterne', { n }), 'aria-pressed': String(n === current),
      onclick: () => { current = current === n ? 0 : n; draw(); row.children[n - 1].focus(); row.dispatchEvent(new Event('input', { bubbles: true })); } }, icon(n <= current ? 'star-filled' : 'star'))));
    draw();
    return { node: h('div', { class: 'field' }, h('span', { class: 'label' }, f.label), row), get: () => current || null, set: v => { current = v || 0; draw(); }, focus: () => row.firstChild.focus() };
  }
  if (f.type === 'date' || f.type === 'expiry') {
    const input = h('input', { type: 'date', id, value: value ?? '' });
    const quick = (label, months) => h('button', { type: 'button', onclick: () => {
      const d = new Date(), wanted = d.getDate();
      d.setDate(1); d.setMonth(d.getMonth() + months);
      d.setDate(Math.min(wanted, new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate()));
      input.value = [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-');
      input.dispatchEvent(new Event('input', { bubbles: true }));
    } }, label);
    return simple(input, h('div', { class: 'quick' }, f.type === 'date' ? quick(tr('Heute'), 0)
      : [quick(tr('+1 Monat'), 1), quick('+3', 3), quick('+6', 6), quick(tr('+1 Jahr'), 12), quick('+2', 24)]));
  }
  if (f.type === 'tags') {
    const s = simple(h('input', { id, value: (value || []).join(', '), placeholder: tr('Mit Komma trennen'), autocomplete: 'off' }));
    const input = s.node.querySelector('input');
    const known = {};
    items.forEach(i => (i.data[f.key] || []).forEach(t => { known[t] = (known[t] || 0) + 1; }));
    const top = Object.keys(known).sort((a, b) => known[b] - known[a]).slice(0, 10);
    if (top.length) s.node.append(h('div', { class: 'quick' }, top.map(t => h('button', { type: 'button', onclick: () => {
      const now = input.value.split(',').map(x => x.trim()).filter(Boolean);
      if (!now.includes(t)) input.value = [...now, t].join(', ');
      input.dispatchEvent(new Event('input', { bubbles: true }));
    } }, '+ ' + t))));
    return { ...s, set: v => { input.value = (v || []).join(', '); } };
  }
  if (['number', 'price', 'year', 'expiry_year', 'minstock'].includes(f.type)) {
    const s = simple(h('input', { id, inputmode: ['number', 'price'].includes(f.type) ? 'decimal' : 'numeric', value: value ?? '', autocomplete: 'off',
      placeholder: f.type === 'price' ? S.currency : '' }));
    return s;
  }
  if (f.type === 'url') return simple(h('input', { id, inputmode: 'url', value: value ?? '', placeholder: 'https://', autocomplete: 'off' }));
  const list = h('datalist', { id: id + '-list' }, [...new Set(items.map(i => i.data[f.key]).filter(v => typeof v === 'string'))].sort().map(v => h('option', { value: v })));
  return simple(h('input', { id, value: value ?? '', list: id + '-list', autocomplete: 'off' }), list);
}

function editItem(cat, items, item, copy) {
  let image = item ? item.image : null, dirty = false;
  const isNew = !item || copy;
  const d = openDialog(copy ? tr('Duplizieren') : item ? tr('Bearbeiten') : tr('Neuer Eintrag: ') + cat.name, {
    canClose: () => !dirty || ask(tr('Änderungen verwerfen?'), tr('Der Eintrag wurde noch nicht gespeichert.'), tr('Verwerfen')) });
  const name = h('input', { id: 'item-name', value: item ? item.name : '', required: true, autocomplete: 'off', maxlength: 300 });
  const quantity = h('input', { id: 'item-qty', type: 'number', min: 0, step: 1, inputmode: 'numeric', value: item ? item.quantity : 1 });
  const fields = visible(cat);
  const inputs = fields.map(f => ({ f, ...fieldInput(f, item ? item.data[f.key] : undefined, items) }));
  const preview = h('div', { class: 'preview' });
  const file = h('input', { type: 'file', accept: 'image/*', hidden: true, onchange: guard(upload) });
  const pick = btn(tr('Foto'), () => file.click(), '', 'camera');
  const drop = btn(tr('Entfernen'), () => { image = null; dirty = true; showPhoto(); }, '', 'x');
  const recognise = btn(tr('Mit KI ausfüllen'), busy(analyse), '', 'sparkles');
  const save = btn(tr('Speichern'), busy(submit), 'primary', 'check');
  const error = h('p', { class: 'error-text', role: 'alert', hidden: true });

  function showPhoto() {
    preview.replaceChildren(image ? h('img', { src: photoUrl(image), alt: tr('Vorschau') }) : icon(cat.icon));
    drop.hidden = !image; recognise.hidden = !S.ai;
  }
  async function upload() {
    if (!file.files[0]) return;
    const form = new FormData();
    form.append('image', file.files[0]);
    file.value = '';
    pick.disabled = save.disabled = true;
    preview.replaceChildren(h('i', { class: 'lucide lucide-loader-circle lucide-spin' }));
    try { image = (await api('images', 'POST', form)).image; dirty = true; }
    finally { pick.disabled = save.disabled = false; showPhoto(); }
  }
  async function analyse() {
    if (!image && !name.value.trim()) return toast(tr('Zuerst ein Foto oder einen Namen erfassen'), { error: true });
    const known = {};
    inputs.forEach(i => { known[i.f.key] = i.get(); });
    const label = recognise.lastChild;
    label.textContent = tr('Wird erkannt …');
    try {
      const res = await api(`categories/${cat.id}/analyze`, 'POST', { image, name: name.value, data: known });
      let filled = 0;
      if (res.name && !name.value.trim()) { name.value = res.name; filled++; }
      // Only fill gaps, never overwrite what the user typed.
      inputs.forEach(i => {
        const now = i.get();
        if (res.data[i.f.key] !== undefined && (now === '' || now === null || now === false)) { i.set(res.data[i.f.key]); filled++; }
      });
      if (filled) dirty = true;
      toast(filled ? tr('{n} ausgefüllt, bitte prüfen', { n: filled + ' ' + (filled === 1 ? tr('Feld') : tr('Felder')) }) : tr('Nichts Neues erkannt'));
    } finally { label.textContent = tr('Mit KI ausfüllen'); }
  }
  async function submit() {
    error.hidden = true;
    const data = {};
    inputs.forEach(i => { data[i.f.key] = i.get(); });
    // Hidden fields are not in the form but keep their values.
    cat.fields.filter(f => f.hidden).forEach(f => { if (item && item.data[f.key] !== undefined) data[f.key] = item.data[f.key]; });
    const payload = { name: name.value, quantity: quantity.value === '' ? null : Number(quantity.value), image, data };
    try { await api(isNew ? `categories/${cat.id}/items` : 'items/' + item.id, isNew ? 'POST' : 'PUT', payload); }
    catch (e) {
      error.textContent = e.message; error.hidden = false;
      const bad = inputs.find(i => i.f.key === e.info?.field);
      if (bad) bad.focus(); else if (!name.value.trim()) name.focus();
      error.scrollIntoView({ block: 'nearest' });
      return;
    }
    d.close();
    await render();
    toast(tr('Gespeichert'));
  }
  const form = h('form', { class: 'form-grid', onsubmit: ev => { ev.preventDefault(); if (!save.disabled) save.click(); } },
    h('div', { class: 'field wide' }, h('label', { for: 'item-name' }, cat.name_label + ' *'), name),
    h('div', { class: 'field' }, h('label', { for: 'item-qty' }, tr('Menge ({unit})', { unit: cat.unit_many })), quantity),
    inputs.map(i => i.node), h('button', { type: 'submit', hidden: true }));
  d.content.append(h('div', { class: 'photo-edit' }, preview, h('div', { class: 'actions' }, pick, recognise, drop, file)), form, error,
    h('p', { class: 'sub' }, tr('Fehlt ein Feld? '), h('a', { href: '#anpassen/' + cat.id, onclick: async ev => {
      if (!dirty) return;
      ev.preventDefault();
      if (await ask(tr('Änderungen verwerfen?'), tr('Der Eintrag wurde noch nicht gespeichert.'), tr('Verwerfen'))) { d.close(); go('anpassen/' + cat.id); }
    } }, tr('Felder dieser Kategorie anpassen'))));
  d.content.addEventListener('input', () => { dirty = true; });
  d.foot.append(btn(tr('Abbrechen'), () => d.head.querySelector('button').click()), save);
  showPhoto();
  if (isNew && matchMedia('(hover: hover)').matches) name.focus();
}

// ── Templates ───────────────────────────────────────────────────────────────
function pageTemplates() {
  const list = h('div', {});
  const used = new Set(S.categories.map(c => c.name));
  const search = h('input', { type: 'search', class: 'search', placeholder: tr('Vorlage suchen'), 'aria-label': tr('Vorlage suchen'), oninput: draw });
  function draw() {
    const q = search.value.trim().toLowerCase();
    const hit = S.templates.filter(t => (t.name + ' ' + t.group).toLowerCase().includes(q));
    const own = h('a', { class: 'tile add', href: '#neu/eigene' }, h('span', { class: 'cat-icon' }, icon('plus')), h('strong', {}, tr('Eigene Kategorie')),
      h('span', { class: 'sub' }, tr('Leer starten und alle Felder selbst festlegen')));
    list.replaceChildren(h('div', { class: 'tiles' }, own), ...[...new Set(hit.map(t => t.group))].flatMap(group => [h('p', { class: 'section-title' }, group),
      h('div', { class: 'tiles' }, hit.filter(t => t.group === group).map(t => h('a', { class: 'tile' + (t.names.some(n => used.has(n)) ? ' off' : ''), style: { '--cat': t.color }, href: '#neu/' + t.id },
        catIcon(t), h('strong', {}, t.name),
        h('span', { class: 'sub' }, t.names.some(n => used.has(n)) ? tr('Bereits vorhanden') : t.description || t.fields.slice(0, 4).map(f => f.label).join(', ') + ' …'))))]));
  }
  draw();
  return { nodes: [h('div', { class: 'bar' }, h('h1', {}, tr('Kategorie hinzufügen')), search),
    h('p', { class: 'sub', style: { 'margin-bottom': '1rem' } }, tr('Jede Vorlage ist nur ein Startpunkt: Felder kannst du vor dem Speichern und später jederzeit ändern.')), list] };
}

// ── Category editor ─────────────────────────────────────────────────────────
function pageEditor(id, templateId, part) {
  const old = id ? catById(id) || missing() : null;
  const blank = { name: '', icon: 'package', color: '#3f7fbf', unit_one: tr('Stück'), unit_many: LANG === 'de' ? tr('Stück') : tr('Stück (Mehrzahl)'), name_label: tr('Name'), warn_days: 30, scan_prompt: '', chat_prompt: '',
    fields: [{ key: 'notes', label: tr('Notizen'), type: 'textarea', options: [], unit: '', card: true, filter: false, hidden: false, chat: true }] };
  const source = old || (templateId === 'eigene' ? blank : S.templates.find(t => t.id === templateId)) || missing();
  const c = structuredClone(source);
  const touch = () => { leaveCheck = true; };

  const input = (key, label, attrs = {}) => h('div', { class: 'field' }, h('label', { for: 'c-' + key }, label),
    h('input', { id: 'c-' + key, value: c[key], autocomplete: 'off', ...attrs, oninput: ev => { c[key] = attrs.type === 'number' ? ev.target.valueAsNumber : ev.target.value; } }));
  const icons = h('div', { class: 'icon-grid', style: { '--cat': c.color } }, S.icons.map(name => h('button', { type: 'button', title: name, 'aria-label': tr('Symbol ') + name,
    'aria-pressed': String(name === c.icon), onclick: ev => {
      c.icon = name; touch();
      icons.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b === ev.currentTarget)));
    } }, icon(name))));
  const color = h('div', { class: 'field' }, h('label', { for: 'c-color' }, tr('Farbe')), h('input', { type: 'color', id: 'c-color', value: c.color,
    oninput: ev => { c.color = ev.target.value; icons.style.setProperty('--cat', c.color); } }));

  const rows = h('div', {});
  const open = new Set();
  function drawFields(focus) {
    rows.replaceChildren(...c.fields.map((f, i) => {
      const redraw = fn => () => { fn(); touch(); drawFields(); };
      const move = by => () => {
        c.fields.splice(i + by, 0, c.fields.splice(i, 1)[0]); touch(); drawFields();
        const b = rows.children[i + by].querySelectorAll('.arrows button');
        (b[by < 0 ? 0 : 1].disabled ? b[by < 0 ? 1 : 0] : b[by < 0 ? 0 : 1]).focus();
      };
      const toggle = (key, label) => h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: f[key], onchange: ev => { f[key] = ev.target.checked; } }), label);
      const label = h('input', { class: 'f-label', value: f.label, placeholder: tr('Feldname'), 'aria-label': tr('Feldname'), maxlength: 100, oninput: ev => { f.label = ev.target.value; } });
      if (focus === i) setTimeout(() => label.focus());
      const more = open.has(f) && h('div', { class: 'field-more' },
        f.type === 'select' && h('div', { class: 'field wide' }, h('label', {}, tr('Auswahlwerte (einer pro Zeile)'),
          h('textarea', { rows: Math.min(Math.max(f.options.length + 1, 4), 12), value: f.options.join('\n'),
            oninput: ev => { f.options = ev.target.value.split('\n').map(x => x.trim()).filter(Boolean); } }))),
        ['number', 'text', 'select', 'year'].includes(f.type) && h('div', { class: 'field wide' }, h('label', {}, tr('Einheit (optional, z. B. g, cm, Min.)'),
          h('input', { value: f.unit, maxlength: 20, oninput: ev => { f.unit = ev.target.value; } }))),
        toggle('card', tr('Auf der Karte und in der Tabelle zeigen')),
        !['textarea', 'url'].includes(f.type) && toggle('filter', tr('Als Filter anbieten')),
        h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: f.chat !== false, onchange: ev => { f.chat = ev.target.checked; } }), tr('Dem Assistenten mitgeben')));
      return h('div', { class: 'field-row' + (f.hidden ? ' is-hidden' : '') },
        h('div', { class: 'field-main' },
          h('span', { class: 'arrows' }, iconBtn('arrow-up', tr('Nach oben'), move(-1), '', { disabled: i === 0 }), iconBtn('arrow-down', tr('Nach unten'), move(1), '', { disabled: i === c.fields.length - 1 })),
          label,
          h('select', { class: 'f-type', 'aria-label': tr('Feldtyp'), onchange: ev => { f.type = ev.target.value; if (f.type === 'select') open.add(f); touch(); drawFields(); } },
            Object.entries(S.field_types).map(([v, l]) => h('option', { value: v, selected: v === f.type }, l))),
          h('span', { class: 'tools' },
            iconBtn('settings', tr('Optionen'), () => { if (open.has(f)) open.delete(f); else open.add(f); drawFields(); }, open.has(f) ? 'on' : '', { 'aria-expanded': String(open.has(f)) }),
            iconBtn(f.hidden ? 'eye-off' : 'eye', f.hidden ? tr('Wieder einblenden') : tr('Ausblenden (Werte bleiben erhalten)'), redraw(() => { f.hidden = !f.hidden; })),
            iconBtn('trash-2', tr('Feld löschen'), redraw(() => { c.fields.splice(i, 1); })))), more);
    }));
  }
  drawFields();
  const addField = btn(tr('Feld hinzufügen'), () => {
    const f = { key: '', label: '', type: 'text', options: [], unit: '', card: true, filter: false, hidden: false, chat: true };
    c.fields.push(f); open.add(f); touch(); drawFields(c.fields.length - 1);
  }, '', 'plus');

  // A template with the same name or the built-in text serves as suggestion.
  const suggestion = key => (S.templates.find(t => t.names.includes(c.name.trim())) || {})[key] || (key === 'chat_prompt' ? S.default_chat_prompt : '');
  const prompt = (key, label, hint, placeholder) => {
    const area = h('textarea', { id: 'c-' + key, rows: 9, maxlength: 8000, value: c[key] || '', placeholder, oninput: ev => { c[key] = ev.target.value; } });
    return h('div', { class: 'panel' }, h('label', { for: 'c-' + key }, h('strong', {}, label)), h('p', { class: 'sub', style: { margin: '.25rem 0 .75rem' } }, hint), area,
      h('div', { class: 'bar', style: { margin: '.75rem 0 0' } }, btn(tr('Vorschlag einsetzen'), guard(async () => {
        const s = suggestion(key);
        if (!s) return toast(tr('Für diese Kategorie gibt es keinen Vorschlag'));
        if (area.value.trim() && area.value !== s && !await ask(tr('Text ersetzen?'), tr('Dein bisheriger Text wird durch den Vorschlag ersetzt.'), tr('Ersetzen'))) return;
        area.value = c[key] = s; touch();
      }), '', 'sparkles')));
  };
  const aiPart = h('div', { style: { 'scroll-margin-top': '70px' } }, h('h2', {}, tr('KI-Anweisungen')),
    prompt('scan_prompt', tr('Beim Erfassen'), tr('Wird bei «Mit KI ausfüllen» mitgegeben. Nenne die Felder beim Namen und beschreibe, was hinein soll. Angaben wie Kaufpreis, Lagerort, Bewertung oder Kaufdatum füllt die KI nur aus, wenn du sie hier erwähnst.'),
      tr('z. B. «Set-Nummer: die 4- bis 6-stellige Zahl auf der Schachtel. Teile: Anzahl laut Schachtel, nicht raten.»')),
    prompt('chat_prompt', tr('Für den Assistenten'), tr('Bestimmt, wie der Assistent bei dieser Kategorie antwortet, und wird bei jeder Frage mitgegeben. Leer = Standard. Die Liste deiner Einträge erhält er automatisch.'),
      tr('z. B. «Du bist LEGO-Experte. Schlage nur Sets vor, die zu meinen Themenwelten passen.»')));
  if (part === 'ki') setTimeout(() => aiPart.scrollIntoView(), 80);

  const send = confirm => {
    const payload = { ...c, confirm };
    return old ? api('categories/' + old.id, 'PUT', payload) : api('categories', 'POST', payload);
  };
  const save = btn(old ? tr('Speichern') : tr('Kategorie anlegen'), busy(async () => {
    let res;
    try { res = await send(false); }
    catch (e) {
      if (e.status !== 409 || !e.info.losses) throw e;
      const lines = e.info.losses.map(l => tr('«{name}»', { name: l.label }) + `: ${l.count} ${l.count === 1 ? tr('Wert') : tr('Werte')} ` + (l.removed ? tr('im gelöschten Feld') : tr('passen nicht zum neuen Typ')));
      if (!await ask(tr('Werte gehen verloren'), [...lines, tr('Das lässt sich nicht rückgängig machen. Tipp: Ein ausgeblendetes Feld behält seine Werte.')], tr('Trotzdem speichern'))) return;
      res = await send(true);
    }
    leaveCheck = null;
    go('k/' + res.category.id);
  }), 'primary', 'check');
  const remove = old && btn(tr('Kategorie löschen'), guard(async () => {
    const n = old.item_count;
    if (!await ask(tr('«{name}» löschen?', { name: old.name }), n ? tr('Die Kategorie enthält {n}, die mitgelöscht werden.', { n: n + (n === 1 ? tr(' Eintrag') : tr(' Einträge')) }) : tr('Die Kategorie ist leer.'), tr('Löschen'))) return;
    await api('categories/' + old.id, 'DELETE');
    leaveCheck = null; location.hash = '';
    toast(tr('«{name}» gelöscht', { name: old.name }), { undo: async () => { await api(`categories/${old.id}/restore`, 'POST', {}); await render(); } });
  }), 'danger', 'trash-2');

  const page = h('div', { oninput: touch },
    h('div', { class: 'bar' }, h('h1', {}, old ? tr('Kategorie anpassen') : tr('Neue Kategorie')), remove),
    h('div', { class: 'panel' }, h('div', { class: 'form-grid' }, input('name', tr('Name der Kategorie *'), { maxlength: 100 }), color,
      input('unit_one', tr('Einheit, Einzahl (z. B. Packung)'), { maxlength: 30 }), input('unit_many', tr('Einheit, Mehrzahl (z. B. Packungen)'), { maxlength: 30 }),
      input('name_label', tr('Bezeichnung des Namensfelds'), { maxlength: 60 }), input('warn_days', tr('Vor Ablauf warnen (Tage)'), { type: 'number', min: 0, max: 3650 }),
      h('div', { class: 'wide' }, h('span', { class: 'label' }, tr('Symbol')), icons))),
    h('h2', {}, tr('Informationsfelder')),
    h('p', { class: 'sub', style: { 'margin-bottom': '.75rem' } }, tr('Name, Menge und Foto hat jeder Eintrag. Alles Weitere bestimmst du hier: umbenennen, Typ ändern, verschieben, ausblenden, löschen.')),
    rows, addField, aiPart,
    h('div', { class: 'sticky-foot' }, h('a', { class: 'btn', href: old ? '#k/' + old.id : '#neu' }, tr('Abbrechen')), save));
  return { nodes: [page], narrow: true };
}

// ── Timeline ────────────────────────────────────────────────────────────────
const ACTIONS = { added: ['plus', tr('erfasst'), '+'], restocked: ['arrow-up', tr('aufgestockt'), '+'], consumed: ['arrow-down', tr('entnommen'), '−'], removed: ['trash-2', tr('gelöscht'), '−'] };
async function pageTimeline() {
  let category = '', last = null;
  const list = h('div', { class: 'panel' });
  const more = btn(tr('Ältere anzeigen'), busy(() => load(false)));
  async function load(reset) {
    if (reset) last = null;
    const res = await api('timeline?category=' + category + (last ? '&before=' + last : ''));
    if (reset) list.replaceChildren();
    res.entries.forEach(e => {
      const cat = catById(e.category_id), [ic, word, sign] = ACTIONS[e.action];
      list.append(h('div', { class: 'log' }, catIcon(cat, true), h('div', { class: 'grow' },
        e.available ? h('button', { type: 'button', onclick: guard(async () => viewItem(cat, (await api('items/' + e.item_id)).item)) }, e.item_name) : e.item_name,
        h('div', { class: 'sub' }, icon(ic), ` ${word} · ${day(e.timestamp)}, ${e.timestamp.slice(11, 16)}`)), h('span', { class: 'sub' }, sign + units(cat, e.quantity))));
      last = e.id;
    });
    if (!list.children.length) list.append(h('p', { class: 'sub' }, tr('Noch keine Einträge.')));
    more.hidden = !res.more;
  }
  await load(true);
  const pick = h('select', { 'aria-label': tr('Kategorie'), style: { width: 'auto' }, onchange: guard(() => { category = pick.value; return load(true); }) },
    h('option', { value: '' }, tr('Alle Kategorien')), S.categories.map(c => h('option', { value: c.id }, c.name)));
  return { nodes: [h('div', { class: 'bar' }, h('h1', {}, tr('Verlauf')), pick), list, more], narrow: true };
}

// ── Statistics ──────────────────────────────────────────────────────────────
async function pageStats(id) {
  if (!S.categories.length) return { nodes: [h('div', { class: 'empty-state' }, icon('chart-column'), h('p', {}, tr('Lege zuerst eine Kategorie an.')), h('a', { class: 'btn primary', href: '#neu' }, tr('Kategorie hinzufügen')))] };
  const cat = id ? catById(id) || missing() : S.categories.reduce((a, b) => b.item_count > a.item_count ? b : a);
  const s = await api(`categories/${cat.id}/stats`);
  const figure = (value, label, sub) => h('div', { class: 'figure' }, h('b', {}, value), h('span', { class: 'sub' }, label, sub ? h('br') : '', sub || ''));
  const bars = values => { const max = Math.max(...values.map(v => v[1]), 1); return values.map(([label, n]) => h('div', { class: 'bar-row' }, h('span', {}, label),
    h('span', { class: 'track' }, h('span', { class: 'fill', style: { width: (n / max * 100) + '%' } })), h('span', {}, num(n)))); };
  const pick = h('select', { 'aria-label': tr('Kategorie'), style: { width: 'auto' }, onchange: () => go('statistik/' + pick.value) },
    S.categories.map(c => h('option', { value: c.id, selected: c.id === cat.id }, c.name)));
  const known = n => n < s.items ? tr('bei {n} von {total} Einträgen erfasst', { n, total: s.items }) : '';
  const month = m => new Date(m + '-01T00:00').toLocaleDateString(LOCALE, { month: 'short', year: 'numeric' });
  const moves = s.months.filter(m => m.in || m.out);
  return { narrow: true, nodes: [
    h('div', { class: 'bar' }, h('h1', {}, catIcon(cat, true), tr('Statistik')), pick),
    h('div', { class: 'figures' }, figure(num(s.quantity), cat.unit_many + tr(' vorhanden')), figure(num(s.items), tr('verschiedene Einträge'), s.empty ? s.empty + tr(' aufgebraucht') : ''),
      s.sums.map(x => figure(money(x.total), x.label + ' total', known(x.known))), s.averages.map(x => figure('Ø ' + num(x.value), x.label, known(x.known))),
      Object.keys(STATUS).filter(k => s.alerts[k]).map(k => figure(num(s.alerts[k]), STATUS[k]))),
    h('div', { class: 'chart-cols' },
      moves.length ? h('section', { class: 'panel' }, h('h2', {}, tr('Zu- und Abgänge, 12 Monate')), h('table', {}, h('thead', {}, h('tr', {}, h('th', {}, tr('Monat')), h('th', { class: 'num' }, tr('Zugang')), h('th', { class: 'num' }, tr('Abgang')))),
        h('tbody', {}, moves.reverse().map(m => h('tr', {}, h('td', {}, month(m.month)), h('td', { class: 'num' }, num(m.in)), h('td', { class: 'num' }, num(m.out))))))) : null,
      s.groups.map(g => h('section', { class: 'panel' }, h('h2', {}, g.label), bars(g.values), g.more ? h('p', { class: 'sub' }, tr('und {n} weitere', { n: g.more })) : '')))] };
}

// ── Assistant ───────────────────────────────────────────────────────────────
/** Small, safe Markdown subset: builds DOM nodes, never HTML strings. */
function markdown(source, onItem) {
  const inline = str => {
    const out = [], re = /\*\*(.+?)\*\*|\*([^*\s][^*]*)\*|`([^`]+)`|\[((?:[^[\]]|\[[^[\]]*\])*)\]\(([^)\s]+)\)/g;
    let at = 0, m;
    while ((m = re.exec(str))) {
      out.push(str.slice(at, m.index));
      at = re.lastIndex;
      const item = m[5] && m[5].match(/^item:(\d+)$/);
      if (m[1]) out.push(h('strong', {}, inline(m[1])));
      else if (m[2]) out.push(h('em', {}, inline(m[2])));
      else if (m[3]) out.push(h('code', {}, m[3]));
      else if (item) out.push(h('button', { type: 'button', class: 'item-link', onclick: () => onItem(Number(item[1])) }, m[4]));
      else if (/^https?:\/\//.test(m[5])) out.push(h('a', { href: m[5], target: '_blank', rel: 'noopener noreferrer' }, m[4]));
      else out.push(m[4]);
    }
    return [...out, str.slice(at)];
  };
  const nodes = [];
  let list = null, para = null;
  for (const line of source.split('\n')) {
    const li = line.match(/^\s*(?:([-*•])|\d+[.)])\s+(.*)/), head = line.match(/^#{1,6}\s+(.*)/);
    if (li) {
      const tag = li[1] ? 'ul' : 'ol';
      para = null;
      if (!list || list.localName !== tag) nodes.push(list = h(tag, tag === 'ol' ? { start: parseInt(line, 10) } : {}));
      list.append(h('li', {}, inline(li[2])));
    } else if (!line.trim()) { para = null; if (list && list.localName === 'ul') list = null; }
    else if (head) { list = para = null; nodes.push(h('p', {}, h('strong', {}, inline(head[1])))); }
    else if (list && /^\s{2,}/.test(line)) list.lastChild.append(h('br'), ...inline(line.trim()));
    else {
      list = null;
      if (para) para.append(h('br'), ...inline(line)); else nodes.push(para = h('p', {}, inline(line)));
    }
  }
  return nodes;
}

async function pageAssistant(categoryId, chatId) {
  const mine = renderId;
  const title = h('h1', {}, icon('message-circle'), tr('Assistent'));
  if (!S.categories.length || !S.ai) return { narrow: true, nodes: [h('div', { class: 'bar' }, title), h('div', { class: 'empty-state' }, icon('message-circle'),
    h('p', {}, S.ai ? tr('Lege zuerst eine Kategorie an.') : tr('Der Assistent braucht einen KI-Anbieter. Trage ihn in Home Assistant auf der Konfigurationsseite des Add-ons ein.')),
    S.ai ? h('a', { class: 'btn primary', href: '#neu' }, tr('Kategorie hinzufügen')) : null)] };
  const cat = categoryId ? catById(categoryId) || missing() : catById(store.get('assistant')) || S.categories[0];
  store.set('assistant', cat.id);
  let chat = chatId ? Number(chatId) : null, image = null, sending = false;
  if (!categoryId) {
    // Continue a conversation from the last hour, otherwise start fresh.
    const [last] = (await api(`categories/${cat.id}/chats`)).chats;
    if (last && Date.now() - new Date(last.updated) < 36e5) chat = last.id;
  }
  const alive = () => mine === renderId;
  const address = () => {
    const hash = `#assistent/${cat.id}` + (chat ? '/' + chat : '');
    if (location.hash !== hash) history.replaceState(null, '', hash);
    currentHash = hash;
  };

  const pick = h('select', { 'aria-label': tr('Kategorie'), style: { width: 'auto' }, onchange: () => go('assistent/' + pick.value) },
    S.categories.map(c => h('option', { value: c.id, selected: c.id === cat.id }, c.name)));
  const thread = h('div', { class: 'thread', role: 'log', 'aria-live': 'polite' });
  const box = h('textarea', { rows: 1, placeholder: tr('Frage zu «{name}»', { name: cat.name }), 'aria-label': tr('Nachricht'), maxlength: 4000,
    oninput: grow, onkeydown: ev => { if (ev.key === 'Enter' && !ev.shiftKey && !ev.isComposing && matchMedia('(hover: hover)').matches) { ev.preventDefault(); submit(); } } });
  const file = h('input', { type: 'file', accept: 'image/*', hidden: true, onchange: guard(attach) });
  const clip = iconBtn('camera', tr('Foto anhängen'), () => file.click());
  const sendBtn = iconBtn('send', tr('Senden'), () => submit(), 'send');
  const attached = h('div', { class: 'attached', hidden: true });

  function grow() { box.style.height = 'auto'; box.style.height = Math.min(box.scrollHeight + 2, 160) + 'px'; }
  function lock(on) { sending = on; sendBtn.disabled = clip.disabled = on; }
  function showAttached() {
    attached.hidden = !image;
    attached.replaceChildren(...(image ? [h('img', { src: photoUrl(image), alt: tr('Angehängtes Foto') }), iconBtn('x', tr('Foto entfernen'), () => { image = null; showAttached(); })] : []));
  }
  async function attach() {
    if (!file.files[0]) return;
    const form = new FormData();
    form.append('image', file.files[0]);
    file.value = '';
    lock(true);
    try { image = (await api('images', 'POST', form)).image; } finally { lock(false); }
    showAttached();
  }
  const openItem = guard(async id => { const { item } = await api('items/' + id); await loadState(); viewItem(catById(item.category_id), item); });

  function card(m) {
    const { state, proposal: p, item_id } = m.action;
    if (state === 'unusable') return h('p', { class: 'sub' }, icon('triangle-alert'), tr(' Der Vorschlag war nicht lesbar. Formuliere die Änderung bitte noch einmal.'));
    const label = { add: tr('Hinzufügen'), edit: tr('Ändern'), delete: tr('Löschen') }[p.kind];
    const rows = [];
    const row = (name, value, old) => rows.push(h('dt', {}, name), h('dd', {}, old !== undefined && old !== '' ? [h('s', {}, old), ' → '] : null, value));
    if (p.new_name) row(cat.name_label, p.new_name, p.name);
    if (p.quantity !== undefined) row(tr('Menge'), units(cat, p.quantity), p.old_quantity === undefined ? undefined : num(p.old_quantity));
    cat.fields.filter(f => p.data && f.key in p.data).forEach(f => {
      const value = p.data[f.key], old = p.old && p.old[f.key];
      row(f.label, value === null ? tr('leeren') : text(f, value), f.type === 'textarea' ? undefined : text(f, old));
    });
    const act = accept => busy(async () => {
      const res = await api(`chat-messages/${m.id}/action`, 'POST', { accept });
      if (!alive()) return;
      m.action = res.message.action;
      if (accept) await loadState();
      draw();
    });
    const done = { done: { add: tr('Hinzugefügt. Leere Felder ergänzt die KI im Hintergrund.'), edit: tr('Geändert.'), delete: tr('Gelöscht.') }[p.kind], dismissed: tr('Verworfen.') }[state];
    return h('div', { class: 'proposal' }, h('div', { class: 'proposal-head' }, p.image ? h('img', { src: photoUrl(p.image), alt: '' }) : catIcon(cat, true),
      h('div', {}, h('span', { class: 'sub' }, state === 'pending' ? tr('Vorschlag: {what} (noch nicht gespeichert)', { what: label }) : label), h('strong', {}, p.name))), h('dl', {}, rows),
      done ? h('p', { class: 'sub' }, icon(state === 'done' ? 'check' : 'x'), ' ' + done, ' ',
        state === 'done' && p.kind !== 'delete' ? h('button', { type: 'button', class: 'item-link', onclick: () => openItem(item_id) }, tr('Eintrag öffnen')) : null)
        : h('div', { class: 'bar' }, btn(tr('Verwerfen'), act(false)), btn(label, act(true), p.kind === 'delete' ? 'danger' : 'primary', p.kind === 'delete' ? 'trash-2' : 'check')));
  }
  let messages = [];
  function draw() {
    if (!messages.length) {
      const ideas = [tr('Gib mir einen Überblick über meine Sammlung.'), visible(cat).some(f => f.type.startsWith('expiry')) ? tr('Was sollte ich als Nächstes verbrauchen?') : null, tr('Was fehlt in meiner Sammlung?')].filter(Boolean);
      thread.replaceChildren(h('div', { class: 'empty-state' }, catIcon(cat), h('p', {}, tr('Frag etwas zu «{name}» oder schicke ein Foto. Der Assistent kann auch Einträge vorschlagen, gespeichert wird erst nach deiner Bestätigung.', { name: cat.name })),
        h('div', { class: 'quick' }, ideas.map(q => h('button', { type: 'button', onclick: () => { box.value = q; submit(); } }, q)))));
      return;
    }
    thread.replaceChildren(...messages.map(m => h('div', { class: 'msg ' + m.role + (m.state === 'failed' ? ' failed' : '') },
      m.image ? h('a', { href: photoUrl(m.image), target: '_blank', rel: 'noopener' }, h('img', { src: photoUrl(m.image), alt: tr('Foto') })) : null,
      m.state === 'pending' ? h('p', { class: 'sub' }, icon('loader-circle lucide-spin'), tr(' Denkt nach …'))
        : m.role === 'user' ? h('p', {}, m.content) : markdown(m.content || (m.state === 'failed' ? tr('Die Antwort wurde durch einen Neustart unterbrochen.') : ''), openItem),
      m.action ? card(m) : null)));
  }
  const toEnd = () => window.scrollTo({ top: document.documentElement.scrollHeight });
  async function load() {
    const res = await api('chats/' + chat);
    messages = res.messages;
    if (!alive()) return false;
    draw();
    return messages.some(m => m.state === 'pending');
  }
  async function follow() {
    lock(true);
    let misses = 0;
    while (alive()) {
      await new Promise(r => setTimeout(r, 1500));
      if (!alive()) return;
      try {
        const { messages: now } = await api('chats/' + chat);
        misses = 0;
        if (!alive()) return;
        if (now.some(m => m.state === 'pending')) continue;
        messages = now; draw(); toEnd();
        break;
      } catch (e) { if (e.status === 404 || ++misses > 5) { lock(false); throw e; } }
    }
    lock(false);
  }
  const submit = guard(async () => {
    const message = box.value.trim();
    if (sending || (!message && !image)) return;
    lock(true);
    try {
      const res = await api(`categories/${cat.id}/chat`, 'POST', { message, image, chat_id: chat });
      if (!alive()) return;
      chat = res.chat_id; image = null; box.value = '';
      address(); grow(); showAttached();
      await load(); toEnd();
    } catch (e) { lock(false); throw e; }
    await follow();
  });

  const showHistory = guard(async () => {
    const { chats } = await api(`categories/${cat.id}/chats`);
    const d = openDialog(tr('Unterhaltungen: ') + cat.name, { small: true });
    const empty = () => h('p', { class: 'sub' }, tr('Noch keine Unterhaltungen.'));
    d.content.append(...(chats.length ? chats.map(c => {
      const row = h('div', { class: 'log' }, h('div', { class: 'grow' }, h('button', { type: 'button', onclick: () => { d.close(); go(`assistent/${cat.id}/${c.id}`); } }, c.title),
        h('div', { class: 'sub' }, day(c.updated) + ', ' + c.updated.slice(11, 16))), iconBtn('trash-2', tr('«{name}» löschen', { name: c.title }), guard(async () => {
        if (!await ask(tr('Unterhaltung löschen?'), tr('«{name}» wird endgültig gelöscht. Deine Einträge bleiben erhalten.', { name: c.title }), tr('Löschen'))) return;
        await api('chats/' + c.id, 'DELETE');
        row.remove();
        if (c.id === chat) { d.close(); go('assistent/' + cat.id); } else if (!d.content.children.length) d.content.append(empty());
      })));
      return row;
    }) : [empty()]));
  });
  const showPrompt = guard(async () => {
    const { prompt } = await api(`categories/${cat.id}/chat-prompt`);
    const d = openDialog(tr('Was die KI erhält'));
    d.content.append(h('p', { class: 'sub' }, tr('Dieser Text geht mit jeder Frage an «{provider}», dazu die Unterhaltung und angehängte Fotos. Den ersten Teil bestimmst du in der Kategorie.', { provider: S.ai_provider })), h('pre', { class: 'prompt' }, prompt));
    d.foot.append(h('a', { class: 'btn', href: `#anpassen/${cat.id}/ki` }, icon('pencil'), tr('Anweisungen bearbeiten')));
  });

  if (chat) {
    address();
    if (await load()) follow().catch(e => toast(e.message, { error: true }));
  } else { address(); draw(); }
  setTimeout(() => { if (alive() && messages.length) toEnd(); }, 50);
  return { narrow: true, nodes: [
    h('div', { class: 'bar' }, title, pick, iconBtn('history', tr('Frühere Unterhaltungen'), showHistory, 'bordered'), iconBtn('info', tr('Was die KI erhält'), showPrompt, 'bordered'),
      iconBtn('plus', tr('Neue Unterhaltung'), () => { history.replaceState(null, '', '#assistent/' + cat.id); render(); }, 'bordered')),
    thread, h('div', { class: 'composer' }, attached, h('div', { class: 'composer-row' }, clip, box, sendBtn, file))] };
}

// ── Settings ────────────────────────────────────────────────────────────────
function pageSettings() {
  const pick = (key, label, options, fallback) => h('div', { class: 'field' }, h('label', { for: 's-' + key }, label),
    h('select', { id: 's-' + key, onchange: ev => { store.set(key, ev.target.value); window.applyTheme(); } },
      options.map(([v, l]) => h('option', { value: v, selected: v === store.get(key, fallback) }, l))));
  const file = h('input', { type: 'file', accept: '.zip', hidden: true, onchange: guard(async () => {
    if (!file.files[0]) return;
    const form = new FormData();
    form.append('file', file.files[0]);
    file.value = '';
    toast(tr('Sicherung wird eingelesen …'));
    const r = await api('import', 'POST', form);
    await render();
    toast(tr('{items} Einträge und {categories} Kategorien importiert', r) + (r.skipped ? tr(', {n} waren schon da', { n: r.skipped }) : ''));
  }) });
  return { narrow: true, nodes: [
    h('div', { class: 'bar' }, h('h1', {}, tr('Einstellungen'))),
    h('section', { class: 'panel' }, h('h2', {}, tr('Darstellung')), h('div', { class: 'form-grid' },
      pick('theme', tr('Farbschema'), [['modern', 'Modern'], ['homeassistant', 'Home Assistant'], ['noir', 'Noir'], ['classic', 'Classic'], ['vineyard', 'Vineyard'], ['champagne', 'Champagne'], ['slate', 'Slate'], ['burgundy', 'Burgundy']], 'modern'),
      pick('mode', tr('Hell / Dunkel'), [['system', tr('Wie das Gerät')], ['light', tr('Hell')], ['dark', tr('Dunkel')]], 'system'))),
    h('section', { class: 'panel' }, h('h2', {}, tr('Sicherung')), h('p', { class: 'sub', style: { 'margin-bottom': '.75rem' } },
      tr('Die ZIP-Datei enthält alles inklusive Fotos, dazu pro Kategorie eine CSV-Tabelle für Excel. Beim Einlesen wird nur ergänzt, was fehlt. Nichts wird überschrieben.')),
      h('div', { class: 'bar' }, h('a', { class: 'btn', href: 'api/export?lang=' + LANG, download: '' }, icon('download'), tr('Exportieren')), btn(tr('Importieren'), () => file.click(), '', 'upload'), file)),
    h('section', { class: 'panel' }, h('h2', {}, tr('KI')), h('p', { class: 'sub' }, S.ai
      ? tr('Aktiv über «{provider}». Beim Erfassen auf «Mit KI ausfüllen» tippen, mit Foto oder nur mit Namen. Der Assistent beantwortet Fragen zu deinen Sammlungen. Fotos und Einträge gehen dabei an diesen Anbieter. Anweisungen gibst du pro Kategorie unter «Kategorie anpassen».', { provider: S.ai_provider })
      : tr('Nicht eingerichtet. Anbieter und Schlüssel trägst du in Home Assistant auf der Konfigurationsseite des Add-ons ein.'))),
    h('p', { class: 'sub' }, 'Collection Tracker ' + document.body.dataset.version)] };
}

window.addEventListener('hashchange', render);
window.addEventListener('beforeunload', ev => { if (leaveCheck) ev.preventDefault(); });
render();
})();

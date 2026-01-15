async function fetchJSON(url) { const r = await fetch(url); if (!r.ok) throw new Error(await r.text()); return r.json(); }

let CURRENT_EXP = null;
let CURRENT_RUNS = [];
let SELECTED_RUN_IDS = new Set();
let CURRENT_RUN_DETAIL = null;
let ACTIVE_RUN_METRICS = new Set();
let RUNS_SORT = { key: 'started_at', asc: false };
let RUNS_COL_VIS = { run_id: true, started_at: true, tags: true, params: true };
let RUNS_METRIC_VIS = new Set();
let CURRENT_PAGE = 1;
let PAGE_SIZE = 50;
let LAST_PAGE_META = { page: 1, pages: 1, total: 0 };
// Saved views
function viewKey(exp){ return `mlfx:view:${exp}`; }
function saveView(exp){
  const st = {
    tag: document.getElementById('tagFilter')?.value||'',
    metricKey: document.getElementById('metricKey')?.value||'',
    metricOp: document.getElementById('metricOp')?.value||'',
    metricVal: document.getElementById('metricVal')?.value||'',
    runSearch: document.getElementById('runSearch')?.value||'',
    startFrom: document.getElementById('startFrom')?.value||'',
    startTo: document.getElementById('startTo')?.value||'',
    showFavs: getShowFavs(exp),
    showSelected: getShowSelected(exp),
    pageSize: document.getElementById('pageSize')?.value||'50',
  };
  try { localStorage.setItem(viewKey(exp), JSON.stringify(st)); } catch {}
}
function loadView(exp){
  try { return JSON.parse(localStorage.getItem(viewKey(exp))||'{}'); } catch { return {}; }
}

// API token obfuscation (local, reversible; not secure, just obfuscated)
function tokObfKey() { return 'mlfx:apiTokenObf'; }
function tokSaltKey() { return 'mlfx:apiTokenSalt'; }
function _xorObf(s, salt) { const out=[]; for (let i=0;i<s.length;i++) out.push(String.fromCharCode(s.charCodeAt(i)^salt.charCodeAt(i%salt.length))); return btoa(out.join('')); }
function _xorDeobf(b64, salt) { try { const s=atob(b64); const out=[]; for(let i=0;i<s.length;i++) out.push(String.fromCharCode(s.charCodeAt(i)^salt.charCodeAt(i%salt.length))); return out.join(''); } catch { return ''; } }
function _randSalt(n=12){ const c='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'; let s=''; for(let i=0;i<n;i++) s+=c[Math.floor(Math.random()*c.length)]; return s; }
function getApiToken(){ const obf=localStorage.getItem(tokObfKey()); const salt=localStorage.getItem(tokSaltKey()); if (obf && salt) return _xorDeobf(obf, salt); const legacy=localStorage.getItem('mlfx:apiToken'); if (legacy){ setApiToken(legacy); localStorage.removeItem('mlfx:apiToken'); return legacy; } return ''; }
function setApiToken(v){ if(!v){ clearApiToken(); return; } let salt=localStorage.getItem(tokSaltKey()); if(!salt){ salt=_randSalt(); localStorage.setItem(tokSaltKey(), salt); } const obf=_xorObf(v, salt); localStorage.setItem(tokObfKey(), obf); }
function clearApiToken(){ localStorage.removeItem(tokObfKey()); localStorage.removeItem(tokSaltKey()); }

function favKey(exp) { return `mlfx:favs:${exp}`; }
function getFavorites(exp) { try { return new Set(JSON.parse(localStorage.getItem(favKey(exp))||'[]')); } catch { return new Set(); } }
function setFavorites(exp, set) { try { localStorage.setItem(favKey(exp), JSON.stringify(Array.from(set))); } catch {} }
function lastMetricKey(exp) { return `mlfx:lastCompareMetric:${exp}`; }
function getLastCompareMetric(exp) { return localStorage.getItem(lastMetricKey(exp)); }
function setLastCompareMetric(exp, m) { try { localStorage.setItem(lastMetricKey(exp), m||''); } catch {} }
// Persisted selections and toggles
function selKey(exp) { return `mlfx:selected:${exp}`; }
function getSelected(exp) { try { return new Set(JSON.parse(localStorage.getItem(selKey(exp))||'[]')); } catch { return new Set(); } }
function setSelected(exp, set) { try { localStorage.setItem(selKey(exp), JSON.stringify(Array.from(set))); } catch {} }
function showFavsKey(exp) { return `mlfx:showFavs:${exp}`; }
function getShowFavs(exp) { return localStorage.getItem(showFavsKey(exp)) === '1'; }
function setShowFavs(exp, v) { try { localStorage.setItem(showFavsKey(exp), v ? '1' : '0'); } catch {} }
function showSelKey(exp) { return `mlfx:showSelected:${exp}`; }
function getShowSelected(exp) { return localStorage.getItem(showSelKey(exp)) === '1'; }
function setShowSelected(exp, v) { try { localStorage.setItem(showSelKey(exp), v ? '1' : '0'); } catch {} }

async function loadExperiments() {
  const exps = await fetchJSON('/experiments');
  const list = document.getElementById('experiments');
  list.innerHTML = '';
  exps.forEach(name => {
    const li = document.createElement('li');
    const a = document.createElement('a');
    a.textContent = name;
    a.href = '#';
    a.onclick = () => showRuns(name);
    li.appendChild(a);
    list.appendChild(li);
  });
}

async function showRuns(exp) {
  if (!CURRENT_EXP || CURRENT_EXP !== exp) {
    const v = loadView(exp);
    const set = (id, val) => { const el = document.getElementById(id); if (el && val!==undefined) el.value = val; };
    set('tagFilter', v.tag); set('metricKey', v.metricKey); set('metricOp', v.metricOp); set('metricVal', v.metricVal);
    set('runSearch', v.runSearch); set('startFrom', v.startFrom); set('startTo', v.startTo); set('pageSize', v.pageSize);
    setShowFavs(exp, !!v.showFavs); setShowSelected(exp, !!v.showSelected);
  }
  const tag = document.getElementById('tagFilter').value.trim();
  const mk = document.getElementById('metricKey').value.trim();
  const op = document.getElementById('metricOp').value.trim();
  const mv = document.getElementById('metricVal').value.trim();
  const params = new URLSearchParams();
  if (tag) params.set('tag', tag);
  if (mk && mv) { params.set('metric_key', mk); params.set('op', op || 'gte'); params.set('value', mv); }
  const q = params.toString() ? `?${params}` : '';
  // include pagination and server-side filters
  const pageSizeEl = document.getElementById('pageSize');
  if (pageSizeEl) PAGE_SIZE = Math.max(1, parseInt(pageSizeEl.value||'50', 10));
  const search = (document.getElementById('runSearch')?.value || '').trim();
  const fromVal = document.getElementById('startFrom')?.value;
  const toVal = document.getElementById('startTo')?.value;
  const sf = fromVal ? `&start_from=${Date.parse(fromVal)/1000}` : '';
  const st = toVal ? `&start_to=${Date.parse(toVal)/1000}` : '';
  const rs = search ? `&run_id_substr=${encodeURIComponent(search)}` : '';
  const pageQ = `?page=${CURRENT_PAGE}&page_size=${PAGE_SIZE}${rs}${sf}${st}${q ? '&'+q.substring(1): ''}`;
  // tag_eq support
  const tagEqStr = (document.getElementById('tagEq')?.value || '').trim();
  const tagParts = tagEqStr ? tagEqStr.split(',').map(s => s.trim()).filter(Boolean) : [];
  const te = tagParts.map(p => `&tag_eq=${encodeURIComponent(p)}`).join('');
  const pageData = await fetchJSON(`/runs_page/${encodeURIComponent(exp)}${pageQ}${te}`);
  LAST_PAGE_META = { page: pageData.page, pages: pageData.pages, total: pageData.total };
  let runs = pageData.items || [];
  CURRENT_EXP = exp;
  const favs = getFavorites(exp);
  const favOnly = getShowFavs(exp);
  // text search filter
  const qtext = (document.getElementById('runSearch')?.value || '').trim().toLowerCase();
  if (qtext) {
    runs = runs.filter(r => (r.run_id||'').toLowerCase().includes(qtext));
  }
  // time range filter
  const fromVal = document.getElementById('startFrom')?.value;
  const toVal = document.getElementById('startTo')?.value;
  if (fromVal) {
    const fromTs = Date.parse(fromVal) / 1000;
    runs = runs.filter(r => (r.started_at||0) >= fromTs);
  }
  if (toVal) {
    const toTs = Date.parse(toVal) / 1000;
    runs = runs.filter(r => (r.started_at||0) <= toTs);
  }
  let list = favOnly ? runs.filter(r => favs.has(r.run_id)) : runs;
  // restore selected
  const savedSelected = getSelected(exp);
  SELECTED_RUN_IDS = new Set(list.map(r => r.run_id).filter(id => savedSelected.has(id)));
  const selOnly = getShowSelected(exp);
  CURRENT_RUNS = selOnly ? list.filter(r => SELECTED_RUN_IDS.has(r.run_id)) : list;
  const pane = document.getElementById('runs');
  pane.innerHTML = `<h3>Runs for ${exp}</h3>`;
  const ul = document.createElement('ul');
  CURRENT_RUNS.forEach(r => {
    const li = document.createElement('li');
    // favorite toggle
    const star = document.createElement('button');
    star.textContent = favs.has(r.run_id) ? '★' : '☆';
    star.style.marginRight = '6px';
    star.title = 'Toggle favorite';
    star.onclick = () => {
      if (favs.has(r.run_id)) favs.delete(r.run_id); else favs.add(r.run_id);
      star.textContent = favs.has(r.run_id) ? '★' : '☆';
      setFavorites(exp, favs);
      if (getShowFavs(exp)) showRuns(exp);
    };
    li.appendChild(star);
    const cb = document.createElement('input');
    cb.type = 'checkbox';
    cb.checked = SELECTED_RUN_IDS.has(r.run_id);
    cb.onchange = () => { if (cb.checked) SELECTED_RUN_IDS.add(r.run_id); else SELECTED_RUN_IDS.delete(r.run_id); setSelected(exp, SELECTED_RUN_IDS); updateSelectedCount(); renderComparisonChart(); };
    li.appendChild(cb);
    const a = document.createElement('a');
    a.textContent = `${r.run_id} (metrics: ${Object.keys(r.metrics||{}).length})`;
    a.href = '#';
    a.onclick = () => showRunDetail(exp, r.run_id);
    li.appendChild(a);
    ul.appendChild(li);
  });
  pane.appendChild(ul);
  updateSelectedCount();
  // favorites-only toggle
  const favToggle = document.getElementById('showFavOnly');
  if (favToggle) {
    favToggle.checked = favOnly;
    favToggle.onchange = () => { setShowFavs(exp, favToggle.checked); showRuns(exp); };
  }
  // selected-only toggle
  const selToggle = document.getElementById('showSelectedOnly');
  if (selToggle) {
    selToggle.checked = selOnly;
    selToggle.onchange = () => { setShowSelected(exp, selToggle.checked); showRuns(exp); };
  }

  // Populate compare metric select with union of metric keys and metric_history keys
  const keys = new Set();
  CURRENT_RUNS.forEach(r => {
    if (r.metrics) Object.keys(r.metrics).forEach(k => keys.add(k));
    if (r.metric_history) Object.keys(r.metric_history).forEach(k => keys.add(k));
  });
  const sel = document.getElementById('compareMetric');
  if (sel) {
    sel.innerHTML = '';
    Array.from(keys).sort().forEach(k => {
      const opt = document.createElement('option');
      opt.value = k; opt.textContent = k; sel.appendChild(opt);
    });
    const last = getLastCompareMetric(exp);
    if (last && Array.from(keys).includes(last)) sel.value = last;
    sel.onchange = () => { setLastCompareMetric(exp, sel.value); renderComparisonChart(); };
  }
  renderComparisonChart();
  // Save the current view state and render table
  saveView(exp);
  // Render tag chips
  const chips = document.getElementById('tagChips');
  if (chips) {
    chips.innerHTML = '';
    (tagParts||[]).forEach(part => {
      const b = document.createElement('button');
      b.textContent = part + ' ×';
      b.style.marginLeft = '4px';
      b.onclick = () => {
        const cur = (document.getElementById('tagEq')?.value||'').split(',').map(s=>s.trim()).filter(Boolean).filter(x => x !== part);
        document.getElementById('tagEq').value = cur.join(',');
        showRuns(exp);
      };
      chips.appendChild(b);
    });
  }
  renderRunsTable();
  // Update pagination controls and handlers using CURRENT_EXP scope
  const prev = document.getElementById('prevPageBtn');
  const next = document.getElementById('nextPageBtn');
  const info = document.getElementById('pageInfo');
  if (info) info.textContent = `Page ${LAST_PAGE_META.page} / ${LAST_PAGE_META.pages} (total ${LAST_PAGE_META.total})`;
  if (prev) prev.onclick = () => { if (CURRENT_PAGE>1) { CURRENT_PAGE--; showRuns(CURRENT_EXP); } };
  if (next) next.onclick = () => { if (CURRENT_PAGE < LAST_PAGE_META.pages) { CURRENT_PAGE++; showRuns(CURRENT_EXP); } };
  const pageSizeEl2 = document.getElementById('pageSize');
  if (pageSizeEl2) pageSizeEl2.onchange = () => { CURRENT_PAGE = 1; PAGE_SIZE = Math.max(1, parseInt(pageSizeEl2.value||'50', 10)); showRuns(CURRENT_EXP); };
}

async function showRunDetail(exp, run_id) {
  const r = await fetchJSON(`/run/${encodeURIComponent(exp)}/${encodeURIComponent(run_id)}`);
  const pane = document.getElementById('runDetail');
  pane.innerHTML = `<h3>Run ${r.run_id}</h3>` +
    `<pre>${JSON.stringify(r, null, 2)}</pre>`;
  CURRENT_RUN_DETAIL = r;
  buildRunMetricTabs(r);
  renderRunChart(r);
}

async function runPipelineOnce() {
  const name = document.getElementById('pipeName').value.trim();
  const exp = document.getElementById('pipeExp').value.trim() || 'default';
  if (!name) return alert('Provide pipeline name');
  const headers = {};
  const tokv = getApiToken(); if (tokv) headers['Authorization'] = `Bearer ${tokv}`;
  const r = await fetch(`/api/run?name=${encodeURIComponent(name)}&experiment=${encodeURIComponent(exp)}`, { method: 'POST', headers });
  if (!r.ok) return alert('Failed to run');
  alert('Triggered run');
}

async function createSchedule() {
  const name = document.getElementById('schedName').value.trim();
  const exp = document.getElementById('schedExp').value.trim() || 'default';
  const interval = parseFloat(document.getElementById('schedInterval').value || '60');
  const url = `/api/schedules?name=${encodeURIComponent(name)}&experiment=${encodeURIComponent(exp)}&interval_sec=${interval}`;
  const headers = {};
  const tokv = getApiToken(); if (tokv) headers['Authorization'] = `Bearer ${tokv}`;
  const r = await fetch(url, { method: 'POST', headers });
  if (!r.ok) return alert('Failed to create schedule');
  alert('Schedule created');
  loadSchedules();
}

async function loadSchedules() {
  const items = await fetchJSON('/api/schedules');
  const list = document.getElementById('schedules');
  list.innerHTML = '';
  items.forEach(s => {
    const li = document.createElement('li');
    const a = document.createElement('button');
    a.textContent = `Delete ${s.id}`;
    a.onclick = async () => { const headers = {}; const tokv = getApiToken(); if (tokv) headers['Authorization'] = `Bearer ${tokv}`; await fetch(`/api/schedules/${s.id}`, { method: 'DELETE', headers }); loadSchedules(); };
    li.textContent = `${s.name} / ${s.experiment} every ${s.interval_sec}s `;
    li.appendChild(a);
    list.appendChild(li);
  });
}

window.addEventListener('load', () => { loadExperiments(); loadSchedules(); const t=document.getElementById('apiToken'); if (t) t.value=getApiToken(); refreshPresetSelect(); });
// Reset filters, selections, toggles
document.addEventListener('DOMContentLoaded', () => {
  const btn = document.getElementById('resetFiltersBtn');
  if (btn) {
    btn.onclick = () => {
      if (!CURRENT_EXP) { document.getElementById('tagFilter').value=''; document.getElementById('metricKey').value=''; document.getElementById('metricVal').value=''; return; }
      try {
        document.getElementById('tagFilter').value='';
        document.getElementById('metricKey').value='';
        document.getElementById('metricVal').value='';
        const rs = document.getElementById('runSearch'); if (rs) rs.value='';
        const sf = document.getElementById('startFrom'); if (sf) sf.value='';
        const st = document.getElementById('startTo'); if (st) st.value='';
        setShowFavs(CURRENT_EXP, false);
        setShowSelected(CURRENT_EXP, false);
        setSelected(CURRENT_EXP, new Set());
        setLastCompareMetric(CURRENT_EXP, '');
      } catch {}
      showRuns(CURRENT_EXP);
    };
  }
  const exportRunsBtn = document.getElementById('exportRunsCsvBtn');
  if (exportRunsBtn) exportRunsBtn.onclick = exportVisibleRunsCSV;
  const dlSelBtn = document.getElementById('downloadSelectedJsonBtn');
  if (dlSelBtn) dlSelBtn.onclick = downloadSelectedRunsJSON;
  const bind = (id) => { const el = document.getElementById(id); if (el) el.oninput = () => { if (CURRENT_EXP) showRuns(CURRENT_EXP); }; };
  bind('runSearch'); bind('startFrom'); bind('startTo'); bind('tagEq');
  const exportServerCsvBtn = document.getElementById('exportServerCsvBtn');
  if (exportServerCsvBtn) exportServerCsvBtn.onclick = exportServerCSV;
  // Quick add tag chips
  document.querySelectorAll('.chipBtn').forEach(btn => {
    btn.addEventListener('click', () => {
      const chip = btn.getAttribute('data-chip');
      const el = document.getElementById('tagEq');
      if (!chip || !el) return;
      const cur = el.value ? el.value.split(',').map(s=>s.trim()).filter(Boolean) : [];
      if (!cur.includes(chip)) cur.push(chip);
      el.value = cur.join(',');
      if (CURRENT_EXP) showRuns(CURRENT_EXP);
    });
  });
  // API token input binding
  const tok = document.getElementById('apiToken');
  if (tok) { tok.value = getApiToken(); tok.onchange = () => setApiToken(tok.value.trim()); }
  const clearBtn = document.getElementById('clearTokenBtn');
  if (clearBtn) { clearBtn.onclick = () => { clearApiToken(); const t=document.getElementById('apiToken'); if (t) t.value=''; }; }
  // Presets buttons
  const savePresetBtn = document.getElementById('savePresetBtn');
  const applyPresetBtn = document.getElementById('applyPresetBtn');
  const deletePresetBtn = document.getElementById('deletePresetBtn');
  if (savePresetBtn) savePresetBtn.onclick = saveCurrentPreset;
  if (applyPresetBtn) applyPresetBtn.onclick = applySelectedPreset;
  if (deletePresetBtn) deletePresetBtn.onclick = deleteSelectedPreset;
});

function renderRunChart(run) {
  const canvas = document.getElementById('runChart');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const seriesMap = run.metric_history || {};
  let keys = Object.keys(seriesMap);
  // apply active filter if any
  if (ACTIVE_RUN_METRICS && ACTIVE_RUN_METRICS.size > 0) {
    keys = keys.filter(k => ACTIVE_RUN_METRICS.has(k));
  }
  if (!keys.length) return;
  const palette = ['#4a90e2', '#50e3c2', '#f5a623', '#bd10e0', '#7ed321', '#d0021b'];
  let maxVal = 0;
  keys.forEach(k => { (seriesMap[k]||[]).forEach(p => { maxVal = Math.max(maxVal, Number(p.value)||0); }); });
  const margin = {left: 40, right: 10, top: 10, bottom: 20};
  const width = canvas.width - margin.left - margin.right;
  const height = canvas.height - margin.top - margin.bottom;
  // Axes
  ctx.strokeStyle = '#999';
  ctx.beginPath(); ctx.moveTo(margin.left, margin.top); ctx.lineTo(margin.left, margin.top+height); ctx.lineTo(margin.left+width, margin.top+height); ctx.stroke();
  // Axis labels
  ctx.fillStyle = '#333';
  ctx.fillText('value', 4, margin.top + 10);
  ctx.fillText('index', margin.left + width - 30, margin.top + height + 15);
  const ptsForTooltip = [];
  const legend = document.getElementById('runLegend'); if (legend) legend.innerHTML = '';
  keys.forEach((k, idx) => {
    const color = palette[idx % palette.length];
    const pts = seriesMap[k] || [];
    if (!pts.length) return;
    // Smoothing toggle
    const smooth = document.getElementById('smoothMetrics')?.checked;
    const series = smooth ? smoothSeries(pts) : pts;
    ctx.strokeStyle = color; ctx.beginPath();
    series.forEach((p, i) => {
      const x = margin.left + (i/(Math.max(pts.length-1,1))) * width;
      const v = Number(p.value)||0;
      const y = margin.top + height - (maxVal>0 ? (v/maxVal)*height : 0);
      if (i===0) ctx.moveTo(x,y); else ctx.lineTo(x,y);
      ptsForTooltip.push({x, y, label: `${k} [${p.step||i}]`, value: v, color});
    });
    ctx.stroke();
    if (legend) {
      const item = document.createElement('span');
      item.innerHTML = `<span style="display:inline-block;width:12px;height:12px;background:${color};margin-right:6px;"></span>${k}`;
      item.style.marginRight = '12px';
      legend.appendChild(item);
    }
  });
  // Tooltip
  const tooltip = document.getElementById('tooltip');
  canvas.onmousemove = (e) => {
    if (!ptsForTooltip.length) return;
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    let best = null, bestd = 10;
    ptsForTooltip.forEach(pt => { const d = Math.hypot(pt.x-mx, pt.y-my); if (d<bestd){best=pt; bestd=d;} });
    if (best) {
      ctx.beginPath(); ctx.arc(best.x, best.y, 3, 0, Math.PI*2); ctx.fillStyle = best.color; ctx.fill();
      if (tooltip) { tooltip.style.display='block'; tooltip.textContent = `${best.label}: ${best.value}`; tooltip.style.left = (rect.left + best.x + 10) + 'px'; tooltip.style.top = (rect.top + best.y + 10) + 'px'; }
    } else { if (tooltip) tooltip.style.display='none'; }
  };
}

function smoothSeries(pts){
  const w = 3; const out = [];
  for (let i=0;i<pts.length;i++){
    let s=0, c=0; for(let j=Math.max(0,i-w+1); j<=i; j++){ s+=Number(pts[j].value)||0; c++; }
    out.push({ ...pts[i], value: s/Math.max(1,c) });
  }
  return out;
}

function renderComparisonChart() {
  const canvas = document.getElementById('runCompareChart');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  if (!CURRENT_RUNS.length) return;
  const selMetricEl = document.getElementById('compareMetric');
  if (!selMetricEl || !selMetricEl.value) return;
  const metric = selMetricEl.value;
  const selected = CURRENT_RUNS.filter(r => SELECTED_RUN_IDS.has(r.run_id));
  const values = selected.map(r => {
    let v = r.metrics && r.metrics[metric];
    if (r.metric_history && r.metric_history[metric] && r.metric_history[metric].length) {
      const arr = r.metric_history[metric];
      v = arr[arr.length-1].value;
    }
    return Number(v)||0;
  });
  const labels = selected.map(r => r.run_id.slice(-6));
  const maxVal = Math.max(1, ...values);
  const margin = {left: 30, right: 10, top: 10, bottom: 40};
  const width = canvas.width - margin.left - margin.right;
  const height = canvas.height - margin.top - margin.bottom;
  const barWidth = Math.max(20, (width / Math.max(values.length,1)) * 0.6);
  const palette = ['#4a90e2', '#50e3c2', '#f5a623', '#bd10e0', '#7ed321', '#d0021b'];
  // Y gridlines and labels
  const yTicks = 4;
  ctx.strokeStyle = '#eee'; ctx.fillStyle = '#666';
  for (let i=1;i<=yTicks;i++) {
    const y = margin.top + (i/yTicks) * height;
    ctx.beginPath(); ctx.moveTo(margin.left, y); ctx.lineTo(margin.left+width, y); ctx.stroke();
    const val = (1 - i/yTicks) * (maxVal);
    ctx.fillText(formatTick(val), 2, y-2);
  }
  const barRects = [];
  selected.forEach((r, i) => {
    const v = values[i];
    const h = (v/maxVal)*height;
    const x = margin.left + i * (width/Math.max(values.length,1));
    const y = margin.top + (height - h);
    ctx.fillStyle = palette[i % palette.length];
    ctx.fillRect(x, y, barWidth, h);
    ctx.fillStyle = '#333';
    ctx.save();
    ctx.translate(x, margin.top + height + 5);
    ctx.rotate(-Math.PI/6);
    ctx.fillText(labels[i], 0, 0);
    ctx.restore();
    ctx.fillText(String(v.toFixed ? v.toFixed(3) : v), x, y-3);
    barRects.push({x, y, w: barWidth, h, label: r.run_id, value: v});
  });
  // Axis labels
  ctx.fillStyle = '#333';
  ctx.fillText('value', 4, 12);
  ctx.fillText('runs', margin.left + width - 25, margin.top + height + 15);
  const legend = document.getElementById('compareLegend');
  if (legend) {
    legend.innerHTML = '';
    selected.forEach((r, i) => {
      const item = document.createElement('span');
      const color = ['#4a90e2', '#50e3c2', '#f5a623', '#bd10e0', '#7ed321', '#d0021b'][i%6];
      item.innerHTML = `<span style="display:inline-block;width:12px;height:12px;background:${color};margin-right:6px;"></span>${r.run_id}`;
      item.style.marginRight = '12px';
      legend.appendChild(item);
    });
  }
  // Tooltip for bars
  const tooltip = document.getElementById('tooltip');
  canvas.onmousemove = (e) => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    const hit = barRects.find(b => mx>=b.x && mx<=b.x+b.w && my>=b.y && my<=b.y+b.h);
    if (hit) {
      if (tooltip) { tooltip.style.display='block'; tooltip.textContent = `${hit.label}: ${hit.value}`; tooltip.style.left = (rect.left + mx + 10) + 'px'; tooltip.style.top = (rect.top + my + 10) + 'px'; }
    } else { if (tooltip) tooltip.style.display='none'; }
  };
}

function updateSelectedCount() {
  const el = document.getElementById('selectedCount');
  if (el) el.textContent = String(SELECTED_RUN_IDS.size);
}

function buildRunMetricTabs(run) {
  const tabs = document.getElementById('runMetricTabs');
  if (!tabs) return;
  tabs.innerHTML = '';
  // restore active metrics if saved
  const restored = getActiveMetrics(CURRENT_EXP, run.run_id);
  ACTIVE_RUN_METRICS = new Set(restored);
  const keys = Object.keys(run.metric_history || {});
  if (!keys.length) return;
  const toolbar = document.createElement('div');
  const btnAll = document.createElement('button'); btnAll.textContent = 'All'; btnAll.onclick = () => { ACTIVE_RUN_METRICS = new Set(keys); setActiveMetrics(CURRENT_EXP, run.run_id, ACTIVE_RUN_METRICS); renderRunChart(run); markActiveTabs(); };
  const btnNone = document.createElement('button'); btnNone.textContent = 'None'; btnNone.onclick = () => { ACTIVE_RUN_METRICS.clear(); setActiveMetrics(CURRENT_EXP, run.run_id, ACTIVE_RUN_METRICS); renderRunChart(run); markActiveTabs(); };
  toolbar.appendChild(btnAll); toolbar.appendChild(btnNone);
  tabs.appendChild(toolbar);
  const list = document.createElement('div');
  list.style.marginTop = '6px';
  keys.forEach(k => {
    const b = document.createElement('button');
    b.textContent = k; b.dataset.metric = k;
    b.onclick = () => { if (ACTIVE_RUN_METRICS.has(k)) ACTIVE_RUN_METRICS.delete(k); else ACTIVE_RUN_METRICS.add(k); setActiveMetrics(CURRENT_EXP, run.run_id, ACTIVE_RUN_METRICS); renderRunChart(run); markActiveTabs(); };
    list.appendChild(b);
  });
  tabs.appendChild(list);
  function markActiveTabs() {
    Array.from(list.querySelectorAll('button')).forEach(b => {
      const k = b.dataset.metric; if (!k) return;
      if (ACTIVE_RUN_METRICS.size === 0 || ACTIVE_RUN_METRICS.has(k)) { b.style.background = '#e6f2ff'; }
      else { b.style.background = 'transparent'; }
    });
  }
  markActiveTabs();
}

function formatTick(v) {
  const av = Math.abs(v);
  if ((av > 0 && av < 1e-3) || av >= 1e4) {
    return v.toExponential(2);
  }
  const d = av < 1 ? 4 : 2;
  return v.toFixed(d);
}

function renderRunsTable() {
  const tbl = document.getElementById('runsTable');
  if (!tbl) return;
  const runs = CURRENT_RUNS || [];
  // Build metric columns union
  const metricKeys = new Set();
  runs.forEach(r => {
    if (r.metrics) Object.keys(r.metrics).forEach(k => metricKeys.add(k));
    if (r.metric_history) Object.keys(r.metric_history).forEach(k => metricKeys.add(k));
  });
  const mcols = Array.from(metricKeys).sort();
  if (RUNS_METRIC_VIS.size === 0) RUNS_METRIC_VIS = new Set(mcols);
  // Column toggles UI
  const colsDiv = document.getElementById('runsCols');
  if (colsDiv) {
    let html = '';
    const mk = (id, label, checked) => `<label style="margin-right:8px;"><input type="checkbox" data-col="${id}" ${checked?'checked':''}/> ${label}</label>`;
    html += mk('run_id','run_id', RUNS_COL_VIS.run_id) + mk('started_at','started_at', RUNS_COL_VIS.started_at) + mk('tags','tags', RUNS_COL_VIS.tags) + mk('params','params', RUNS_COL_VIS.params);
    html += '<div style="margin-top:4px;">Metrics: ' + mcols.map(k => `<label style="margin-right:6px;"><input type="checkbox" data-metric="${k}" ${RUNS_METRIC_VIS.has(k)?'checked':''}/> ${k}</label>`).join(' ') + '</div>';
    colsDiv.innerHTML = html;
    colsDiv.querySelectorAll('input[data-col]').forEach(el => {
      el.onchange = () => { const key = el.getAttribute('data-col'); RUNS_COL_VIS[key] = el.checked; renderRunsTable(); };
    });
    colsDiv.querySelectorAll('input[data-metric]').forEach(el => {
      el.onchange = () => { const key = el.getAttribute('data-metric'); if (el.checked) RUNS_METRIC_VIS.add(key); else RUNS_METRIC_VIS.delete(key); renderRunsTable(); };
    });
  }
  // Sort runs
  const sorted = runs.slice().sort((a, b) => {
    const k = RUNS_SORT.key;
    let va, vb;
    if (k === 'started_at') { va = a.started_at||0; vb = b.started_at||0; }
    else if (k.startsWith('metric:')) {
      const mk = k.slice(7);
      const la = (a.metric_history && a.metric_history[mk] && a.metric_history[mk].length) ? a.metric_history[mk].slice(-1)[0].value : (a.metrics ? a.metrics[mk] : undefined);
      const lb = (b.metric_history && b.metric_history[mk] && b.metric_history[mk].length) ? b.metric_history[mk].slice(-1)[0].value : (b.metrics ? b.metrics[mk] : undefined);
      va = Number(la)||0; vb = Number(lb)||0;
    } else if (k === 'run_id') { va = a.run_id; vb = b.run_id; }
    else { va = 0; vb = 0; }
    if (va < vb) return RUNS_SORT.asc ? -1 : 1;
    if (va > vb) return RUNS_SORT.asc ? 1 : -1;
    return 0;
  });
  // Header
  const th = (name, key) => `<th data-key="${key}" style="cursor:pointer;">${name}${RUNS_SORT.key===key?(RUNS_SORT.asc?' ▲':' ▼'):''}</th>`;
  let html = '<thead><tr>';
  if (RUNS_COL_VIS.run_id) html += th('run_id', 'run_id');
  if (RUNS_COL_VIS.started_at) html += th('started_at', 'started_at');
  mcols.forEach(k => { if (RUNS_METRIC_VIS.has(k)) html += th(k, 'metric:'+k); });
  if (RUNS_COL_VIS.tags) html += '<th>tags</th>';
  if (RUNS_COL_VIS.params) html += '<th>params</th>';
  html += '</tr></thead><tbody>';
  // Rows
  sorted.forEach(r => {
    const dt = r.started_at ? new Date(r.started_at*1000) : null;
    const started = dt ? dt.toLocaleString() : '';
    html += '<tr>';
    if (RUNS_COL_VIS.run_id) html += `<td>${r.run_id}</td>`;
    if (RUNS_COL_VIS.started_at) html += `<td>${started}</td>`;
    mcols.forEach(k => {
      if (!RUNS_METRIC_VIS.has(k)) return;
      let v = r.metrics && r.metrics[k];
      if (r.metric_history && r.metric_history[k] && r.metric_history[k].length) v = r.metric_history[k].slice(-1)[0].value;
      html += `<td>${v!==undefined?formatTick(Number(v)||0):''}</td>`;
    });
    const tags = r.tags ? JSON.stringify(r.tags) : '';
    const params = r.params ? JSON.stringify(r.params) : '';
    if (RUNS_COL_VIS.tags) html += `<td>${tags}</td>`;
    if (RUNS_COL_VIS.params) html += `<td>${params}</td>`;
    html += '</tr>';
  });
  html += '</tbody>';
  tbl.innerHTML = html;
  // Sorting handlers
  tbl.querySelectorAll('th[data-key]').forEach(thEl => {
    thEl.onclick = () => {
      const key = thEl.getAttribute('data-key');
      if (RUNS_SORT.key === key) RUNS_SORT.asc = !RUNS_SORT.asc; else { RUNS_SORT.key = key; RUNS_SORT.asc = key==='run_id' ? true : false; }
      renderRunsTable();
    };
  });
}

function exportVisibleRunsCSV() {
  const runs = CURRENT_RUNS || [];
  if (!runs.length) return;
  const metricKeys = new Set();
  runs.forEach(r => {
    if (r.metrics) Object.keys(r.metrics).forEach(k => metricKeys.add(k));
    if (r.metric_history) Object.keys(r.metric_history).forEach(k => metricKeys.add(k));
  });
  const mcols = Array.from(metricKeys).sort();
  const header = ['run_id','started_at', ...mcols, 'tags','params'];
  const rows = [header];
  runs.forEach(r => {
    const dt = r.started_at ? new Date(r.started_at*1000).toISOString() : '';
    const row = [r.run_id, dt];
    mcols.forEach(k => {
      let v = r.metrics && r.metrics[k];
      if (r.metric_history && r.metric_history[k] && r.metric_history[k].length) v = r.metric_history[k].slice(-1)[0].value;
      row.push(String(v!==undefined? (Number(v)||0) : ''));
    });
    row.push(JSON.stringify(r.tags||{}));
    row.push(JSON.stringify(r.params||{}));
    rows.push(row);
  });
  const csv = rows.map(r => r.map(x => /[,"]/.test(x) ? '"'+String(x).replace(/"/g,'""')+'"' : x).join(',')).join('\n');
  const blob = new Blob([csv], { type: 'text/csv' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `runs_${CURRENT_EXP}.csv`; a.click(); URL.revokeObjectURL(a.href);
}

async function downloadSelectedRunsJSON() {
  const selected = (CURRENT_RUNS||[]).filter(r => SELECTED_RUN_IDS.has(r.run_id));
  if (!selected.length) return;
  const runs = [];
  for (const r of selected) {
    try {
      const data = await fetchJSON(`/run/${encodeURIComponent(CURRENT_EXP)}/${encodeURIComponent(r.run_id)}`);
      runs.push(data);
    } catch (e) {}
  }
  const blob = new Blob([JSON.stringify({ experiment: CURRENT_EXP, runs }, null, 2)], { type: 'application/json' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `runs_${CURRENT_EXP}_selected.json`; a.click(); URL.revokeObjectURL(a.href);
}

function exportServerCSV() {
  if (!CURRENT_EXP) return;
  // Reconstruct filters similar to showRuns
  const params = new URLSearchParams();
  const search = (document.getElementById('runSearch')?.value || '').trim();
  if (search) params.set('run_id_substr', search);
  const fromVal = document.getElementById('startFrom')?.value;
  const toVal = document.getElementById('startTo')?.value;
  if (fromVal) params.set('start_from', String(Date.parse(fromVal)/1000));
  if (toVal) params.set('start_to', String(Date.parse(toVal)/1000));
  const tagEqStr = (document.getElementById('tagEq')?.value || '').trim();
  if (tagEqStr) {
    tagEqStr.split(',').map(s => s.trim()).filter(Boolean).forEach(p => params.append('tag_eq', p));
  }
  const tagKey = (document.getElementById('tagFilter')?.value || '').trim();
  if (tagKey) params.set('tag', tagKey);
  const mk = (document.getElementById('metricKey')?.value || '').trim();
  const op = (document.getElementById('metricOp')?.value || '').trim();
  const mv = (document.getElementById('metricVal')?.value || '').trim();
  if (mk && mv) { params.set('metric_key', mk); params.set('op', op||'gte'); params.set('value', mv); }
  const url = `/export/csv/${encodeURIComponent(CURRENT_EXP)}${params.toString() ? ('?'+params.toString()) : ''}`;
  const a = document.createElement('a'); a.href = url; a.download = `runs_${CURRENT_EXP}_server.csv`; a.click();
}

function exportComparisonJSON() {
  if (!CURRENT_RUNS.length) return;
  const metric = (document.getElementById('compareMetric')||{}).value;
  const selected = CURRENT_RUNS.filter(r => SELECTED_RUN_IDS.has(r.run_id));
  const data = selected.map(r => {
    let v = r.metrics && r.metrics[metric];
    if (r.metric_history && r.metric_history[metric] && r.metric_history[metric].length) v = r.metric_history[metric].slice(-1)[0].value;
    return { run_id: r.run_id, metric, value: Number(v)||0 };
  });
  const blob = new Blob([JSON.stringify({ experiment: CURRENT_EXP, metric, runs: data }, null, 2)], { type: 'application/json' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `comparison_${CURRENT_EXP}_${metric}.json`; a.click(); URL.revokeObjectURL(a.href);
}

function exportComparisonCSV() {
  if (!CURRENT_RUNS.length) return;
  const metric = (document.getElementById('compareMetric')||{}).value;
  const selected = CURRENT_RUNS.filter(r => SELECTED_RUN_IDS.has(r.run_id));
  const rows = [['run_id','metric','value']].concat(selected.map(r => {
    let v = r.metrics && r.metrics[metric];
    if (r.metric_history && r.metric_history[metric] && r.metric_history[metric].length) v = r.metric_history[metric].slice(-1)[0].value;
    return [r.run_id, metric, String(Number(v)||0)];
  }));
  const csv = rows.map(r => r.map(x => /[,"]/.test(x) ? '"'+String(x).replace(/"/g,'""')+'"' : x).join(',')).join('\n');
  const blob = new Blob([csv], { type: 'text/csv' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `comparison_${CURRENT_EXP}_${metric}.csv`; a.click(); URL.revokeObjectURL(a.href);
}
// pagination controls are updated inside showRuns()

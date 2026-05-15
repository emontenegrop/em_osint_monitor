'use strict';

// ===== Source config (icon + color per type) =====
const SOURCE_CONFIG = {
  web:        { color: '#00d4ff', bgColor: 'rgba(0,212,255,0.1)' },
  sanctions:  { color: '#ff5252', bgColor: 'rgba(255,82,82,0.1)' },
  contracts:  { color: '#00e676', bgColor: 'rgba(0,230,118,0.1)' },
  news:       { color: '#ff9800', bgColor: 'rgba(255,152,0,0.1)' },
  whois:      { color: '#b388ff', bgColor: 'rgba(179,136,255,0.1)' },
  corporate:  { color: '#1de9b6', bgColor: 'rgba(29,233,182,0.1)' },
  judicial:   { color: '#ffd740', bgColor: 'rgba(255,215,64,0.1)' },
};

const SOURCES_LIST = [
  { id: 'web',       name: 'DuckDuckGo + Dorks (.gob.ec)', icon: '🌐' },
  { id: 'web',       name: 'Bing Search (Ecuador)',          icon: '🔎' },
  { id: 'news',      name: 'DuckDuckGo News',               icon: '📰' },
  { id: 'news',      name: 'GDELT News Database',           icon: '🗞️' },
  { id: 'news',      name: 'Medios Ecuador (RSS)',           icon: '📡' },
  { id: 'sanctions', name: 'OpenSanctions',                 icon: '🚫' },
  { id: 'contracts', name: 'OCDS — Contratación Abierta',  icon: '🏛️' },
  { id: 'contracts', name: 'SERCOP (Ecuador)',              icon: '📋' },
  { id: 'corporate', name: 'Supercias (Ecuador)',           icon: '🏢' },
  { id: 'whois',     name: 'WHOIS',                         icon: '🌐' },
];

let currentResults = null;
let activeFilter = 'all';

// ===== Parse comma-separated terms =====
function parseTerms(query) {
  return query.split(',').map(t => t.trim()).filter(Boolean);
}

// ===== Live tags preview =====
function updateTermTags() {
  const query = document.getElementById('queryInput').value;
  const terms = parseTerms(query);
  const container = document.getElementById('termTags');
  if (terms.length < 2) {
    container.innerHTML = '';
    return;
  }
  container.innerHTML = terms.map((t, i) => `
    <span class="term-tag ${i === 0 ? 'term-tag-primary' : ''}" title="${i === 0 ? 'Término principal' : 'Término secundario'}">
      ${i === 0 ? '<i class="bi bi-star-fill me-1" style="font-size:.6rem"></i>' : ''}${escHtml(t)}
    </span>
  `).join('');
}

// ===== Enter key on input =====
document.addEventListener('DOMContentLoaded', () => {
  const input = document.getElementById('queryInput');
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') startSearch();
  });
  input.addEventListener('input', updateTermTags);
});

// ===== Main search function =====
async function startSearch() {
  const query = document.getElementById('queryInput').value.trim();
  const category = document.querySelector('input[name="category"]:checked')?.value || 'general';
  const maxResults = parseInt(document.getElementById('maxResults').value, 10);

  if (!query) {
    document.getElementById('queryInput').focus();
    return;
  }

  showLoading();

  try {
    const response = await fetch(`${BACKEND_URL}/api/search`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, category, max_results: maxResults }),
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || `HTTP ${response.status}`);
    }

    currentResults = await response.json();
    activeFilter = 'all';
    renderResults(currentResults);
  } catch (err) {
    hideLoading();
    showError(err.message);
  }
}

// ===== Render all results =====
function renderResults(data) {
  hideLoading();
  document.getElementById('resultsSection').style.display = 'block';

  renderSummary(data);
  renderDorks(data.dorks_used);
  renderSourceTabs(data);
  renderResultsGrid(data);

  document.getElementById('resultsSection').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ===== Summary bar =====
function renderSummary(data) {
  const okSources = data.sources_status.filter(s => s.status === 'ok' && s.results_count > 0).length;
  const duration = (data.search_duration_ms / 1000).toFixed(2);
  const ts = new Date(data.timestamp + 'Z').toLocaleTimeString('es-CO');
  const terms = parseTerms(data.query);

  const termsHtml = terms.length > 1
    ? terms.map((t, i) => `<span class="term-tag ${i === 0 ? 'term-tag-primary' : ''}">${escHtml(t)}</span>`).join('')
    : `<span style="color:var(--cyan);font-weight:700">"${escHtml(data.query)}"</span>`;

  document.getElementById('resultsSummary').innerHTML = `
    <div class="summary-stat">
      <div>
        <div class="num">${data.total_results}</div>
        <div class="lbl">resultados<br>totales</div>
      </div>
    </div>
    <div class="summary-stat">
      <div>
        <div class="num">${okSources}</div>
        <div class="lbl">fuentes con<br>resultados</div>
      </div>
    </div>
    <div class="summary-stat">
      <div>
        <div class="num">${duration}s</div>
        <div class="lbl">tiempo de<br>búsqueda</div>
      </div>
    </div>
    <div class="summary-stat" style="flex:1;min-width:200px">
      <div style="width:100%">
        <div style="font-size:.72rem;color:var(--text-muted);margin-bottom:.3rem">${categoryLabel(data.category)} · ${ts}</div>
        <div class="d-flex gap-1 flex-wrap align-items-center">${termsHtml}</div>
      </div>
    </div>
    <div>
      ${renderSourceStatusPills(data.sources_status)}
    </div>
  `;
}

function renderSourceStatusPills(statuses) {
  return statuses.map(s => {
    let icon, color;
    if (s.status === 'rate_limited') { icon = '⚠️'; color = 'rgba(255,152,0,0.15)'; }
    else if (s.status === 'error')   { icon = '❌'; color = 'rgba(255,82,82,0.1)'; }
    else if (s.results_count > 0)   { icon = '✅'; color = ''; }
    else                             { icon = '⬜'; color = ''; }
    const tooltip = s.error_message ? s.error_message : '';
    return `<span class="dork-badge" title="${escHtml(tooltip)}" style="margin:.15rem;${color ? 'background:'+color : ''}">
      ${icon} ${escHtml(s.source)} (${s.results_count})
    </span>`;
  }).join('');
}

// ===== Dorks =====
function renderDorks(dorks) {
  if (!dorks || !dorks.length) {
    document.getElementById('dorksSection').style.display = 'none';
    return;
  }
  document.getElementById('dorksSection').style.display = 'block';
  document.getElementById('dorksList').innerHTML = dorks
    .map(d => `<span class="dork-badge"><i class="bi bi-code-slash me-1"></i>${escHtml(d)}</span>`)
    .join('');
}

// ===== Source filter tabs =====
function renderSourceTabs(data) {
  const tabs = [{ id: 'all', label: 'Todos', icon: '⊕', count: data.total_results }];

  // Add a tab per source type that has results
  const typeGroups = {};
  for (const [src, results] of Object.entries(data.results_by_source)) {
    if (!results.length) continue;
    const type = results[0]?.source_type || 'web';
    if (!typeGroups[type]) typeGroups[type] = { count: 0, icon: results[0]?.source_icon || '🔍' };
    typeGroups[type].count += results.length;
  }

  for (const [type, info] of Object.entries(typeGroups)) {
    const cfg = SOURCES_LIST.find(s => s.id === type);
    tabs.push({ id: type, label: cfg?.name || type, icon: info.icon, count: info.count });
  }

  document.getElementById('sourceTabs').innerHTML = tabs.map(t => `
    <button
      class="source-tab-btn ${t.id === activeFilter ? 'active' : ''}"
      onclick="filterByType('${t.id}')"
    >
      ${t.icon} ${escHtml(t.label)}
      <span class="count">${t.count}</span>
    </button>
  `).join('');
}

function filterByType(type) {
  activeFilter = type;
  if (!currentResults) return;
  renderSourceTabs(currentResults);
  renderResultsGrid(currentResults);
}

// ===== Results grid =====
function renderResultsGrid(data) {
  const grid = document.getElementById('resultsGrid');

  // Group results by source
  const blocks = [];
  for (const [sourceName, results] of Object.entries(data.results_by_source)) {
    if (!results.length) continue;
    const type = results[0]?.source_type || 'web';
    if (activeFilter !== 'all' && type !== activeFilter) continue;
    blocks.push({ sourceName, type, results });
  }

  if (!blocks.length) {
    grid.innerHTML = `
      <div class="empty-state">
        <i class="bi bi-search"></i>
        <h5>Sin resultados para este filtro</h5>
        <p class="text-muted">Prueba con otra categoría o amplía el término de búsqueda.</p>
      </div>
    `;
    return;
  }

  grid.innerHTML = blocks.map(b => renderSourceBlock(b)).join('');
}

function renderSourceBlock({ sourceName, type, results }) {
  const cfg = SOURCE_CONFIG[type] || SOURCE_CONFIG.web;
  const icon = results[0]?.source_icon || '🔍';

  return `
    <div class="source-block" data-type="${type}">
      <div class="source-block-header">
        <span class="source-block-icon">${icon}</span>
        <span class="source-block-name" style="color:${cfg.color}">${escHtml(sourceName)}</span>
        <span class="source-block-count">${results.length} resultado${results.length !== 1 ? 's' : ''}</span>
      </div>
      <div class="source-block-results">
        ${results.map((r, i) => renderResultCard(r, i)).join('')}
      </div>
    </div>
  `;
}

function renderResultCard(r, idx) {
  const relClass = `relevance-${r.relevance || 'medium'}`;
  const titleHtml = r.url
    ? `<a href="${escHtml(r.url)}" target="_blank" rel="noopener" class="result-title">${escHtml(r.title)}</a>`
    : `<span class="result-title-text">${escHtml(r.title)}</span>`;

  const urlHtml = r.url
    ? `<div class="result-url"><i class="bi bi-link-45deg"></i> ${escHtml(r.url.substring(0, 80))}${r.url.length > 80 ? '…' : ''}</div>`
    : '';

  const dorkHtml = r.dork_used
    ? `<span class="dork-tag" title="${escHtml(r.dork_used)}"><i class="bi bi-code-slash"></i> ${escHtml(r.dork_used.substring(0, 50))}${r.dork_used.length > 50 ? '…' : ''}</span>`
    : '';

  const metaId = `meta-${r.id || idx}-${Math.random().toString(36).slice(2)}`;
  const hasMetadata = r.metadata && Object.keys(r.metadata).length > 0;
  const metaToggleHtml = hasMetadata
    ? `<button class="meta-toggle" onclick="toggleMeta('${metaId}')"><i class="bi bi-chevron-down"></i> metadata</button>`
    : '';

  const metaHtml = hasMetadata
    ? `<div class="metadata-panel" id="${metaId}" style="display:none">${renderMetaTable(r.metadata)}</div>`
    : '';

  return `
    <div class="result-card">
      <div class="result-card-top">
        <div style="flex:1">
          ${titleHtml}
        </div>
        <span class="relevance-badge ${relClass}">${r.relevance || 'medium'}</span>
      </div>
      ${urlHtml}
      <div class="result-desc">${escHtml(r.description || '').substring(0, 350)}</div>
      <div class="result-meta">
        ${dorkHtml}
        ${metaToggleHtml}
      </div>
      ${metaHtml}
    </div>
  `;
}

function renderMetaTable(meta) {
  const rows = Object.entries(meta)
    .filter(([, v]) => v !== null && v !== undefined && v !== '')
    .map(([k, v]) => {
      let val = typeof v === 'object' ? JSON.stringify(v, null, 2) : String(v);
      if (val.length > 200) val = val.substring(0, 200) + '…';
      return `<tr><td>${escHtml(k)}</td><td>${escHtml(val)}</td></tr>`;
    });
  return `<table>${rows.join('')}</table>`;
}

function toggleMeta(id) {
  const el = document.getElementById(id);
  if (!el) return;
  el.style.display = el.style.display === 'none' ? 'block' : 'none';
}

// ===== Loading =====
function showLoading() {
  document.getElementById('resultsSection').style.display = 'none';
  const overlay = document.getElementById('loadingOverlay');
  overlay.style.display = 'flex';

  document.getElementById('progressSources').innerHTML = SOURCES_LIST.map(s => `
    <div class="progress-source-item">
      <span>${s.icon} ${s.name}</span>
      <span class="dot"></span>
    </div>
  `).join('');
}

function hideLoading() {
  document.getElementById('loadingOverlay').style.display = 'none';
}

// ===== Error =====
function showError(msg) {
  document.getElementById('resultsSection').style.display = 'block';
  document.getElementById('resultsSummary').innerHTML = `
    <div class="alert alert-danger w-100 mb-0" style="background:rgba(255,82,82,0.1);border-color:#ff5252;color:#ff5252">
      <i class="bi bi-exclamation-triangle-fill me-2"></i>
      <strong>Error:</strong> ${escHtml(msg)}
    </div>
  `;
  document.getElementById('dorksSection').style.display = 'none';
  document.getElementById('sourceTabs').innerHTML = '';
  document.getElementById('resultsGrid').innerHTML = '';
}

// ===== Helpers =====
function categoryLabel(cat) {
  return { person: 'Persona', company: 'Empresa', general: 'General', public_contracts: 'Contratación Pública' }[cat] || cat;
}

function escHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

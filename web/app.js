const API = '/api';
const FAV_KEY = 'sscasn_favorites_v1';

const state = {
  view: 'search',
  offset: 0,
  limit: 50,
  total: 0,
  rows: [],
  filters: {},
  favorites: loadFavorites(),
  selectedId: null,
};

const $ = (id) => document.getElementById(id);

function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[c]);
}

function fmt(value) {
  return value === null || value === undefined ? '-' : Number(value).toLocaleString('id-ID');
}

function loadFavorites() {
  try { return JSON.parse(localStorage.getItem(FAV_KEY) || '{}'); }
  catch (_) { return {}; }
}

function saveFavorites() {
  localStorage.setItem(FAV_KEY, JSON.stringify(state.favorites));
  $('favCount').textContent = Object.keys(state.favorites).length;
}

async function api(params) {
  const response = await fetch(`${API}?${new URLSearchParams(params)}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Gagal menghubungi server');
  return data;
}

function currentFilters() {
  return {
    q: $('q').value.trim(),
    pendidikan: $('pendidikan').value,
    jurusan: $('jurusan').value.trim(),
    instansi: $('instansi').value,
    provinsi: $('provinsi').value,
    jenis_formasi: $('jenis').value,
    min_quota: $('minQuota').value,
    max_quota: $('maxQuota').value,
  };
}

function fillSelect(id, items, labelFn = (x) => x.label, valueFn = (x) => x.label) {
  const select = $(id);
  const first = select.options[0].outerHTML;
  select.innerHTML = first + items.map((item) =>
    `<option value="${esc(valueFn(item))}">${esc(labelFn(item))}</option>`).join('');
}

function fillDatalist(id, items, valueFn = (x) => x.label) {
  const list = document.getElementById(`opt-${id}`);
  if (!list) return;
  list.innerHTML = items.map((item) =>
    `<option value="${esc(valueFn(item))}"></option>`).join('');
}

async function loadOptions() {
  try {
    const [stats, meta] = await Promise.all([
      api({ action: 'stats' }),
      api({ action: 'meta' }),
    ]);
    fillDatalist('pendidikan', stats.pendidikan || []);
    fillDatalist('instansi', stats.instansi || []);
    fillDatalist('provinsi', stats.provinsi || []);
    fillDatalist('jenis', stats.jenis_formasi || []);
    try {
      const majors = await api({ action: 'majors' });
      fillDatalist('jurusan', majors.majors || []);
    } catch (_) {
      /* Jurusan tetap memakai input bebas jika daftar tidak tersedia. */
    }
    const info = meta.last_sync;
    if (info) {
      $('resultInfo').textContent =
        `Terakhir disinkronisasi: ${info.created_at} — total ${fmt(meta.total_formations)} formasi`;
    }
  } catch (error) {
    $('resultInfo').textContent = `Gagal memuat referensi: ${error.message}`;
  }
}

async function runSearch(offset = 0) {
  state.offset = offset;
  state.filters = currentFilters();
  $('resultInfo').textContent = 'Mencari...';
  $('heroStatus').textContent = state.filters.q ? `Mencari: ${state.filters.q}` : 'Mencari...';
  try {
    const data = await api({
      action: 'search',
      ...state.filters,
      limit: state.limit,
      offset,
    });
    state.rows = data.results;
    state.total = data.total;
    renderResults();
  } catch (error) {
    $('resultInfo').textContent = `Error: ${error.message}`;
  }
}

function renderResults() {
  const container = $('results');
  if (!state.rows.length) {
    container.innerHTML = '<li class="px-3 py-2 text-sm muted">Tidak ada formasi yang cocok.</li>';
  } else {
    container.innerHTML = state.rows.map((row) => `
      <li class="px-3 py-2 text-sm cursor-pointer transition-colors result-item ${selectedId === row.external_id ? 'bg-primary text-white' : ''}" data-id="${esc(row.external_id)}">
        <div class="result-item-head">
          <div>
            <b>${esc(row.nama_jabatan)}</b>
            <span class="muted"> — ${esc(row.instansi)}</span>
          </div>
          <button class="fav link" data-id="${esc(row.external_id)}">${state.favorites[row.external_id] ? '★' : '☆'}</button>
        </div>
        <div>${esc(row.lokasi_formasi)}</div>
        <div class="muted">Kebutuhan: ${fmt(row.total_quota)}</div>
      </li>`).join('');
  }
  $('resultInfo').textContent = `Ditemukan ${fmt(state.total)} formasi`;
  const start = state.total ? state.offset + 1 : 0;
  const end = Math.min(state.offset + state.limit, state.total);
  $('pageInfo').textContent = `${fmt(start)}–${fmt(end)} dari ${fmt(state.total)}`;
  $('prevPage').disabled = state.offset === 0;
  $('nextPage').disabled = end >= state.total;
}

function rowById(id) {
  return state.rows.find((row) => row.external_id === id);
}

async function openDetail(id) {
  try {
    const data = await api({ action: 'detail', id });
    if (data.error) throw new Error(data.error);
    const rows = [
      ['Instansi', data.instansi], ['Jenis instansi', data.jenis_instansi],
      ['Jabatan', data.nama_jabatan], ['Unit kerja', data.unit_name],
      ['Lokasi', data.lokasi_formasi],
      ['Provinsi', (data.regions || []).filter((r) => r.level === 1).map((r) => r.nama).join(', ') || 'Tidak disebutkan'],
      ['Kebutuhan', fmt(data.total_quota)], ['Jenis formasi', data.formation_type],
      ['Pendidikan', data.pendidikan_group],
      ['Usia', `${data.usia_min ?? '-'} – ${data.usia_max ?? '-'} tahun`],
      ['Estimasi gaji', `${fmt(data.penghasilan_min)} – ${fmt(data.penghasilan_max)}`],
    ];
    $('modalBody').innerHTML = `
      <h2>${esc(data.formation_name)}</h2>
      <p class="muted">ID: ${esc(data.external_id)}</p>
      <dl class="detail-grid">
        ${rows.map(([key, value]) => `<dt>${esc(key)}</dt><dd>${esc(value)}</dd>`).join('')}
        <dt>Kualifikasi</dt><dd>${esc(data.qualification_description || '-')}</dd>
        <dt>Deskripsi</dt><dd>${esc(data.jobdesc || '-')}</dd>
        <dt>Sumber</dt><dd><a class="link" href="${esc(data.source_url)}" target="_blank" rel="noopener">Buka di SSCASN ↗</a></dd>
      </dl>
      <h3>Jurusan diterima</h3>
      <div>${(data.educations || []).map((e) => `<span class="tag">${esc(e.jurusan || e.education_level)}</span>`).join('') || '-'}</div>
      <h3>Persyaratan</h3>
      <ul>${(data.requirements || []).map((r) => `<li>${esc(r.nama)}</li>`).join('') || '-'}</ul>
    `;
    $('modal').classList.remove('hidden');
  } catch (error) {
    alert(error.message);
  }
}

function toggleFavorite(id, row) {
  if (!row) return;
  if (state.favorites[id]) delete state.favorites[id];
  else state.favorites[id] = { row, note: '', saved_at: new Date().toISOString() };
  saveFavorites();
  renderResults();
}

function renderFavorites() {
  const items = Object.entries(state.favorites);
  $('favoriteList').innerHTML = items.length ? items.map(([id, item]) => `
    <div class="fav-item">
      <b>${esc(item.row.nama_jabatan)}</b> — ${esc(item.row.instansi)}
      <div class="muted">${esc(item.row.lokasi_formasi)}</div>
      <textarea data-id="${esc(id)}" placeholder="Catatan pribadi...">${esc(item.note || '')}</textarea>
      <div>
        <button class="link detail" data-id="${esc(id)}">Detail</button>
        <button class="link unfav" data-id="${esc(id)}">Hapus</button>
      </div>
    </div>`).join('') : '<p class="muted">Belum ada favorit. Klik ☆ pada hasil pencarian.</p>';

  $('favoriteList').querySelectorAll('textarea').forEach((area) =>
    area.addEventListener('input', (event) => {
      const key = event.target.dataset.id;
      if (state.favorites[key]) state.favorites[key].note = event.target.value;
      saveFavorites();
    }));
  $('favoriteList').querySelectorAll('.detail').forEach((button) =>
    button.addEventListener('click', () => openDetail(button.dataset.id)));
  $('favoriteList').querySelectorAll('.unfav').forEach((button) =>
    button.addEventListener('click', () => {
      delete state.favorites[button.dataset.id];
      saveFavorites();
      renderFavorites();
    }));
}

async function loadStats() {
  try {
    const stats = await api({ action: 'stats' });
    $('summaryCards').innerHTML = `
      <div class="card"><div class="value">${fmt(stats.total_formasi)}</div><div class="label">Total formasi</div></div>
      <div class="card"><div class="value">${fmt(stats.total_kebutuhan)}</div><div class="label">Total kebutuhan ASN</div></div>
      <div class="card"><div class="value">${(stats.instansi || []).length}</div><div class="label">Jumlah instansi</div></div>
    `;
    const charts = [
      ['Formasi per Provinsi', stats.provinsi, 12],
      ['Formasi per Pendidikan', stats.pendidikan, 12],
      ['Formasi per Instansi', stats.instansi, 12],
      ['Formasi per Jenis', stats.jenis_formasi, 8],
    ];
    $('charts').innerHTML = charts.map(([title, items, max]) => {
      const top = (items || []).slice(0, max);
      const peak = Math.max(1, ...top.map((x) => x.value));
      return `<div class="chart"><h3>${esc(title)}</h3>${top.map((item) => `
        <div class="bar"><span>${esc(item.label || 'Tidak disebutkan')}</span><span>${fmt(item.value)}</span>
          <div class="track"><div class="fill" style="width:${(item.value / peak) * 100}%"></div></div>
        </div>`).join('')}</div>`;
    }).join('');
  } catch (error) {
    $('charts').textContent = error.message;
  }
}

async function exportCSV() {
  $('btnExport').disabled = true;
  try {
    let offset = 0;
    let total = 0;
    const all = [];
    do {
      const data = await api({ action: 'search', ...state.filters, limit: 200, offset });
      total = data.total;
      all.push(...data.results);
      offset += 200;
    } while (offset < total);
    const header = ['ID Formasi', 'Nama Instansi', 'Jenis Instansi', 'Nama Jabatan', 'Unit Kerja',
      'Lokasi Penempatan', 'Provinsi', 'Pendidikan', 'Jurusan', 'Jenis Formasi',
      'Jumlah Kebutuhan', 'Kualifikasi Pendidikan', 'URL SSCASN', 'Waktu Pengambilan Data'];
    const quote = (value) => `"${String(value ?? '').replace(/"/g, '""')}"`;
    const lines = [header.map(quote).join(',')];
    all.forEach((row) => lines.push([
      row.external_id, row.instansi, row.jenis_instansi, row.nama_jabatan, row.unit_name,
      row.lokasi_formasi, row.provinsi || 'Tidak disebutkan', row.pendidikan_group,
      row.qualification_description, row.formation_type, row.total_quota,
      row.qualification_description, row.source_url, row.last_synced_at,
    ].map(quote).join(',')));
    const blob = new Blob(['\ufeff' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `sscasn-formasi-${new Date().toISOString().slice(0, 10)}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  } catch (error) {
    alert(error.message);
  } finally {
    $('btnExport').disabled = false;
  }
}

function setView(view) {
  state.view = view;
  document.querySelectorAll('.view').forEach((section) => section.classList.add('hidden'));
  $(`view-${view}`).classList.remove('hidden');
  document.querySelectorAll('.nav').forEach((button) => button.classList.toggle('active', button.dataset.view === view));
  if (view === 'stats') loadStats();
  if (view === 'favorites') renderFavorites();
}

document.querySelectorAll('.nav').forEach((button) =>
  button.addEventListener('click', (event) => {
    event.preventDefault();
    setView(button.dataset.view);
  }));
$('btnSearch').addEventListener('click', () => runSearch(0));
$('q').addEventListener('keydown', (event) => { if (event.key === 'Enter') runSearch(0); });
$('btnReset').addEventListener('click', () => {
  ['q', 'jurusan', 'minQuota', 'maxQuota'].forEach((id) => { $(id).value = ''; });
  ['pendidikan', 'instansi', 'provinsi', 'jenis'].forEach((id) => { $(id).value = ''; });
  runSearch(0);
});
$('prevPage').addEventListener('click', () => runSearch(Math.max(0, state.offset - state.limit)));
$('nextPage').addEventListener('click', () => runSearch(state.offset + state.limit));
$('btnExport').addEventListener('click', exportCSV);
$('results').addEventListener('click', (event) => {
  const item = event.target.closest('.result-item');
  if (!item) return;
  const favButton = event.target.closest('.fav');
  if (favButton) {
    toggleFavorite(favButton.dataset.id, rowById(favButton.dataset.id));
    return;
  }
  selectedId = item.dataset.id;
  openDetail(item.dataset.id);
});
$('closeModal').addEventListener('click', () => $('modal').classList.add('hidden'));
$('modal').addEventListener('click', (event) => {
  if (event.target === $('modal')) $('modal').classList.add('hidden');
});

saveFavorites();
loadOptions();
runSearch(0);

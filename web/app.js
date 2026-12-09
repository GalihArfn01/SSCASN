const API = '/api';
const FAV_KEY = 'sscasn_favorites_v1';
const EVENT_NAME = 'Seleksi CASN Nasional 2026';
const PAGE_SIZE = 10;
const RENDER_LIMIT = 300;

const state = {
  view: 'search',
  filters: { jabatan: [], instansi: [], lokasi: [], provinsi: [], jenis: [], jenjang: [], pendidikan: [] },
  options: { jabatan: [], instansi: [], lokasi: [], provinsi: [], jenis: [], jenjang: [], pendidikan: [] },
  text: { q: '', jurusan: '', min_quota: '', max_quota: '' },
  rows: [],
  total: 0,
  totalAll: 0,
  pending: false,
  requestSeq: 0,
  selectedId: null,
  favorites: loadFavorites(),
  detailCache: new Map(),
};

let searchTimer = null;
let loaderObserver = null;
const combos = [];

const $ = (id) => document.getElementById(id);

/* ------------------------------------------------------------------ */
/* Util                                                               */
/* ------------------------------------------------------------------ */

function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[c]);
}

function fmt(value) {
  return value === null || value === undefined ? '-' : Number(value).toLocaleString('id-ID');
}

function textValue(value) {
  return value === null || value === undefined ? '' : String(value);
}

function optionValueOf(option) {
  if (option && typeof option === 'object') return textValue(option.value);
  return textValue(option);
}

function optionLabelOf(option) {
  if (option && typeof option === 'object') return textValue(option.label ?? option.value);
  return textValue(option);
}

function money(value) {
  return `Rp ${Number(value).toLocaleString('id-ID')}`;
}

function moneyRange(min, max) {
  if (min === null || min === undefined) {
    if (max === null || max === undefined) return '-';
    return money(max);
  }
  if (max === null || max === undefined) return money(min);
  return `${money(min)} – ${money(max)}`;
}

function ageRange(min, max) {
  if (min == null && max == null) return '-';
  if (min != null && max != null) return `${min} – ${max} tahun`;
  return `${min ?? max} tahun`;
}

function loadFavorites() {
  try { return JSON.parse(localStorage.getItem(FAV_KEY) || '{}'); }
  catch (_) { return {}; }
}

function saveFavorites() {
  localStorage.setItem(FAV_KEY, JSON.stringify(state.favorites));
  const count = Object.keys(state.favorites).length;
  const badge = $('favCount');
  if (badge) badge.textContent = count;
}

async function api(params) {
  const query = params instanceof URLSearchParams
    ? params.toString()
    : new URLSearchParams(params).toString();
  const response = await fetch(`${API}?${query}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Gagal menghubungi server');
  return data;
}

/* ------------------------------------------------------------------ */
/* Ikon (Lucide)                                                      */
/* ------------------------------------------------------------------ */

const ICONS = {
  'map-pin': '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"></path><circle cx="12" cy="10" r="3"></circle>',
  users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path><path d="M16 3.128a4 4 0 0 1 0 7.744"></path><path d="M22 21v-2a4 4 0 0 0-3-3.87"></path><circle cx="9" cy="7" r="4"></circle>',
  briefcase: '<path d="M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"></path><rect width="20" height="14" x="2" y="6" rx="2"></rect>',
  'calendar-days': '<path d="M8 2v3"></path><path d="M16 2v3"></path><rect x="3" y="3" width="18" height="18" rx="2"></rect><path d="M3 9h18"></path><path d="M8 13h.01"></path><path d="M12 13h.01"></path><path d="M16 13h.01"></path><path d="M8 17h.01"></path><path d="M12 17h.01"></path><path d="M16 17h.01"></path>',
  banknote: '<rect width="20" height="12" x="2" y="6" rx="2"></rect><circle cx="12" cy="12" r="2"></circle><path d="M6 12h.01M18 12h.01"></path>',
  'graduation-cap': '<path d="M21.42 10.922a1 1 0 0 0-.019-1.838L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.832l8.57 3.908a2 2 0 0 0 1.66 0z"></path><path d="M22 10v6"></path><path d="M6 12.5V16a6 3 0 0 0 12 0v-3.5"></path>',
  'file-text': '<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"></path><path d="M14 2v5a1 1 0 0 0 1 1h5"></path><path d="M10 9H8"></path><path d="M16 13H8"></path><path d="M16 17H8"></path>',
  'list-checks': '<path d="M13 5h8"></path><path d="M13 12h8"></path><path d="M13 19h8"></path><path d="m3 17 2 2 4-4"></path><path d="m3 7 2 2 4-4"></path>',
  'circle-check': '<circle cx="12" cy="12" r="10"></circle><path d="m16 9-5.5 5.5L8 12"></path>',
  'external-link': '<path d="M15 3h6v6"></path><path d="M10 14 21 3"></path><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>',
  'loader-circle': '<path d="M21 12a9 9 0 1 1-6.219-8.56"></path>',
  'chevron-left': '<path d="m15 18-6-6 6-6"></path>',
  search: '<path d="m21 21-4.34-4.34"></path><circle cx="11" cy="11" r="8"></circle>',
  check: '<path d="M20 6 9 17l-5-5"></path>',
  x: '<path d="M18 6 6 18"></path><path d="m6 6 12 12"></path>',
};

function icon(name, cls = '', size = 24) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="${cls}" aria-hidden="true">${ICONS[name] || ''}</svg>`;
}

function starIcon(filled) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" fill="${filled ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.122 2.122 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0 1.597-1.16z"></path></svg>`;
}

/* ------------------------------------------------------------------ */
/* Logo instansi (mapping sama dengan web SSCASN)                     */
/* ------------------------------------------------------------------ */

const CASN_LOGOS = [
  { match: 'Badan Pengawasan Keuangan dan Pembangunan', file: 'logo_badan_pengawasan_keuangan_dan_pembangunan_bpkp.webp' },
  { match: 'Badan Pemeriksa Keuangan', file: 'logo_badan_pemeriksa_keuangan_bpk.webp' },
  { match: 'Badan Gizi Nasional', file: 'logo_badan_gizi_nasional_bgn.webp' },
  { match: 'Badan Intelijen Negara', file: 'logo_badan_intelijen_negara_bin.webp' },
  { match: 'Badan Pusat Statistik', file: 'logo_badan_pusat_statistik_bps.webp' },
  { match: 'Badan Siber dan Sandi Negara', file: 'logo_badan_siber_dan_sandi_negara_bssn.webp' },
  { match: 'Kejaksaan Republik Indonesia', file: 'logo_kejaksaan_agung_kejagung.webp' },
  { match: 'Kementerian Agama', file: 'logo_kementerian_agama_kemenag.webp' },
  { match: 'Kementerian Hak Asasi Manusia', file: 'logo_kementerian_hak_asasi_manusia_kemenham.webp' },
  { match: 'Kementerian Hukum', file: 'logo_kementerian_hukum_kemenkum.webp' },
  { match: 'Kementerian Imigrasi dan Pemasyarakatan', file: 'logo_kementerian_imigrasi_dan_pemasyarakatan_kemenimipas.webp' },
  { match: 'Kementerian Kehutanan', file: 'logo_kementerian_kehutanan_kemenhut.webp' },
  { match: 'Kementerian Kelautan dan Perikanan', file: 'logo_kementerian_kelautan_dan_perikanan_kkp.webp' },
  { match: 'Kementerian Kependudukan Dan Pembangunan Keluarga/Badan Kependudukan Dan Keluarga Berencana Nasional', file: 'logo_kementerian_kependudukan_dan_pembangunan_keluarga_kemendukbangga.webp' },
  { match: 'Kementerian Kesehatan', file: 'logo_kementerian_kesehatan_kemenkes.webp' },
  { match: 'Kementerian Keuangan', file: 'logo_kementerian_keuangan_kemenkeu.webp' },
  { match: 'Kementerian Koperasi', file: 'logo_kementerian_koperasi_kemenkop.webp' },
  { match: 'Kementerian Luar Negeri', file: 'logo_kementerian_luar_negeri_kemlu.webp' },
  { match: 'Kementerian Pemuda dan Olahraga', file: 'logo_kementerian_pemuda_dan_olahraga_kemenpora.webp' },
  { match: 'Kementerian Pendidikan Dasar dan Menengah', file: 'logo_kementerian_pendidikan_dasar_dan_menengah_kemendikdasmen.webp' },
  { match: 'Kementerian Pendidikan Tinggi, Sains, dan Teknologi', file: 'logo_kementerian_pendidikan_tinggi_sains_dan_teknologi_kemdiktisaintek.webp' },
  { match: 'Kementerian Pertanian', file: 'logo_kementerian_pertanian_kementan.webp' },
  { match: 'Kepolisian Negara', file: 'logo_kepolisian_negara_republik_indonesia_polri.webp' },
  { match: 'Mahkamah Agung RI', file: 'logo_mahkamah_agung_ma.webp' },
];

function logoSrc(instansi) {
  const name = String(instansi || '').toLowerCase();
  const found = CASN_LOGOS.find((item) => name.includes(item.match.toLowerCase()));
  return found
    ? `/assets/logo/casn_phtc_2026/${found.file}`
    : '/assets/logo/pancasila.webp';
}

/* ------------------------------------------------------------------ */
/* Combobox filter                                                    */
/* ------------------------------------------------------------------ */

const COMBO_DEFS = [
  { id: 'filter-nama-jabatan', key: 'jabatan', optionKey: 'jabatan', param: 'jabatan', placeholder: '-- Pilih Nama Jabatan --' },
  { id: 'filter-instansi', key: 'instansi', optionKey: 'instansi', param: 'instansi', placeholder: '-- Pilih Instansi --' },
  { id: 'filter-lokasi-formasi', key: 'lokasi', optionKey: 'lokasi', param: 'lokasi', placeholder: '-- Pilih Lokasi Formasi --' },
  { id: 'filter-provinsi', key: 'provinsi', optionKey: 'provinsi', param: 'provinsi', placeholder: '-- Pilih Provinsi --' },
  { id: 'filter-jenis-formasi', key: 'jenis', optionKey: 'jenis', param: 'jenis_formasi', placeholder: '-- Pilih Jenis Formasi --' },
  { id: 'filter-jenjang', key: 'jenjang', optionKey: 'jenjang', param: 'pendidikan', placeholder: '-- Pilih Jenjang Pendidikan --' },
  { id: 'filter-nama-pendidikan', key: 'pendidikan', optionKey: 'pendidikan', param: 'nama_pendidikan', placeholder: '-- Pilih Nama Pendidikan --' },
];

function setupComboboxes() {
  COMBO_DEFS.forEach((def) => {
    const input = $(def.id);
    if (!input) return;
    const root = input.closest('[data-combobox]');
    const field = root.querySelector('.combobox-field');
    const chips = root.querySelector('.combobox-chips');
    const list = root.querySelector('.combobox-list');
    const chevron = root.querySelector('.combobox-chevron');
    const clear = root.querySelector('.combobox-clear');
    const placeholder = input.getAttribute('placeholder') || '';
    const combo = {
      ...def, root, field, chips, input, list, chevron, clear, placeholder,
      matches: [], highlight: -1, open: false,
    };
    combos.push(combo);

    field.addEventListener('mousedown', (event) => {
      if (event.target.closest('.combo-chip-remove')) return;
      if (event.target !== input) {
        event.preventDefault();
        input.focus();
      }
      openCombo(combo);
    });
    input.addEventListener('focus', () => openCombo(combo));
    input.addEventListener('click', () => openCombo(combo));
    input.addEventListener('input', () => {
      combo.open = true;
      renderCombo(combo, input.value.trim());
      showList(combo, true);
    });
    input.addEventListener('keydown', (event) => onComboKey(combo, event));

    clear.addEventListener('mousedown', (event) => {
      event.preventDefault();
      event.stopPropagation();
      clearCombo(combo);
    });

    chips.addEventListener('mousedown', (event) => {
      const remove = event.target.closest('.combo-chip-remove');
      if (!remove) return;
      event.preventDefault();
      event.stopPropagation();
      removeValue(combo, remove.dataset.value);
    });

    list.addEventListener('mousedown', (event) => {
      const item = event.target.closest('li[data-index]');
      if (!item) return;
      event.preventDefault();
      chooseCombo(combo, Number(item.dataset.index));
    });

    list.addEventListener('mousemove', (event) => {
      const item = event.target.closest('li[data-index]');
      if (!item) return;
      setHighlight(combo, Number(item.dataset.index), false);
    });
  });

  document.addEventListener('mousedown', (event) => {
    combos.forEach((combo) => {
      if (combo.open && !combo.root.contains(event.target)) closeCombo(combo);
    });
  }, true);
}

function selectedValues(combo) {
  return state.filters[combo.key];
}

function openCombo(combo) {
  if (combo.open) return;
  combos.forEach((other) => {
    if (other !== combo && other.open) closeCombo(other);
  });
  combo.open = true;
  renderCombo(combo, '');
  showList(combo, true);
}

function showList(combo, visible) {
  combo.list.classList.toggle('hidden', !visible);
  combo.chevron.classList.toggle('rotate-180', visible && combo.open);
}

function syncComboIcons(combo) {
  const has = selectedValues(combo).length > 0;
  combo.clear.classList.toggle('hidden', !has);
  combo.chevron.classList.toggle('hidden', has);
  combo.input.setAttribute('placeholder', has ? '' : combo.placeholder);
}

function labelFor(combo, value) {
  const options = state.options[combo.optionKey] || [];
  const found = options.find((option) => optionValueOf(option) === String(value));
  return found ? optionLabelOf(found) : String(value);
}

function updateChips(combo) {
  const values = selectedValues(combo);
  combo.chips.innerHTML = values.map((value) => {
    const label = labelFor(combo, value);
    return `
    <span class="combo-chip" title="${esc(label)}">
      <span class="combo-chip-label">${esc(label)}</span>
      <button type="button" class="combo-chip-remove" data-value="${esc(value)}" aria-label="Hapus ${esc(label)}">
        ${icon('x', '', 11)}
      </button>
    </span>`;
  }).join('');
  syncComboIcons(combo);
}

function renderCombo(combo, query) {
  const options = state.options[combo.optionKey] || [];
  const q = String(query || '').toLowerCase();
  const matches = options.filter((option) => {
    if (!q) return true;
    const value = optionValueOf(option);
    const label = optionLabelOf(option);
    return value.toLowerCase().includes(q) || label.toLowerCase().includes(q);
  });
  combo.matches = matches;
  combo.highlight = -1;
  const selected = new Set(selectedValues(combo));

  if (!options.length) {
    combo.list.innerHTML = '<li class="px-3 py-2 text-sm text-gray-400">Memuat opsi...</li>';
    return;
  }
  if (!matches.length) {
    combo.list.innerHTML = '<li class="px-3 py-2 text-sm text-gray-400">Tidak ditemukan</li>';
    return;
  }

  const shown = matches.slice(0, RENDER_LIMIT);
  let html = shown.map((option, index) => {
    const value = optionValueOf(option);
    const label = optionLabelOf(option);
    const isSelected = selected.has(value);
    const classes = isSelected
      ? 'bg-primary/5 text-primary font-medium'
      : 'text-gray-700';
    return `<li data-index="${index}" data-value="${esc(value)}" data-selected="${isSelected ? '1' : '0'}" title="${esc(label)}" class="flex items-center justify-between gap-2 px-3 py-2 text-sm cursor-pointer transition-colors hover:bg-primary/10 hover:text-primary ${classes}">
      <span class="combo-option-label">${esc(label)}</span>
      ${isSelected ? icon('check', 'shrink-0', 14) : ''}
    </li>`;
  }).join('');
  if (matches.length > RENDER_LIMIT) {
    html += `<li class="px-3 py-2 text-xs text-gray-400">${fmt(matches.length - RENDER_LIMIT)} opsi lainnya, ketik untuk mempersempit…</li>`;
  }
  combo.list.innerHTML = html;
}

function setHighlight(combo, index, scroll) {
  const items = combo.list.querySelectorAll('li[data-index]');
  if (!items.length) return;
  const total = items.length;
  combo.highlight = ((index % total) + total) % total;
  items.forEach((item, i) => {
    const isHighlighted = i === combo.highlight;
    const isSelected = item.dataset.selected === '1';
    item.classList.toggle('bg-primary', isHighlighted);
    item.classList.toggle('text-white', isHighlighted);
    item.classList.toggle('bg-primary/5', !isHighlighted && isSelected);
    item.classList.toggle('text-primary', !isHighlighted && isSelected);
    item.classList.toggle('text-gray-700', !isHighlighted && !isSelected);
  });
  if (scroll) items[combo.highlight].scrollIntoView({ block: 'nearest' });
}

function onComboKey(combo, event) {
  if (event.key === 'Escape') {
    closeCombo(combo);
    return;
  }
  if (event.key === 'Backspace' && !combo.input.value) {
    const values = selectedValues(combo);
    if (values.length) {
      event.preventDefault();
      removeValue(combo, values[values.length - 1]);
    }
    return;
  }
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault();
    if (!combo.open) openCombo(combo);
    if (!combo.matches.length) return;
    const next = event.key === 'ArrowDown'
      ? (combo.highlight < 0 ? 0 : combo.highlight + 1)
      : (combo.highlight < 0 ? combo.matches.length - 1 : combo.highlight - 1);
    setHighlight(combo, next, true);
    return;
  }
  if (event.key === 'Enter' && combo.open && combo.highlight >= 0) {
    event.preventDefault();
    chooseCombo(combo, combo.highlight);
  }
}

function chooseCombo(combo, index) {
  const option = combo.matches[index];
  if (!option) return;
  const value = optionValueOf(option);
  const values = state.filters[combo.key];
  const position = values.indexOf(value);
  if (position >= 0) values.splice(position, 1);
  else values.push(value);

  const scrollTop = combo.list.scrollTop;
  combo.input.value = '';
  updateChips(combo);
  renderCombo(combo, '');
  combo.list.scrollTop = scrollTop;
  showList(combo, true);
  scheduleSearch();
}

function removeValue(combo, value) {
  const values = state.filters[combo.key];
  const position = values.indexOf(String(value));
  if (position < 0) return;
  values.splice(position, 1);
  updateChips(combo);
  renderCombo(combo, combo.input.value.trim());
  scheduleSearch();
}

function clearCombo(combo) {
  state.filters[combo.key] = [];
  combo.input.value = '';
  updateChips(combo);
  combo.open = false;
  showList(combo, false);
  syncComboIcons(combo);
  scheduleSearch();
}

function closeCombo(combo) {
  combo.open = false;
  combo.input.value = '';
  showList(combo, false);
  syncComboIcons(combo);
}

function resetCombos() {
  combos.forEach((combo) => {
    state.filters[combo.key] = [];
    combo.input.value = '';
    combo.open = false;
    updateChips(combo);
    showList(combo, false);
    syncComboIcons(combo);
  });
}

function resetFilters() {
  resetCombos();
  ['filter-q', 'filter-jurusan', 'filter-min-quota', 'filter-max-quota'].forEach((id) => {
    const element = $(id);
    if (element) element.value = '';
  });
  state.text = { q: '', jurusan: '', min_quota: '', max_quota: '' };
  runSearch(true);
}

function activeFilterCount() {
  const comboCount = Object.values(state.filters).reduce(
    (sum, values) => sum + (Array.isArray(values) ? values.length : 0), 0);
  const text = state.text || {};
  const q = String(text.q || '').trim();
  const jurusan = String(text.jurusan || '').trim();
  const min = String(text.min_quota || '').trim();
  const max = String(text.max_quota || '').trim();
  let textCount = 0;
  if (q) textCount += 1;
  if (jurusan) textCount += 1;
  if (min !== '' || max !== '') textCount += 1;
  return comboCount + textCount;
}

/* ------------------------------------------------------------------ */
/* Pencarian & daftar hasil                                           */
/* ------------------------------------------------------------------ */

function scheduleSearch() {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => runSearch(true), 500);
}

async function runSearch(reset = true) {
  clearTimeout(searchTimer);
  const seq = ++state.requestSeq;
  const offset = reset ? 0 : state.rows.length;
  state.pending = true;
  setSearching(reset);

  if (reset) {
    state.selectedId = null;
    resetDetail();
    renderListState('loading');
    updateSummary();
  } else {
    addLoader();
  }

  const params = new URLSearchParams({
    action: 'search',
    limit: String(PAGE_SIZE),
    offset: String(offset),
  });
  COMBO_DEFS.forEach((def) => {
    (state.filters[def.key] || []).forEach((value) => params.append(def.param, value));
  });

  const text = state.text || {};
  const q = String(text.q || '').trim();
  if (q) params.set('q', q);
  const jurusan = String(text.jurusan || '').trim();
  if (jurusan) params.set('jurusan', jurusan);
  const minQuota = Number(String(text.min_quota || '').trim());
  const maxQuota = Number(String(text.max_quota || '').trim());
  if (minQuota > 0) params.set('min_quota', String(minQuota));
  if (maxQuota > 0) params.set('max_quota', String(maxQuota));

  try {
    const data = await api(params);
    if (seq !== state.requestSeq) return;
    state.total = data.total;
    state.rows = reset ? data.results : state.rows.concat(data.results);
    if (!activeFilterCount() && !state.totalAll) state.totalAll = data.total;
    renderResults(reset);
    updateSummary();
  } catch (error) {
    if (seq !== state.requestSeq) return;
    renderListState('error', error.message);
  } finally {
    if (seq === state.requestSeq) {
      state.pending = false;
      setSearching(false);
      updateSummary();
    }
  }
}

function setSearching(busy) {
  const button = $('btnSearch');
  if (!button) return;
  button.disabled = busy;
  $('searchIcon').classList.toggle('hidden', busy);
  $('searchSpinner').classList.toggle('hidden', !busy);
}

function updateSummary() {
  const count = activeFilterCount();
  $('totalChip').textContent = `Total ${fmt(state.totalAll)} formasi`;

  if (state.pending) {
    $('filterSummary').textContent = 'Mencari formasi...';
    return;
  }
  if (count > 0) {
    $('filterSummary').innerHTML =
      `Menampilkan <span class="font-semibold text-slate-700">${fmt(state.total)}</span> formasi sesuai filter ` +
      `<span class="inline-flex items-center rounded-full bg-danger/10 text-danger px-2.5 py-0.5 text-xs font-semibold">${count} filter aktif</span>`;
  } else {
    $('filterSummary').textContent = 'Menampilkan semua formasi';
  }
}

function loaderHtml() {
  return `<div id="listLoader" class="py-4 text-center">
    <span class="inline-flex items-center gap-2 text-sm text-slate-400">
      ${icon('loader-circle', 'w-4 h-4 animate-spin')}Memuat formasi lainnya...
    </span>
  </div>`;
}

function addLoader() {
  if ($('listLoader') || state.rows.length >= state.total) return;
  $('resultList').insertAdjacentHTML('beforeend', loaderHtml());
}

function removeLoader() {
  const loader = $('listLoader');
  if (loader) loader.remove();
}

function observeLoader() {
  if (loaderObserver) loaderObserver.disconnect();
  const target = $('listLoader');
  if (!target) return;
  loaderObserver = new IntersectionObserver((entries) => {
    if (entries[0] && entries[0].isIntersecting && !state.pending) {
      loaderObserver.disconnect();
      runSearch(false);
    }
  }, { rootMargin: '200px' });
  loaderObserver.observe(target);
}

function renderListState(kind, message) {
  if (loaderObserver) loaderObserver.disconnect();
  const container = $('resultList');
  if (kind === 'loading') {
    container.innerHTML = `<div class="rounded-2xl border border-slate-200 bg-white p-10 text-center">
      ${icon('loader-circle', 'w-10 h-10 text-primary mx-auto mb-2 animate-spin')}
      <p class="text-base font-semibold text-slate-700">Memuat daftar formasi...</p>
      <p class="text-sm text-slate-400">Mohon tunggu sebentar.</p>
    </div>`;
    return;
  }
  if (kind === 'error') {
    container.innerHTML = `<div class="rounded-2xl border border-slate-200 bg-white p-10 text-center">
      ${icon('search', 'w-10 h-10 text-danger mx-auto mb-2')}
      <p class="text-base font-semibold text-slate-700">Gagal memuat formasi</p>
      <p class="text-sm text-slate-400">${esc(message || 'Terjadi kesalahan.')}</p>
    </div>`;
    return;
  }
  container.innerHTML = `<div class="rounded-2xl border border-slate-200 bg-white p-10 text-center">
    ${icon('search', 'w-10 h-10 text-slate-300 mx-auto mb-2')}
    <p class="text-base font-semibold text-slate-700">Tidak ada formasi yang cocok</p>
    <p class="text-sm text-slate-400">Coba ubah atau reset filter.</p>
  </div>`;
}

function cardClass(active) {
  const base = 'result-card w-full text-left rounded-2xl border p-4 transition shadow-sm hover:shadow-md';
  return active
    ? `${base} border-primary ring-1 ring-primary/30 bg-primary/5`
    : `${base} border-slate-200 bg-white hover:border-primary/50`;
}

function cardHtml(row) {
  const active = row.external_id === state.selectedId;
  const jabatan = row.nama_jabatan || row.formation_name || '-';
  return `<button type="button" class="${cardClass(active)}" data-id="${esc(row.external_id)}">
    <div class="flex items-center gap-3">
      <div class="w-12 h-12 shrink-0 rounded-lg bg-slate-50 border border-slate-100 p-1.5 flex items-center justify-center overflow-hidden">
        <img alt="${esc(row.instansi || '')}" loading="lazy" decoding="async" class="w-full h-full object-contain" src="${logoSrc(row.instansi)}">
      </div>
      <div class="flex-1 min-w-0">
        <h3 class="text-sm font-bold text-slate-800 leading-snug line-clamp-2">${esc(jabatan)}</h3>
        <p class="text-xs font-medium text-slate-500 mt-0.5 line-clamp-1">${esc(row.instansi || '-')}</p>
      </div>
    </div>
    <div class="mt-2 flex items-start gap-1.5 text-xs text-slate-500">
      ${icon('map-pin', 'shrink-0 mt-0.5 text-slate-400', 12)}
      <span class="line-clamp-2 leading-snug">${esc(row.lokasi_formasi || '-')}</span>
    </div>
    <div class="mt-2 flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5 text-xs">
      <div class="flex flex-wrap items-center gap-2">
        <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-primary/10 text-primary font-semibold">${esc(row.nama_event || EVENT_NAME)}</span>
        <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-danger/10 text-danger font-semibold">CPNS</span>
      </div>
      <div class="flex items-center gap-2 text-slate-500">
        ${icon('users', 'shrink-0', 12)}
        <span class="font-bold text-slate-700">${esc(row.formation_type || 'UMUM')}</span>
        <span class="text-slate-300">|</span>
        <span>${fmt(row.total_quota)} kebutuhan</span>
      </div>
    </div>
  </button>`;
}

function renderResults(reset) {
  if (loaderObserver) loaderObserver.disconnect();
  const container = $('resultList');
  if (reset) container.innerHTML = '';
  else removeLoader();

  if (!state.rows.length) {
    renderListState('empty');
    return;
  }

  const existing = container.querySelectorAll('.result-card').length;
  const rows = state.rows.slice(existing);
  container.insertAdjacentHTML('beforeend', rows.map(cardHtml).join(''));

  if (state.rows.length < state.total) {
    container.insertAdjacentHTML('beforeend', loaderHtml());
    observeLoader();
  }
}

function refreshActiveCards() {
  document.querySelectorAll('#resultList .result-card').forEach((button) => {
    button.className = cardClass(button.dataset.id === state.selectedId);
  });
}

/* ------------------------------------------------------------------ */
/* Detail formasi                                                     */
/* ------------------------------------------------------------------ */

function resetDetail() {
  const placeholder = $('detailPlaceholder');
  const content = $('detailContent');
  if (placeholder) placeholder.classList.remove('hidden');
  if (content) {
    content.classList.add('hidden');
    content.innerHTML = '';
  }
  const mobile = $('mobileDetail');
  if (mobile) mobile.classList.add('hidden');
  document.body.style.overflow = '';
}

function detailHero(data) {
  const id = data.external_id;
  const saved = !!state.favorites[id];
  const jabatan = data.nama_jabatan || data.formation_name || '-';
  const instansi = data.instansi || '-';
  const eventName = data.nama_event || EVENT_NAME;
  return `<div class="relative px-5 sm:px-6 py-5 border-b border-slate-100 bg-white overflow-hidden">
    <img alt="" aria-hidden="true" class="pointer-events-none select-none absolute -right-6 -bottom-4 h-40 w-auto opacity-[0.07]" src="/assets/indo_2.svg">
    <div class="relative flex flex-wrap items-start gap-4">
      <div class="w-16 h-16 sm:w-20 sm:h-20 shrink-0 rounded-xl bg-white border border-slate-200 p-2 flex items-center justify-center shadow-sm">
        <img alt="${esc(instansi)}" class="w-full h-full object-contain" src="${logoSrc(instansi)}">
      </div>
      <div class="flex-1 min-w-0">
        <h2 class="text-lg sm:text-xl font-bold text-slate-800 leading-snug">${esc(jabatan)}</h2>
        <p class="text-sm font-medium text-slate-600 mt-1 line-clamp-2">${esc(instansi)}</p>
        <div class="flex flex-wrap items-center gap-2 mt-2">
          <span class="inline-flex items-center rounded-md bg-primary/10 text-primary px-2 py-0.5 text-[11px] font-semibold">${esc(eventName)}</span>
          <span class="inline-flex items-center rounded-md bg-danger/10 text-danger px-2 py-0.5 text-[11px] font-semibold">CPNS</span>
        </div>
      </div>
      <a href="https://daftar-sscasn.bkn.go.id/login" target="_blank" rel="noopener noreferrer" class="inline-flex w-full shrink-0 items-center justify-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-xs font-bold !text-white no-underline transition hover:opacity-90 sm:w-auto">
        ${icon('external-link', '', 13)}Daftar Sekarang
      </a>
      <button type="button" data-fav-id="${esc(id)}" title="${saved ? 'Hapus dari favorit' : 'Simpan ke favorit'}" class="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-slate-200 bg-white transition ${saved ? '' : 'text-slate-400 hover:text-primary'}"${saved ? ' style="color:#fbb92e"' : ''}>
        ${starIcon(saved)}
      </button>
    </div>
    <div class="relative mt-5 grid grid-cols-2 gap-x-6 gap-y-4">
      ${infoTile('users', 'Kebutuhan', `${fmt(data.total_quota)} orang`)}
      ${infoTile('briefcase', 'Jenis Formasi', data.formation_type || 'UMUM')}
      ${infoTile('calendar-days', 'Rentang Usia', ageRange(data.usia_min, data.usia_max))}
      ${infoTile('banknote', 'Estimasi Gaji', moneyRange(data.penghasilan_min, data.penghasilan_max))}
    </div>
  </div>`;
}

function infoTile(iconName, label, value) {
  return `<div class="flex min-w-0 items-start gap-2.5">
    <span class="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">${icon(iconName, '', 14)}</span>
    <div class="min-w-0">
      <div class="text-[10px] font-semibold text-slate-400 uppercase tracking-wide">${label}</div>
      <p class="text-sm font-bold text-slate-800 leading-snug">${esc(value)}</p>
    </div>
  </div>`;
}

function detailSection(iconName, title, content, extra = '') {
  return `<div class="py-4">
    <div class="flex items-center gap-1.5 text-[11px] font-bold text-slate-500 uppercase tracking-wide mb-1.5">
      <span class="text-primary">${icon(iconName, '', 14)}</span>${title}${extra}
    </div>
    ${content}
  </div>`;
}

function requirementsHtml(requirements) {
  if (!requirements || !requirements.length) {
    return '<p class="text-sm text-slate-400">-</p>';
  }
  return `<ol class="space-y-2">${requirements.map((req, index) => `
    <li class="flex items-start gap-2.5 rounded-xl border border-slate-100 bg-slate-50/60 px-3 py-2.5 transition-colors hover:border-primary/30 hover:bg-primary/5">
      <span class="shrink-0 mt-0.5 flex h-6 w-6 items-center justify-center rounded-full bg-primary/10 text-primary text-[11px] font-bold">${index + 1}</span>
      <div class="flex-1 min-w-0">
        <p class="text-sm text-slate-700 leading-relaxed">${esc(req.nama)}</p>
        ${req.mandatory ? `<span class="mt-1.5 inline-flex items-center gap-1 rounded-full bg-rose-50 text-rose-600 px-2 py-0.5 text-[10px] font-bold ring-1 ring-rose-600/15 uppercase tracking-wide">${icon('circle-check', '', 11)}Wajib</span>` : ''}
      </div>
    </li>`).join('')}</ol>`;
}

function renderDetail(data) {
  const requirementCount = (data.requirements || []).length;
  const requirementExtra = requirementCount
    ? `<span class="inline-flex items-center justify-center rounded-full bg-primary/10 text-primary px-2 py-0.5 text-[10px] font-bold normal-case tracking-normal">${requirementCount} dokumen</span>`
    : '';
  return `<div class="relative mb-10 rounded-2xl border border-slate-200 bg-white overflow-hidden lg:mb-4">
    ${detailHero(data)}
    <div class="px-5 sm:px-6 divide-y divide-slate-100">
      ${detailSection('map-pin', 'Lokasi Penempatan',
        `<p class="text-sm text-slate-700 leading-relaxed">${esc(data.lokasi_formasi || '-')}</p>`)}
      ${detailSection('graduation-cap', 'Kualifikasi Pendidikan',
        `<p class="text-sm text-slate-700 leading-relaxed">${esc(data.qualification_description || '-')}</p>`)}
      ${detailSection('file-text', 'Deskripsi Pekerjaan',
        `<p class="text-sm text-slate-700 leading-relaxed whitespace-pre-line">${esc(data.jobdesc || '-')}</p>`)}
      ${detailSection('list-checks', 'Persyaratan Administrasi', requirementsHtml(data.requirements), requirementExtra)}
    </div>
  </div>`;
}

async function openFormation(id) {
  state.selectedId = id;
  refreshActiveCards();

  $('detailPlaceholder').classList.add('hidden');
  $('detailContent').classList.remove('hidden');
  $('detailContent').innerHTML = `<div class="rounded-2xl border border-slate-200 bg-white p-10 text-center">
    ${icon('loader-circle', 'w-10 h-10 text-primary mx-auto mb-2 animate-spin')}
    <p class="text-base font-semibold text-slate-700">Memuat detail formasi...</p>
  </div>`;

  if (window.matchMedia('(max-width: 1023px)').matches) {
    $('mobileDetailContent').innerHTML = `<div class="rounded-2xl border border-slate-200 bg-white p-10 text-center">
      ${icon('loader-circle', 'w-10 h-10 text-primary mx-auto mb-2 animate-spin')}
      <p class="text-base font-semibold text-slate-700">Memuat detail formasi...</p>
    </div>`;
    $('mobileDetail').classList.remove('hidden');
    document.body.style.overflow = 'hidden';
  }

  try {
    let data = state.detailCache.get(id);
    if (!data) {
      data = await api({ action: 'detail', id });
      if (data.error) throw new Error(data.error);
      state.detailCache.set(id, data);
    }
    if (state.selectedId !== id) return;
    const html = renderDetail(data);
    $('detailContent').innerHTML = html;
    if (window.matchMedia('(max-width: 1023px)').matches) {
      $('mobileDetailContent').innerHTML = html;
    }
  } catch (error) {
    const html = `<div class="rounded-2xl border border-slate-200 bg-white p-10 text-center">
      ${icon('search', 'w-10 h-10 text-danger mx-auto mb-2')}
      <p class="text-base font-semibold text-slate-700">Gagal memuat detail</p>
      <p class="text-sm text-slate-400">${esc(error.message)}</p>
    </div>`;
    $('detailContent').innerHTML = html;
    $('mobileDetailContent').innerHTML = html;
  }
}

/* ------------------------------------------------------------------ */
/* Favorit                                                            */
/* ------------------------------------------------------------------ */

function toggleFavorite(id) {
  if (state.favorites[id]) {
    delete state.favorites[id];
  } else {
    const row = state.rows.find((item) => item.external_id === id) || {};
    state.favorites[id] = { row, note: '', saved_at: new Date().toISOString() };
  }
  saveFavorites();
  document.querySelectorAll(`[data-fav-id="${id}"]`).forEach((button) => {
    const saved = !!state.favorites[id];
    button.innerHTML = starIcon(saved);
    button.style.color = saved ? '#fbb92e' : '';
    button.title = saved ? 'Hapus dari favorit' : 'Simpan ke favorit';
  });
  if (state.view === 'favorites') renderFavorites();
}

function renderFavorites() {
  const items = Object.entries(state.favorites);
  $('favoriteList').innerHTML = items.length ? items.map(([id, item]) => `
    <div class="fav-item">
      <b>${esc(item.row.nama_jabatan || item.row.formation_name || '-')}</b> — ${esc(item.row.instansi || '-')}
      <div class="muted">${esc(item.row.lokasi_formasi || '-')}</div>
      <textarea data-id="${esc(id)}" placeholder="Catatan pribadi...">${esc(item.note || '')}</textarea>
      <div>
        <button class="link detail" data-id="${esc(id)}">Detail</button>
        <button class="link unfav" data-id="${esc(id)}">Hapus</button>
      </div>
    </div>`).join('') : '<p class="muted">Belum ada favorit. Klik ikon bintang pada detail formasi.</p>';

  $('favoriteList').querySelectorAll('textarea').forEach((area) =>
    area.addEventListener('input', (event) => {
      const key = event.target.dataset.id;
      if (state.favorites[key]) state.favorites[key].note = event.target.value;
      saveFavorites();
    }));
  $('favoriteList').querySelectorAll('.detail').forEach((button) =>
    button.addEventListener('click', () => openFavoriteDetail(button.dataset.id)));
  $('favoriteList').querySelectorAll('.unfav').forEach((button) =>
    button.addEventListener('click', () => {
      delete state.favorites[button.dataset.id];
      saveFavorites();
      renderFavorites();
    }));
}

async function openFavoriteDetail(id) {
  try {
    let data = state.detailCache.get(id);
    if (!data) {
      data = await api({ action: 'detail', id });
      if (data.error) throw new Error(data.error);
      state.detailCache.set(id, data);
    }
    $('modalBody').innerHTML = `<h2>${esc(data.nama_jabatan || data.formation_name || '-')}</h2>
      <p class="muted">${esc(data.instansi || '-')}</p>
      <dl class="detail-grid">
        <dt>Lokasi</dt><dd>${esc(data.lokasi_formasi || '-')}</dd>
        <dt>Jenis formasi</dt><dd>${esc(data.formation_type || '-')}</dd>
        <dt>Kebutuhan</dt><dd>${fmt(data.total_quota)}</dd>
        <dt>Usia</dt><dd>${esc(ageRange(data.usia_min, data.usia_max))}</dd>
        <dt>Estimasi gaji</dt><dd>${esc(moneyRange(data.penghasilan_min, data.penghasilan_max))}</dd>
        <dt>Kualifikasi</dt><dd>${esc(data.qualification_description || '-')}</dd>
        <dt>Deskripsi</dt><dd>${esc(data.jobdesc || '-')}</dd>
        <dt>Sumber</dt><dd><a class="link" href="${esc(data.source_url || 'https://sscasn.bkn.go.id/daftar-formasi/')}" target="_blank" rel="noopener">Buka di SSCASN ↗</a></dd>
      </dl>
      <h3>Persyaratan</h3>
      <ul>${(data.requirements || []).map((req) => `<li>${esc(req.nama)}</li>`).join('') || '-'}</ul>`;
    $('modal').classList.remove('hidden');
  } catch (error) {
    alert(error.message);
  }
}

/* ------------------------------------------------------------------ */
/* Statistik                                                          */
/* ------------------------------------------------------------------ */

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

/* ------------------------------------------------------------------ */
/* Navigasi & inisialisasi                                            */
/* ------------------------------------------------------------------ */

function setView(view) {
  state.view = view;
  document.querySelectorAll('.view').forEach((section) => section.classList.add('hidden'));
  $(`view-${view}`).classList.remove('hidden');
  document.querySelectorAll('.nav-link').forEach((link) =>
    link.classList.toggle('active', link.dataset.view === view));
  if (view === 'stats') loadStats();
  if (view === 'favorites') renderFavorites();
  window.scrollTo({ top: 0 });
}

async function loadMetaAndFilters() {
  api({ action: 'meta' }).then((meta) => {
    state.totalAll = meta.total_formations || 0;
    updateSummary();
  }).catch(() => {});

  try {
    const data = await api({ action: 'filters' });
    state.options.jabatan = data.jabatan || [];
    state.options.instansi = data.instansi || [];
    state.options.lokasi = data.lokasi || [];
    state.options.provinsi = data.provinsi || [];
    state.options.jenis = data.jenis_formasi || [];
    state.options.jenjang = data.jenjang || [];
    state.options.pendidikan = data.pendidikan || [];
    combos.forEach((combo) => {
      if (combo.open) renderCombo(combo, combo.input.value.trim());
    });
  } catch (error) {
    console.error('Gagal memuat opsi filter:', error);
  }
}

function bindEvents() {
  document.querySelectorAll('.nav-link').forEach((link) =>
    link.addEventListener('click', (event) => {
      event.preventDefault();
      setView(link.dataset.view);
    }));

  const brand = document.querySelector('.brand');
  brand.addEventListener('click', (event) => {
    event.preventDefault();
    setView('search');
  });

  $('btnSearch').addEventListener('click', () => runSearch(true));
  $('btnReset').addEventListener('click', () => resetFilters());

  const bindTextFilter = (id, key) => {
    const element = $(id);
    if (!element) return;
    element.addEventListener('input', () => {
      state.text = state.text || { q: '', jurusan: '', min_quota: '', max_quota: '' };
      state.text[key] = element.value;
      scheduleSearch();
    });
  };
  bindTextFilter('filter-q', 'q');
  bindTextFilter('filter-jurusan', 'jurusan');
  bindTextFilter('filter-min-quota', 'min_quota');
  bindTextFilter('filter-max-quota', 'max_quota');

  $('resultList').addEventListener('click', (event) => {
    const card = event.target.closest('.result-card');
    if (card) openFormation(card.dataset.id);
  });

  $('btnBackMobile').addEventListener('click', () => {
    state.selectedId = null;
    refreshActiveCards();
    resetDetail();
  });

  document.addEventListener('click', (event) => {
    const favButton = event.target.closest('[data-fav-id]');
    if (favButton) {
      event.preventDefault();
      toggleFavorite(favButton.dataset.favId);
    }
  });

  $('closeModal').addEventListener('click', () => $('modal').classList.add('hidden'));
  $('modal').addEventListener('click', (event) => {
    if (event.target === $('modal')) $('modal').classList.add('hidden');
  });

  window.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !$('mobileDetail').classList.contains('hidden')) {
      state.selectedId = null;
      refreshActiveCards();
      resetDetail();
    }
  });
}

function init() {
  setupComboboxes();
  bindEvents();
  saveFavorites();
  loadMetaAndFilters();
  runSearch(true);
}

init();

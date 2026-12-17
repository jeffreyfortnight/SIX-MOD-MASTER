/* Konchelga Radio Studio — dependency-free UI for the existing Python API.
 * When the API is unavailable, an explicitly labelled browser demo is used.
 * The demo never claims to transcode audio or install files into VODKA.
 */
(() => {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const AUDIO_RE = /\.(mp3|wav|flac|ogg|oga|opus|m4a|aac|wma|aiff|aif)$/i;
  const IMAGE_RE = /\.(png|jpe?g|webp|bmp|gif)$/i;
  const PALETTE = ['#c6f36b', '#ff6f91', '#69d7cf', '#e8b86d', '#a992e8', '#79aef2', '#e88764', '#a7b0a4'];
  const FORMATS = {
    ogg: 'Ogg Vorbis · 48 кГц · стерео. Работает с Custom Radio без дополнительного ffmpeg в игре.',
    opus: 'Ogg Opus · 48 кГц · стерео. Компактный формат музыкальных потоков игры; проверьте поддержку вашей версии Custom Radio.',
    mp3: 'MP3 · 48 кГц · стерео. Универсальный формат для внешних плееров; для Custom Radio рекомендуется OGG.'
  };
  const DEMO_KEY = 'konchelga.ui-demo.v4';
  const DEMO_DB = 'konchelga-ui-demo-files';
  const state = {
    stations: [], station: null, runtime: null, format: 'ogg', playingId: null,
    demo: false, initialized: false, initializing: false, uploadBusy: false,
    uploadCancel: false, currentXhr: null, building: false, installing: false,
    saveTimer: null, saveHideTimer: null, metaDirty: false, metaRevision: 0,
    savingMeta: false, stationQuery: '', trackQuery: '', dragTrackId: null,
    lastStation: localStorage.getItem('konchelga.lastStation') || null,
    playToken: 0, hydrated: false
  };
  const els = {};
  const objectUrls = new Map();
  const demoToneCache = new Map();
  const demoZipCache = new Map();
  let demoData = null;
  let modalResolve = null;
  let modalLastFocus = null;
  let colorTimer = null;

  // ------------------------------------------------------------------ helpers
  const esc = (value) => String(value == null ? '' : value)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  const icon = (name, cls = '') => `<svg${cls ? ` class="${cls}"` : ''} aria-hidden="true"><use href="#i-${name}"/></svg>`;
  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

  function fmtTime(seconds) {
    const value = Math.max(0, Math.round(Number(seconds) || 0));
    return `${Math.floor(value / 60)}:${String(value % 60).padStart(2, '0')}`;
  }
  function fmtLong(seconds) {
    const value = Math.max(0, Math.round(Number(seconds) || 0));
    const h = Math.floor(value / 3600);
    const m = Math.floor((value % 3600) / 60);
    const s = value % 60;
    return h ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}` : `${m}:${String(s).padStart(2, '0')}`;
  }
  function fmtSize(bytes) {
    let value = Number(bytes) || 0;
    if (value < 1024) return `${Math.round(value)} Б`;
    for (const unit of ['КБ', 'МБ', 'ГБ']) {
      value /= 1024;
      if (value < 1024 || unit === 'ГБ') return `${value.toFixed(value < 10 ? 1 : 0)} ${unit}`;
    }
    return '0 Б';
  }
  function fmtDate(iso) {
    if (!iso) return '';
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return iso;
    return date.toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  }
  function trackWord(count) {
    const n = Math.abs(Number(count) || 0) % 100;
    const n1 = n % 10;
    if (n > 10 && n < 20) return 'треков';
    if (n1 === 1) return 'трек';
    if (n1 > 1 && n1 < 5) return 'трека';
    return 'треков';
  }
  function safeName(name) {
    return String(name || 'Station').replace(/[<>:"/\\|?*\x00-\x1f]/g, ' ').replace(/\s+/g, ' ').trim().replace(/[. ]+$/g, '').slice(0, 64).trim() || 'Station';
  }
  function safeFileName(name) {
    return safeName(name).slice(0, 110) || 'file';
  }
  function slugify(name) {
    const map = { а:'a',б:'b',в:'v',г:'g',д:'d',е:'e',ё:'yo',ж:'zh',з:'z',и:'i',й:'y',к:'k',л:'l',м:'m',н:'n',о:'o',п:'p',р:'r',с:'s',т:'t',у:'u',ф:'f',х:'kh',ц:'ts',ч:'ch',ш:'sh',щ:'sch',ъ:'',ы:'y',ь:'',э:'e',ю:'yu',я:'ya' };
    const slug = String(name || '').toLowerCase().split('').map((c) => map[c] ?? c).join('').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40).replace(/-+$/g, '');
    return slug || 'station';
  }
  function totalSize(station) {
    return (station?.tracks || []).reduce((sum, track) => sum + (Number(track.size) || 0), 0);
  }
  function isInstalled() {
    return !!(state.station && state.runtime && (state.runtime.installed || []).includes(state.station.station_dir_name));
  }
  function buildIsCurrent() {
    return !!(state.station && state.station.last_build);
  }
  function toast(message, type = '', duration = 4000) {
    if (!els.toasts) return;
    const node = document.createElement('div');
    node.className = `toast ${type}`;
    node.textContent = message;
    while (els.toasts.children.length >= 3) els.toasts.firstElementChild.remove();
    els.toasts.appendChild(node);
    window.setTimeout(() => {
      node.classList.add('leaving');
      window.setTimeout(() => node.remove(), 220);
    }, duration);
  }
  function setSaveState(kind) {
    clearTimeout(state.saveHideTimer);
    const node = els.saveState;
    if (!node) return;
    node.className = 'save-state';
    if (kind === 'saving') { node.textContent = 'Сохранение…'; node.classList.add('saving'); return; }
    if (kind === 'saved') {
      node.textContent = 'Все изменения сохранены'; node.classList.add('saved');
      state.saveHideTimer = window.setTimeout(() => { node.textContent = ''; node.className = 'save-state'; }, 2200);
      return;
    }
    if (kind === 'error') { node.textContent = 'Не сохранено'; node.classList.add('error'); return; }
    node.textContent = '';
  }

  // ------------------------------------------------------------------ HTTP API
  async function apiReal(path, { method = 'GET', json } = {}) {
    const options = { method, headers: {} };
    if (json !== undefined) {
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(json);
    }
    let response;
    try { response = await fetch(path, options); }
    catch (error) { throw new Error('Нет связи со студией. Проверьте, запущен ли Python-сервер.'); }
    let data = null;
    try { data = await response.json(); }
    catch (error) { throw new Error(`Сервер вернул не JSON (${response.status}). Python API недоступен.`); }
    if (!response.ok || data?.ok === false) throw new Error(data?.error || `Ошибка запроса (${response.status})`);
    return data;
  }
  async function api(path, options = {}) {
    return state.demo ? demoApi(path, options) : apiReal(path, options);
  }
  function uploadReal(url, file, onProgress) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      state.currentXhr = xhr;
      xhr.open('POST', url);
      xhr.setRequestHeader('Content-Type', 'application/octet-stream');
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable && onProgress) onProgress(event.loaded / event.total);
      };
      xhr.onload = () => {
        state.currentXhr = null;
        let data = null;
        try { data = JSON.parse(xhr.responseText); } catch (error) { /* handled below */ }
        if (xhr.status >= 200 && xhr.status < 300 && data?.ok) resolve(data);
        else reject(new Error(data?.error || `Ошибка загрузки (${xhr.status})`));
      };
      xhr.onerror = () => { state.currentXhr = null; reject(new Error('Сеть недоступна')); };
      xhr.onabort = () => { state.currentXhr = null; const error = new Error('Загрузка остановлена'); error.name = 'AbortError'; reject(error); };
      xhr.send(file);
    });
  }

  // ------------------------------------------------------------------ browser demo storage
  function demoArt(name, color, variant = 0) {
    const initial = esc(String(name || 'K').trim().charAt(0).toUpperCase());
    const shapes = [
      '<circle cx="390" cy="110" r="180" fill="none" stroke="COLOR" stroke-opacity=".34" stroke-width="2"/><circle cx="390" cy="110" r="125" fill="none" stroke="COLOR" stroke-opacity=".2" stroke-width="2"/><path d="M0 390 512 190v122L0 512Z" fill="COLOR" fill-opacity=".9"/>',
      '<path d="M-40 100h592M-40 170h592M-40 240h592" stroke="COLOR" stroke-opacity=".22" stroke-width="22"/><rect x="310" y="-40" width="110" height="590" rx="55" transform="rotate(35 310 -40)" fill="COLOR" fill-opacity=".8"/>',
      '<circle cx="90" cy="420" r="250" fill="COLOR" fill-opacity=".8"/><circle cx="400" cy="95" r="150" fill="none" stroke="COLOR" stroke-opacity=".3" stroke-width="55"/>'
    ];
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" fill="#141714"/><g>${shapes[variant % shapes.length].replaceAll('COLOR', color)}</g><text x="42" y="90" fill="#f2f4ed" font-family="Arial,sans-serif" font-size="58" font-weight="700">${initial}</text><text x="44" y="120" fill="#f2f4ed" fill-opacity=".6" font-family="monospace" font-size="13" letter-spacing="4">KONCHELGA RADIO</text></svg>`;
    return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  }
  function demoTrack(stationIndex, index, title, artist, duration) {
    const id = `demo-${stationIndex}-${index}`;
    return {
      id, file: `audio/${id}.wav`, original_name: `${artist} - ${title}.wav`, title, artist,
      duration, size: Math.round(duration * 22050 * 2 + 44), codec: 'demo-synth', demoTone: true,
      added: new Date(Date.UTC(2026, 0, 10 + index)).toISOString()
    };
  }
  function seedDemo() {
    const definitions = [
      {
        slug: 'konchelga-fm', name: 'Konchelga FM', tagline: 'Ночной эфир без лишнего шума', genre: 'Synthwave', color: '#c6f36b',
        description: 'Синтвейв для поздней дороги: аналоговые басlines, приглушённые drums и никаких резких переходов между треками.',
        tracks: [
          ['Neon After Rain', 'Luma Field', 24], ['Vice City, 02:13', 'Kira Voss', 26],
          ['Palm Static', 'Motorik Club', 22], ['No Sleep on US-1', 'Sable', 28],
          ['Last Boat Home', 'Mirage Youth', 24], ['Signal Fades', 'North Arc', 20]
        ]
      },
      {
        slug: 'south-coast-88', name: 'South Coast 88', tagline: 'Тёплый прибой, холодные машины', genre: 'Electronic', color: '#69d7cf',
        description: 'Мелодичная электроника и slow house для побережья. Демонстрационная станция с четырьмя короткими синтезированными фрагментами.',
        tracks: [
          ['Causeway', 'Aero Motel', 23], ['Marina Lights', 'Sundial', 25],
          ['Soft Focus', 'Low Tide', 21], ['Afterhours Ferry', 'Coastline Unit', 27]
        ]
      },
      {
        slug: 'tikhiy-chas', name: 'Тихий час', tagline: 'Медленные треки для свободного вечера', genre: 'Lo-fi', color: '#a992e8',
        description: 'Спокойный lo-fi и ambient без диктора. Подходит как фон для исследования города и длинных поездок.',
        tracks: [
          ['Комната 4Б', 'Мира Левина', 24], ['Пыль на проекторе', 'September Tape', 22],
          ['Двор после дождя', 'Serein', 26], ['Поздний трамвай', 'Никита Морск', 25]
        ]
      }
    ];
    return {
      version: 4,
      stations: definitions.map((definition, stationIndex) => ({
        format: 'konchelga-radio/1', slug: definition.slug, name: definition.name,
        tagline: definition.tagline, description: definition.description, genre: definition.genre,
        color: definition.color, icon: 'generated.svg', icon_version: 1,
        demo_icon: demoArt(definition.name, definition.color, stationIndex),
        tracks: definition.tracks.map((track, index) => demoTrack(stationIndex, index, ...track)),
        created: '2026-01-10T20:00:00+00:00', updated: '2026-01-10T20:00:00+00:00', last_build: null
      }))
    };
  }
  function saveDemo() {
    if (!state.demo || !demoData) return;
    try { localStorage.setItem(DEMO_KEY, JSON.stringify(demoData, (key, value) => key === '_iconUrl' ? undefined : value)); }
    catch (error) { /* IndexedDB still holds media; storage quota should not break editing. */ }
  }
  function loadDemo() {
    try {
      const parsed = JSON.parse(localStorage.getItem(DEMO_KEY) || 'null');
      if (parsed?.version === 4 && Array.isArray(parsed.stations)) return parsed;
    } catch (error) { /* reseed damaged demo data */ }
    const seeded = seedDemo();
    try { localStorage.setItem(DEMO_KEY, JSON.stringify(seeded)); } catch (error) { /* private mode */ }
    return seeded;
  }
  function demoPublic(raw) {
    const tracks = raw.tracks || [];
    return {
      ...raw, tracks,
      icon_url: raw._iconUrl || (raw.icon ? raw.demo_icon || null : null),
      track_count: tracks.length,
      total_duration: Math.round(tracks.reduce((sum, track) => sum + (Number(track.duration) || 0), 0) * 100) / 100,
      station_dir_name: safeName(raw.name || raw.slug)
    };
  }
  function demoSummary(raw) {
    const pub = demoPublic(raw);
    return {
      slug: pub.slug, name: pub.name, tagline: pub.tagline, color: pub.color,
      icon_url: pub.icon_url, track_count: pub.track_count, total_duration: pub.total_duration,
      updated: pub.updated, last_build: pub.last_build
    };
  }
  function demoRaw(slug) {
    const raw = demoData?.stations.find((station) => station.slug === slug);
    if (!raw) throw new Error('Станция не найдена');
    return raw;
  }
  function demoTouch(raw, invalidate = true) {
    raw.updated = new Date().toISOString();
    if (invalidate) raw.last_build = null;
    demoZipCache.delete(raw.slug);
    saveDemo();
  }
  function demoRuntime() {
    return {
      vodka_found: false, vodka_dir: null, custom_radios_dir: null, custom_radios_exists: false,
      installed: [], runtime_present: false, demo: true,
      runtime_note: 'Браузерное демо не имеет доступа к файловой системе VODKA. Для сборки OGG и установки запустите studio/run.py.'
    };
  }
  function demoCreate(name) {
    const base = slugify(name);
    let slug = base;
    let n = 2;
    while (demoData.stations.some((station) => station.slug === slug)) slug = `${base}-${n++}`;
    const now = new Date().toISOString();
    const raw = {
      format: 'konchelga-radio/1', slug, name: name.trim(), tagline: '', description: '', genre: '',
      color: PALETTE[0], icon: 'generated.svg', icon_version: 1, demo_icon: demoArt(name, PALETTE[0], demoData.stations.length),
      tracks: [], created: now, updated: now, last_build: null
    };
    demoData.stations.push(raw); saveDemo();
    return raw;
  }

  let blobDbPromise = null;
  const memoryBlobs = new Map();
  function getBlobDb() {
    if (blobDbPromise) return blobDbPromise;
    blobDbPromise = new Promise((resolve) => {
      if (!('indexedDB' in window)) return resolve(null);
      const request = indexedDB.open(DEMO_DB, 1);
      request.onupgradeneeded = () => request.result.createObjectStore('blobs');
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => resolve(null);
    });
    return blobDbPromise;
  }
  async function putBlob(key, blob) {
    memoryBlobs.set(key, blob);
    const db = await getBlobDb();
    if (!db) return;
    await new Promise((resolve) => {
      const tx = db.transaction('blobs', 'readwrite');
      tx.objectStore('blobs').put(blob, key);
      tx.oncomplete = tx.onerror = tx.onabort = () => resolve();
    });
  }
  async function getBlob(key) {
    if (memoryBlobs.has(key)) return memoryBlobs.get(key);
    const db = await getBlobDb();
    if (!db) return null;
    return new Promise((resolve) => {
      const request = db.transaction('blobs', 'readonly').objectStore('blobs').get(key);
      request.onsuccess = () => { const blob = request.result || null; if (blob) memoryBlobs.set(key, blob); resolve(blob); };
      request.onerror = () => resolve(null);
    });
  }
  async function deleteBlob(key) {
    memoryBlobs.delete(key);
    const db = await getBlobDb();
    if (!db) return;
    await new Promise((resolve) => {
      const tx = db.transaction('blobs', 'readwrite'); tx.objectStore('blobs').delete(key);
      tx.oncomplete = tx.onerror = tx.onabort = () => resolve();
    });
  }
  function rememberObjectUrl(key, blob) {
    if (objectUrls.has(key)) URL.revokeObjectURL(objectUrls.get(key));
    const url = URL.createObjectURL(blob);
    objectUrls.set(key, url);
    return url;
  }
  async function hydrateDemoIcons() {
    for (const raw of demoData.stations) {
      if (!raw.icon_key) continue;
      const blob = await getBlob(raw.icon_key);
      if (blob) raw._iconUrl = rememberObjectUrl(raw.icon_key, blob);
      else { raw.icon = null; raw.icon_key = null; }
    }
    state.hydrated = true;
  }

  // ------------------------------------------------------------------ real ZIP for the labelled demo export
  const crcTable = (() => {
    const table = new Uint32Array(256);
    for (let n = 0; n < 256; n++) {
      let c = n;
      for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
      table[n] = c >>> 0;
    }
    return table;
  })();
  function crc32(bytes) {
    let crc = 0xffffffff;
    for (let i = 0; i < bytes.length; i++) crc = crcTable[(crc ^ bytes[i]) & 0xff] ^ (crc >>> 8);
    return (crc ^ 0xffffffff) >>> 0;
  }
  function write16(view, offset, value) { view.setUint16(offset, value, true); }
  function write32(view, offset, value) { view.setUint32(offset, value >>> 0, true); }
  function dosDateTime(date) {
    const time = ((date.getHours() & 31) << 11) | ((date.getMinutes() & 63) << 5) | ((date.getSeconds() / 2) & 31);
    const day = (((date.getFullYear() - 1980) & 127) << 9) | (((date.getMonth() + 1) & 15) << 5) | (date.getDate() & 31);
    return { time, day };
  }
  async function makeZip(files) {
    const encoder = new TextEncoder();
    const chunks = [];
    const central = [];
    let offset = 0;
    const stamp = dosDateTime(new Date());
    for (const file of files) {
      const name = encoder.encode(file.name);
      const data = new Uint8Array(await file.blob.arrayBuffer());
      const crc = crc32(data);
      const local = new Uint8Array(30 + name.length);
      const lv = new DataView(local.buffer);
      write32(lv, 0, 0x04034b50); write16(lv, 4, 20); write16(lv, 6, 0x0800);
      write16(lv, 8, 0); write16(lv, 10, stamp.time); write16(lv, 12, stamp.day);
      write32(lv, 14, crc); write32(lv, 18, data.length); write32(lv, 22, data.length);
      write16(lv, 26, name.length); write16(lv, 28, 0); local.set(name, 30);
      chunks.push(local, data);
      const entry = new Uint8Array(46 + name.length);
      const cv = new DataView(entry.buffer);
      write32(cv, 0, 0x02014b50); write16(cv, 4, 20); write16(cv, 6, 20); write16(cv, 8, 0x0800);
      write16(cv, 10, 0); write16(cv, 12, stamp.time); write16(cv, 14, stamp.day);
      write32(cv, 16, crc); write32(cv, 20, data.length); write32(cv, 24, data.length);
      write16(cv, 28, name.length); write16(cv, 30, 0); write16(cv, 32, 0); write16(cv, 34, 0);
      write16(cv, 36, 0); write32(cv, 38, 0); write32(cv, 42, offset); entry.set(name, 46);
      central.push(entry);
      offset += local.length + data.length;
    }
    const centralSize = central.reduce((sum, entry) => sum + entry.length, 0);
    const end = new Uint8Array(22);
    const ev = new DataView(end.buffer);
    write32(ev, 0, 0x06054b50); write16(ev, 4, 0); write16(ev, 6, 0);
    write16(ev, 8, files.length); write16(ev, 10, files.length);
    write32(ev, 12, centralSize); write32(ev, 16, offset); write16(ev, 20, 0);
    return new Blob([...chunks, ...central, end], { type: 'application/zip' });
  }
  function dataUrlBlob(dataUrl) {
    const [head, body] = String(dataUrl).split(',');
    const mime = /data:([^;]+)/.exec(head)?.[1] || 'application/octet-stream';
    if (/;base64/i.test(head)) {
      const binary = atob(body || '');
      const bytes = new Uint8Array(binary.length);
      for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
      return new Blob([bytes], { type: mime });
    }
    return new Blob([decodeURIComponent(body || '')], { type: mime });
  }

  // Short, genuinely playable synthesized demo excerpts. No external audio or fake progress.
  function makeToneWav(track, stationIndex = 0) {
    if (demoToneCache.has(track.id)) return demoToneCache.get(track.id);
    const sampleRate = 22050;
    const frames = Math.round((Number(track.duration) || 20) * sampleRate);
    const buffer = new ArrayBuffer(44 + frames * 2);
    const view = new DataView(buffer);
    const writeText = (offset, text) => { for (let i = 0; i < text.length; i++) view.setUint8(offset + i, text.charCodeAt(i)); };
    writeText(0, 'RIFF'); write32(view, 4, 36 + frames * 2); writeText(8, 'WAVE'); writeText(12, 'fmt ');
    write32(view, 16, 16); write16(view, 20, 1); write16(view, 22, 1); write32(view, 24, sampleRate);
    write32(view, 28, sampleRate * 2); write16(view, 32, 2); write16(view, 34, 16);
    writeText(36, 'data'); write32(view, 40, frames * 2);
    let seed = Array.from(track.id).reduce((sum, char) => (sum * 31 + char.charCodeAt(0)) >>> 0, 7);
    const roots = [[110, 130.81, 98, 146.83], [123.47, 146.83, 110, 164.81], [98, 123.47, 130.81, 110]][stationIndex % 3];
    const bpm = 86 + (seed % 34);
    for (let i = 0; i < frames; i++) {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      const noise = (seed / 4294967296) * 2 - 1;
      const t = i / sampleRate;
      const beat = t * bpm / 60;
      const beatPhase = beat % 1;
      const chord = roots[Math.floor(beat / 8) % roots.length];
      const step = Math.floor(beat * 2) % 8;
      const arpFreq = chord * [2, 2.5, 3, 4, 3, 2.5, 2, 1.5][step];
      const arpEnv = Math.exp(-((beat * 2) % 1) * 4.5);
      const bassEnv = Math.exp(-beatPhase * 2.2);
      const kickEnv = Math.exp(-beatPhase * 18);
      const kick = Math.sin(2 * Math.PI * (48 + 65 * Math.exp(-beatPhase * 18)) * t) * kickEnv * 0.22;
      const bass = Math.sin(2 * Math.PI * chord * 0.5 * t) * bassEnv * 0.14;
      const pad = (Math.sin(2 * Math.PI * chord * t) + Math.sin(2 * Math.PI * chord * 1.5 * t) * 0.45) * 0.055;
      const arp = Math.sin(2 * Math.PI * arpFreq * t) * arpEnv * (stationIndex === 2 ? 0.045 : 0.075);
      const hat = noise * Math.exp(-((beat * 2 + 0.5) % 1) * 22) * (stationIndex === 2 ? 0.012 : 0.026);
      const fade = Math.min(1, t * 2, Math.max(0, (track.duration - t) * 2));
      const sample = clamp((kick + bass + pad + arp + hat) * fade, -0.95, 0.95);
      view.setInt16(44 + i * 2, Math.round(sample * 32767), true);
    }
    const blob = new Blob([buffer], { type: 'audio/wav' });
    demoToneCache.set(track.id, blob);
    return blob;
  }
  async function demoTrackBlob(raw, track) {
    if (track.demoTone) return makeToneWav(track, Math.max(0, demoData.stations.indexOf(raw)));
    const blob = await getBlob(`audio:${raw.slug}:${track.id}`);
    if (!blob) throw new Error(`Локальный файл «${track.original_name}» не найден. Добавьте трек заново.`);
    return blob;
  }
  async function demoTrackUrl(raw, track) {
    const key = `audio:${raw.slug}:${track.id}`;
    if (objectUrls.has(key)) return objectUrls.get(key);
    return rememberObjectUrl(key, await demoTrackBlob(raw, track));
  }

  async function buildDemoPackage(slug) {
    const raw = demoRaw(slug);
    if (!raw.tracks.length) throw new Error('В станции пока нет треков — добавьте музыку перед сборкой');
    const files = [];
    const manifestTracks = [];
    const m3u = ['#EXTM3U'];
    const warnings = ['Демо ZIP содержит исходное аудио без конвертации. Для игрового OGG-пакета используйте Python-студию.'];
    for (let i = 0; i < raw.tracks.length; i++) {
      const track = raw.tracks[i];
      const blob = await demoTrackBlob(raw, track);
      const ext = track.demoTone ? '.wav' : (track.original_name.match(/\.[^.]+$/)?.[0] || '.audio');
      const label = `${String(i + 1).padStart(2, '0')} - ${track.artist ? `${track.artist} - ` : ''}${track.title || 'Без названия'}`;
      const filename = `audio/${safeFileName(label)}${ext}`;
      files.push({ name: filename, blob });
      manifestTracks.push({ index: i + 1, title: track.title, artist: track.artist, duration: track.duration, file: filename });
      m3u.push(`#EXTINF:${Math.round(track.duration || 0)},${track.artist ? `${track.artist} - ` : ''}${track.title}`, filename);
      if (!track.artist) warnings.push(`Трек «${track.title}» без исполнителя.`);
    }
    let iconIncluded = false;
    if (raw.icon_key) {
      const iconBlob = await getBlob(raw.icon_key);
      if (iconBlob) { files.push({ name: 'icon.png', blob: iconBlob }); iconIncluded = true; }
    } else if (raw.demo_icon) {
      files.push({ name: 'icon.svg', blob: dataUrlBlob(raw.demo_icon) }); iconIncluded = true;
    }
    if (!iconIncluded) warnings.push('У станции нет обложки.');
    const manifest = {
      format: 'konchelga-radio/1', demo_export: true, transcoded: false, built_at: new Date().toISOString(),
      station: { slug: raw.slug, name: raw.name, tagline: raw.tagline, description: raw.description, genre: raw.genre, color: raw.color },
      tracks: manifestTracks, playlist: 'playlist.m3u8',
      note: 'Browser demo export. Source audio only; run the Python studio for OGG/OPUS/MP3 transcoding and bbc-custom-radio layout.'
    };
    const readme = [
      `KONCHELGA RADIO — ДЕМО-ЭКСПОРТ: ${raw.name}`, '',
      'Этот ZIP создан браузерным предпросмотром интерфейса.',
      'Аудио НЕ конвертировалось. Это не игровой пакет Custom Radio.', '',
      'Для игровой сборки запустите mods/konchelga radio/studio/run.py,',
      'выберите OGG и нажмите «Собрать пакет».', '',
      `Треков: ${raw.tracks.length}`, `Длительность: ${fmtLong(raw.tracks.reduce((s, t) => s + t.duration, 0))}`
    ].join('\r\n');
    const textBlob = (text) => new Blob([text], { type: 'text/plain;charset=utf-8' });
    files.push({ name: 'konchelga-radio.json', blob: textBlob(JSON.stringify(manifest, null, 2)) });
    files.push({ name: 'playlist.m3u8', blob: textBlob(m3u.join('\n') + '\n') });
    files.push({ name: 'README.txt', blob: textBlob(readme) });
    const zip = await makeZip(files);
    demoZipCache.set(slug, zip);
    const info = {
      at: manifest.built_at, format: 'source', demo: true, tracks: raw.tracks.length,
      duration: raw.tracks.reduce((sum, track) => sum + (Number(track.duration) || 0), 0),
      size_bytes: zip.size, dir: 'browser-demo', zip_name: `${slug}.demo-source.zip`,
      bbc_dir: null, station_dir_name: safeName(raw.name), warnings
    };
    raw.last_build = info;
    raw.updated = new Date().toISOString();
    saveDemo();
    return { ok: true, station: demoPublic(raw), build: info };
  }
  async function downloadDemo() {
    const st = state.station;
    if (!st) return;
    try {
      if (!demoZipCache.has(st.slug)) {
        const result = await buildDemoPackage(st.slug);
        state.station = result.station;
        await refreshStateQuiet(); renderEditor();
      }
      const blob = demoZipCache.get(st.slug);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url; link.download = st.last_build?.zip_name || `${st.slug}.demo-source.zip`;
      document.body.appendChild(link); link.click(); link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 2000);
      toast('Демо ZIP с исходниками скачан', 'ok');
    } catch (error) { toast(error.message, 'error', 6000); }
  }

  // ------------------------------------------------------------------ demo API
  async function demoApi(path, { method = 'GET', json } = {}) {
    const url = new URL(path, window.location.origin);
    const parts = url.pathname.split('/').filter(Boolean).map(decodeURIComponent);
    if (method === 'GET' && path === '/api/state') return { ok: true, stations: demoData.stations.map(demoSummary), runtime: demoRuntime(), demo: true };
    if (method === 'POST' && path === '/api/stations') {
      const name = String(json?.name || '').trim();
      if (!name) throw new Error('Укажите название станции');
      if (name.length > 48) throw new Error('Название слишком длинное');
      return { ok: true, station: demoPublic(demoCreate(name)) };
    }
    if (parts[0] === 'api' && parts[1] === 'open-folder') throw new Error('Открытие системных папок доступно только в Python-студии.');
    if (parts[0] !== 'api' || parts[1] !== 'stations' || !parts[2]) throw new Error('Операция недоступна в демо');
    const raw = demoRaw(parts[2]);
    if (parts.length === 3) {
      if (method === 'GET') return { ok: true, station: demoPublic(raw) };
      if (method === 'PATCH') {
        for (const field of ['name', 'tagline', 'description', 'genre', 'color']) if (field in (json || {})) raw[field] = String(json[field] ?? '').trim();
        if (!raw.name) throw new Error('Название станции не может быть пустым');
        demoTouch(raw); return { ok: true, station: demoPublic(raw) };
      }
      if (method === 'DELETE') {
        stopPlayback();
        for (const track of raw.tracks) await deleteBlob(`audio:${raw.slug}:${track.id}`);
        if (raw.icon_key) await deleteBlob(raw.icon_key);
        demoData.stations = demoData.stations.filter((station) => station.slug !== raw.slug);
        demoZipCache.delete(raw.slug); saveDemo(); return { ok: true };
      }
    }
    if (parts[3] === 'order' && method === 'POST') {
      const byId = new Map(raw.tracks.map((track) => [track.id, track]));
      if (!Array.isArray(json?.ids) || json.ids.length !== raw.tracks.length || json.ids.some((id) => !byId.has(id))) throw new Error('Некорректный порядок треков');
      raw.tracks = json.ids.map((id) => byId.get(id)); demoTouch(raw);
      return { ok: true, station: demoPublic(raw) };
    }
    if (parts[3] === 'tracks' && parts[4]) {
      const index = raw.tracks.findIndex((track) => track.id === parts[4]);
      if (index < 0) throw new Error('Трек не найден');
      if (method === 'PATCH') {
        if ('title' in json) raw.tracks[index].title = String(json.title || '').trim() || 'Без названия';
        if ('artist' in json) raw.tracks[index].artist = String(json.artist || '').trim();
        demoTouch(raw); return { ok: true, track: raw.tracks[index], station: demoPublic(raw) };
      }
      if (method === 'DELETE') {
        const [removed] = raw.tracks.splice(index, 1);
        await deleteBlob(`audio:${raw.slug}:${removed.id}`); demoTouch(raw);
        return { ok: true, station: demoPublic(raw) };
      }
    }
    if (parts[3] === 'icon' && method === 'DELETE') {
      if (raw.icon_key) await deleteBlob(raw.icon_key);
      if (raw._iconUrl) URL.revokeObjectURL(raw._iconUrl);
      raw.icon = null; raw.icon_key = null; raw._iconUrl = null; raw.demo_icon = null;
      raw.icon_version = Date.now(); demoTouch(raw); return { ok: true, station: demoPublic(raw) };
    }
    if (parts[3] === 'build' && method === 'POST') return buildDemoPackage(raw.slug);
    if (parts[3] === 'install' && method === 'POST') throw new Error('Установка в VODKA доступна только в Python-студии. Браузерное демо не изменяет файлы игры.');
    if (parts[3] === 'uninstall' && method === 'POST') throw new Error('В демо нет установленных файлов игры.');
    throw new Error('Операция недоступна в демо');
  }
  function probeAudio(file) {
    return new Promise((resolve) => {
      const url = URL.createObjectURL(file);
      const audio = document.createElement('audio');
      audio.preload = 'metadata';
      const finish = (duration) => { URL.revokeObjectURL(url); audio.removeAttribute('src'); resolve(Number.isFinite(duration) ? duration : 0); };
      audio.onloadedmetadata = () => finish(audio.duration);
      audio.onerror = () => finish(0);
      audio.src = url;
      window.setTimeout(() => finish(0), 12000);
    });
  }
  async function demoUploadTrack(file) {
    const raw = demoRaw(state.station.slug);
    const id = `t${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`;
    const duration = await probeAudio(file);
    if (!duration) throw new Error('Браузер не смог декодировать аудио. Файл не добавлен; этот формат можно обработать в Python-студии через ffprobe.');
    if (state.uploadCancel) { const error = new Error('Добавление остановлено'); error.name = 'AbortError'; throw error; }
    await putBlob(`audio:${raw.slug}:${id}`, file);
    const clean = file.name.replace(/\.[^.]+$/, '').replace(/_/g, ' ').trim();
    const separator = clean.split(/\s+-\s+/);
    const track = {
      id, file: `audio/${id}-${safeFileName(file.name)}`, original_name: file.name,
      title: separator.length > 1 ? separator.slice(1).join(' - ') : clean || 'Без названия',
      artist: separator.length > 1 ? separator[0] : '', duration,
      size: file.size, codec: file.name.split('.').pop().toLowerCase(), added: new Date().toISOString(), demoTone: false
    };
    raw.tracks.push(track); demoTouch(raw);
    return { ok: true, station: demoPublic(raw), track };
  }
  function resizeIcon(file) {
    return new Promise((resolve, reject) => {
      const url = URL.createObjectURL(file);
      const image = new Image();
      image.onload = () => {
        const canvas = document.createElement('canvas'); canvas.width = canvas.height = 512;
        const context = canvas.getContext('2d'); context.clearRect(0, 0, 512, 512);
        const scale = Math.min(512 / image.naturalWidth, 512 / image.naturalHeight);
        const width = image.naturalWidth * scale, height = image.naturalHeight * scale;
        context.drawImage(image, (512 - width) / 2, (512 - height) / 2, width, height);
        canvas.toBlob((blob) => { URL.revokeObjectURL(url); blob ? resolve(blob) : reject(new Error('Не удалось обработать изображение')); }, 'image/png');
      };
      image.onerror = () => { URL.revokeObjectURL(url); reject(new Error('Не удалось прочитать изображение')); };
      image.src = url;
    });
  }
  async function demoUploadIcon(file) {
    const raw = demoRaw(state.station.slug);
    const blob = await resizeIcon(file);
    if (raw.icon_key) await deleteBlob(raw.icon_key);
    const key = `icon:${raw.slug}`;
    await putBlob(key, blob);
    raw.icon = 'icon.png'; raw.icon_key = key; raw.icon_version = Date.now();
    raw._iconUrl = rememberObjectUrl(key, blob); demoTouch(raw);
    return { ok: true, station: demoPublic(raw) };
  }

  // ------------------------------------------------------------------ modal
  function showModal({ title, html = '', input = false, value = '', placeholder = '', label = 'Название', hint = '', okText = 'Продолжить', cancelText = 'Отмена', hideCancel = false, danger = false, wide = false }) {
    if (modalResolve) closeModal(null);
    modalLastFocus = document.activeElement;
    els.modalTitle.textContent = title;
    els.modalText.innerHTML = html;
    els.modalInputWrap.classList.toggle('hidden', !input);
    els.modalInputLabel.textContent = label;
    els.modalInputHint.textContent = hint;
    els.modalInput.value = value;
    els.modalInput.placeholder = placeholder;
    els.modalOk.textContent = okText;
    els.modalOk.classList.toggle('btn-danger-solid', !!danger);
    els.modalOk.classList.toggle('btn-primary', !danger);
    els.modalCancel.textContent = cancelText;
    els.modalCancel.classList.toggle('hidden', !!hideCancel);
    $('.modal', els.modal).style.width = wide ? 'min(560px, 100%)' : '';
    els.modal.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    window.setTimeout(() => {
      if (input) { els.modalInput.focus(); els.modalInput.select(); }
      else els.modalOk.focus();
    }, 30);
    return new Promise((resolve) => { modalResolve = resolve; });
  }
  function closeModal(result) {
    if (els.modal.classList.contains('hidden')) return;
    els.modal.classList.add('hidden');
    document.body.style.overflow = '';
    const resolve = modalResolve; modalResolve = null;
    if (resolve) resolve(result);
    if (modalLastFocus?.isConnected) modalLastFocus.focus();
  }
  function modalOk() {
    if (!els.modalInputWrap.classList.contains('hidden')) {
      const value = els.modalInput.value.trim();
      if (!value) { els.modalInput.focus(); return; }
      closeModal(value);
    } else closeModal(true);
  }
  function showEnvironment() {
    const r = state.runtime;
    if (state.demo) {
      showModal({
        title: 'Браузерный предпросмотр', wide: true, okText: 'Понятно', hideCancel: true,
        html: `<p>Интерфейс работает в локальном демо-режиме. Изменения, аудио и обложки сохраняются в этом браузере.</p><div class="environment-list"><div class="environment-row warn"><span>${icon('check')}Метаданные и плейлист</span><p>Работают и сохраняются локально.</p></div><div class="environment-row warn"><span>${icon('download')}ZIP-экспорт</span><p>Создаётся настоящий ZIP с исходным аудио, манифестом и плейлистом, но без конвертации.</p></div><div class="environment-row off"><span>${icon('game')}VODKA и Custom Radio</span><p>Недоступны браузеру. Установка в игру не имитируется.</p></div></div><p>Для игровой сборки запустите <code>mods/konchelga radio/studio/run.py</code>. При доступном Python API демо отключается автоматически.</p>`
      });
      return;
    }
    const rows = [
      { ok: !!r?.vodka_found, title: r?.vodka_found ? 'VODKA найдена' : 'VODKA не найдена', path: r?.vodka_dir || 'C:\\unreal_project\\VODKA', note: r?.vodka_found ? 'Установка файлов доступна.' : 'Задайте KONCHELGA_VODKA_DIR и перезапустите студию.' },
      { ok: !!r?.runtime_present, title: r?.runtime_present ? 'Custom Radio обнаружен' : 'Custom Radio не обнаружен', path: r?.custom_radios_dir || 'custom-radios/', note: 'Сторонний рантайм bbc-mods добавляет станции в радиоколесо.' },
      { ok: (r?.installed || []).length < 32, title: `Установлено станций: ${(r?.installed || []).length} / 32`, path: '', note: '32 — ограничение стороннего Custom Radio, а не этой студии.' }
    ];
    showModal({
      title: 'Окружение и пути', wide: true, okText: 'Проверить снова',
      html: `<p>Статус берётся напрямую из Python API. Файлы игры студия не изменяет до нажатия «Установить в игру».</p><div class="environment-list">${rows.map((row) => `<div class="environment-row ${row.ok ? 'ok' : 'warn'}"><span>${icon(row.ok ? 'check' : 'alert')}${esc(row.title)}</span>${row.path ? `<code>${esc(row.path)}</code>` : ''}<p>${esc(row.note)}</p></div>`).join('')}</div><p>Собственный <code>konchelga_radio.dll</code> пока не реализован. Успешная установка файлов не означает проверенное звучание в игре.</p>`
    }).then(async (result) => {
      if (!result) return;
      try { await refreshState(); renderRuntime(); renderEditor(); toast('Статус окружения обновлён', 'ok'); }
      catch (error) { toast(error.message, 'error'); }
    });
  }
  function showHelp() {
    showModal({
      title: 'Порядок работы и управление', wide: true, okText: 'Понятно', hideCancel: true,
      html: `<p><b>1. Оформление.</b> Название обязательно; обложка и описание необязательны. Изменения сохраняются автоматически.</p><p><b>2. Плейлист.</b> Перетащите файлы или папку, проверьте названия и порядок. Прослушивание не меняет сборку.</p><p><b>3. Сборка и игра.</b> Выберите формат, соберите пакет, скачайте ZIP или установите в VODKA. Любое изменение станции делает предыдущую сборку устаревшей.</p><div class="shortcut-grid"><span>Поиск станции</span><kbd>Ctrl / ⌘ + K</kbd><span>Поиск в плейлисте</span><kbd>/</kbd><span>Play / pause</span><kbd>Space</kbd><span>Закрыть окно или меню</span><kbd>Esc</kbd><span>Применить правку в поле</span><kbd>Enter</kbd></div><p>В демо доступны короткие синтезированные отрывки. Загруженные файлы воспроизводятся как есть.</p>`
    });
  }

  // ------------------------------------------------------------------ state and rendering
  async function refreshState() {
    const data = await api('/api/state');
    state.stations = data.stations || [];
    state.runtime = data.runtime || null;
  }
  async function refreshStateQuiet() {
    try { await refreshState(); } catch (error) { /* preserve last good state */ }
  }
  function renderRuntime() {
    const chip = els.runtimeChip;
    const r = state.runtime;
    chip.className = 'status-chip';
    if (state.demo) {
      chip.classList.add('demo');
      els.runtimeChipText.textContent = 'Локальное демо · без доступа к игре';
      chip.title = 'Открыть ограничения браузерного демо';
    } else if (!r?.vodka_found) {
      chip.classList.add('off');
      els.runtimeChipText.textContent = 'VODKA не найдена';
      chip.title = 'Открыть настройки окружения';
    } else if (r.runtime_present) {
      chip.classList.add('ok');
      els.runtimeChipText.textContent = 'VODKA · Custom Radio готов';
      chip.title = r.vodka_dir || '';
    } else {
      chip.classList.add('warn');
      els.runtimeChipText.textContent = 'VODKA найдена · Custom Radio не найден';
      chip.title = 'Файлы можно установить, но для радиоколеса нужен bbc-mods Custom Radio';
    }
    els.modeBadge.classList.toggle('hidden', !state.demo);
    $$('.environment-card .status-dot').forEach((dot) => { dot.className = `status-dot ${state.demo ? '' : r?.runtime_present ? 'ok' : ''}`; });
  }
  function renderStationList() {
    const query = state.stationQuery.trim().toLocaleLowerCase('ru');
    const filtered = state.stations.filter((station) => `${station.name} ${station.tagline || ''}`.toLocaleLowerCase('ru').includes(query));
    els.stationCount.textContent = String(state.stations.length);
    els.stationList.innerHTML = filtered.map((station, index) => {
      const active = state.station?.slug === station.slug;
      const art = station.icon_url ? `<img src="${esc(station.icon_url)}" alt="">` : esc((station.name || '?').trim().charAt(0).toUpperCase());
      return `<button type="button" class="station-card ${active ? 'active' : ''}" data-slug="${esc(station.slug)}" style="--c:${esc(station.color || PALETTE[0])};animation-delay:${Math.min(index * 18, 120)}ms" aria-pressed="${active}"><span class="sc-icon">${art}</span><span class="sc-copy"><b>${esc(station.name)}</b><span>${station.track_count} ${trackWord(station.track_count)} · ${fmtLong(station.total_duration)}</span></span><span class="sc-state ${station.last_build ? 'built' : ''}" title="${station.last_build ? 'Есть сборка' : 'Не собрана'}"></span></button>`;
    }).join('');
    els.stationSearchEmpty.classList.toggle('hidden', filtered.length > 0 || !state.stations.length);
    // No duplicate CTA: with zero stations the empty-state form is the only way to create one.
    els.btnNewStationWide.classList.toggle('hidden', state.stations.length === 0);
  }
  function readMeta() {
    return {
      name: els.stName.value.trim(), tagline: els.stTagline.value.trim(),
      genre: els.stGenre.value.trim(), description: els.stDescription.value.trim()
    };
  }
  function syncTextField(element, value) {
    if (document.activeElement !== element) element.value = value || '';
  }
  function renderProfile() {
    const st = state.station;
    if (!st) return;
    syncTextField(els.stName, st.name);
    syncTextField(els.stTagline, st.tagline);
    syncTextField(els.stGenre, st.genre);
    syncTextField(els.stDescription, st.description);
    els.breadcrumbName.textContent = st.name || 'Без названия';
    els.stationSlug.textContent = st.slug;
    els.nameCount.textContent = String(els.stName.value.length);
    els.descriptionCount.textContent = String(els.stDescription.value.length);
    els.stName.classList.toggle('invalid', !els.stName.value.trim());
    $('#studio-root').style.setProperty('--station-accent', st.color || PALETTE[0]);
    if (st.icon_url) {
      els.iconDrop.classList.add('has-icon'); els.iconImg.src = st.icon_url;
    } else {
      els.iconDrop.classList.remove('has-icon'); els.iconImg.removeAttribute('src');
    }
    els.removeIcon.classList.toggle('hidden', !st.icon_url);
    setSwatches(st.color);
    els.profileStatus.textContent = st.name?.trim() ? 'Название задано' : 'Нужно название';
    els.profileStatus.style.color = st.name?.trim() ? '' : 'var(--danger)';
  }
  function updateStats() {
    const st = state.station;
    if (!st) return;
    els.statTracks.textContent = String(st.track_count ?? st.tracks.length);
    els.statDuration.textContent = fmtLong(st.total_duration ?? st.tracks.reduce((sum, track) => sum + track.duration, 0));
    els.statSize.textContent = fmtSize(totalSize(st));
  }
  function filteredTracks() {
    if (!state.station) return [];
    const query = state.trackQuery.trim().toLocaleLowerCase('ru');
    if (!query) return state.station.tracks;
    return state.station.tracks.filter((track) => `${track.title} ${track.artist} ${track.original_name}`.toLocaleLowerCase('ru').includes(query));
  }
  function renderTracks() {
    const st = state.station;
    if (!st) return;
    const tracks = filteredTracks();
    const filtering = !!state.trackQuery.trim();
    els.trackList.innerHTML = tracks.map((track) => {
      const index = st.tracks.findIndex((item) => item.id === track.id);
      const current = state.playingId === track.id;
      return `<li class="track ${current ? 'playing' : ''}" data-id="${esc(track.id)}" style="animation-delay:${Math.min(index * 15, 120)}ms"><button class="track-grip" type="button" draggable="${!filtering}" aria-label="Перетащить трек ${index + 1}" title="${filtering ? 'Сбросьте поиск, чтобы менять порядок' : 'Перетащить для изменения порядка'}">${icon('grip')}</button><span class="track-number">${String(index + 1).padStart(2, '0')}</span><button class="track-play" type="button" data-play aria-label="${current && !els.audio.paused ? 'Пауза' : 'Слушать'}: ${esc(track.title)}" title="${track.demoTone ? 'Синтезированный демо-отрывок' : 'Предпросмотр'}">${icon(current && !els.audio.paused ? 'pause' : 'play')}</button><div class="track-copy"><label><span class="sr-only">Название трека ${index + 1}</span><input data-field="title" maxlength="120" value="${esc(track.title)}" placeholder="Без названия" title="${esc(track.original_name || '')}"></label><label><span class="sr-only">Исполнитель трека ${index + 1}</span><input data-field="artist" maxlength="120" value="${esc(track.artist || '')}" placeholder="Исполнитель не указан"></label><span class="track-file-meta">${esc(track.original_name || track.file || '')} · ${esc(String(track.codec || 'audio').toUpperCase())} · ${fmtSize(track.size)}</span></div><span class="track-duration">${fmtTime(track.duration)}</span><div class="track-actions"><button type="button" data-act="up" ${index <= 0 || filtering ? 'disabled' : ''} aria-label="Переместить выше" title="Выше">${icon('up')}</button><button type="button" data-act="down" ${index >= st.tracks.length - 1 || filtering ? 'disabled' : ''} aria-label="Переместить ниже" title="Ниже">${icon('down')}</button><button type="button" data-act="del" aria-label="Удалить трек" title="Удалить">${icon('trash')}</button></div></li>`;
    }).join('');
    els.trackEmpty.classList.toggle('hidden', st.tracks.length > 0);
    els.trackSearchEmpty.classList.toggle('hidden', tracks.length > 0 || !st.tracks.length || !filtering);
    els.trackColumns.classList.toggle('hidden', !st.tracks.length || !tracks.length);
    els.trackFilterCount.classList.toggle('hidden', !filtering);
    els.clearTrackSearch.classList.toggle('hidden', !filtering);
    els.trackFilterCount.textContent = filtering ? `${tracks.length} из ${st.tracks.length}` : '';
    updateStats();
  }
  function renderPreflight() {
    const st = state.station;
    if (!st) return;
    const hasName = !!st.name?.trim();
    const hasTracks = st.tracks.length > 0;
    const built = buildIsCurrent();
    const items = [
      { done: hasName, label: 'Название станции', detail: hasName ? safeName(st.name) : 'Обязательно', target: 'profile-section' },
      { done: hasTracks, label: 'Музыка в плейлисте', detail: hasTracks ? `${st.tracks.length} ${trackWord(st.tracks.length)}` : 'Добавьте файлы', target: 'playlist-section' },
      { done: built, label: 'Актуальный пакет', detail: built ? String(st.last_build.format).toUpperCase() : 'Нужна сборка', target: null }
    ];
    const score = items.filter((item) => item.done).length;
    els.readinessScore.textContent = `${score}/3`;
    els.readinessScore.classList.toggle('ready', score === 3);
    els.preflightList.innerHTML = items.map((item) => {
      const tag = item.target ? 'button' : 'div';
      return `<${tag} ${item.target ? `type="button" data-scroll-to="${item.target}"` : ''} class="preflight-item ${item.done ? 'done' : 'todo'}">${icon(item.done ? 'check' : 'clock')}<span>${esc(item.label)}</span><small>${esc(item.detail)}</small></${tag}>`;
    }).join('');
    const notes = [];
    if (!st.icon_url) notes.push({ text: 'Обложка не задана. Сборка возможна, но в игре будет стандартная иконка.', info: true });
    const missingArtists = st.tracks.filter((track) => !String(track.artist || '').trim()).length;
    if (missingArtists) notes.push({ text: `Без исполнителя: ${missingArtists} ${trackWord(missingArtists)}. В манифесте останется только название.`, info: true });
    if (safeName(st.name) !== st.name) notes.push({ text: `Недопустимые для Windows символы будут заменены. Папка в игре: «${safeName(st.name)}».` });
    if (st.last_build?.station_dir_name && st.last_build.station_dir_name !== st.station_dir_name) notes.push({ text: 'Станция переименована после сборки. Переустановите её; старую папку в custom-radios может потребоваться удалить вручную.' });
    if (!state.demo && (state.runtime?.installed || []).length >= 32) notes.push({ text: 'В Custom Radio уже 32 станции. Новая может не появиться из-за лимита стороннего рантайма.' });
    if (state.demo) notes.push({ text: 'Демо экспортирует исходники без конвертации. OGG и установка доступны в Python-студии.', info: true });
    els.preflightNotes.innerHTML = notes.slice(0, 3).map((note) => `<div class="preflight-note ${note.info ? 'info' : ''}">${icon(note.info ? 'info' : 'alert')}<span>${esc(note.text)}</span></div>`).join('');
    $$('.step-nav [data-scroll-to]').forEach((button) => {
      const target = button.dataset.scrollTo;
      button.classList.toggle('complete', target === 'profile-section' ? hasName : target === 'playlist-section' ? hasTracks : built && isInstalled());
    });
  }
  function renderBuild() {
    const st = state.station;
    if (!st) return;
    const build = st.last_build;
    els.btnBuild.disabled = state.building || state.uploadBusy || !st.tracks.length;
    els.btnBuild.innerHTML = state.building ? `${icon('spinner', 'spin')}<span>${state.demo ? 'Создание ZIP…' : 'Сборка пакета…'}</span>` : `${icon('package')}<span>${state.demo ? 'Собрать демо ZIP' : build ? 'Пересобрать пакет' : 'Собрать пакет'}</span>`;
    els.buildProgressNote.classList.toggle('hidden', !state.building);
    els.formatFieldset.disabled = state.demo || state.building;
    $$('#format-seg button').forEach((button) => button.classList.toggle('active', button.dataset.fmt === state.format));
    els.formatDescription.textContent = state.demo ? 'В браузерном демо аудио не конвертируется. ZIP содержит исходники, манифест, обложку и M3U8. Выбор игрового формата доступен в Python-студии.' : FORMATS[state.format];
    if (!build) {
      els.buildInfo.innerHTML = `<div class="build-empty">${state.demo ? 'ZIP ещё не создан. Будут упакованы исходники без конвертации.' : `Пакет ещё не собран. Результат появится в <code>dist/${esc(st.slug)}/</code> и в ZIP рядом.`}</div>`;
      els.btnDownload.classList.add('disabled'); els.btnDownload.setAttribute('aria-disabled', 'true'); els.btnDownload.removeAttribute('href');
    } else {
      const warnings = build.warnings || [];
      els.buildInfo.innerHTML = `<div class="build-summary"><div class="build-summary-top"><b>${icon('check')}${build.demo ? 'Демо ZIP готов' : 'Пакет готов'}</b><span>${esc(String(build.format || '').toUpperCase())}</span></div><div class="build-meta"><span>${build.tracks} ${trackWord(build.tracks)}</span><span>${fmtLong(build.duration)}</span><span>${fmtSize(build.size_bytes)}</span></div><span class="build-date">${esc(fmtDate(build.at))}</span>${warnings.length ? `<details class="build-warnings"><summary>Предупреждения: ${warnings.length}</summary><ul>${warnings.map((warning) => `<li>${esc(warning)}</li>`).join('')}</ul></details>` : ''}</div>`;
      els.btnDownload.classList.remove('disabled'); els.btnDownload.setAttribute('aria-disabled', 'false');
      if (!state.demo) els.btnDownload.href = `/api/stations/${st.slug}/download`;
    }
    renderInstall();
  }
  function renderInstall() {
    const st = state.station;
    if (!st) return;
    const installed = isInstalled();
    els.installStatus.textContent = installed ? 'Установлена' : 'Не установлена';
    els.installStatus.classList.toggle('installed', installed);
    els.btnUninstall.classList.toggle('hidden', !installed || state.demo);
    els.installPath.textContent = state.demo ? 'Файловая система VODKA недоступна в браузере' : state.runtime?.custom_radios_dir ? `${state.runtime.custom_radios_dir}\\${st.station_dir_name}` : 'VODKA не найдена — установка недоступна';
    els.btnInstall.disabled = state.installing || state.building || state.uploadBusy || !st.tracks.length || (!state.demo && !state.runtime?.vodka_found);
    els.btnInstall.innerHTML = state.installing ? `${icon('spinner', 'spin')}<span>Установка…</span>` : `${icon('game')}<span>${state.demo ? 'Об установке в игру' : installed ? 'Обновить установку' : buildIsCurrent() ? 'Установить в игру' : 'Собрать и установить'}</span>`;
  }
  function renderEditor() {
    if (!state.station) return;
    renderProfile(); renderTracks(); renderPreflight(); renderBuild(); updatePlayerUI();
  }
  function showEmpty() {
    state.station = null; stopPlayback();
    els.editor.classList.add('hidden'); els.emptyState.classList.remove('hidden');
    renderStationList();
    window.setTimeout(() => els.createName.focus(), 60);
  }
  async function flushMeta() {
    clearTimeout(state.saveTimer);
    // A build or station switch must never overtake an in-flight metadata PATCH.
    while (state.savingMeta) await new Promise((resolve) => window.setTimeout(resolve, 25));
    if (state.metaDirty) await saveMeta();
  }
  async function openStation(slug) {
    try {
      await flushMeta();
      if (state.metaDirty) { toast('Изменения не сохранены. Проверьте название и связь с сервером.', 'error'); return; }
      const data = await api(`/api/stations/${encodeURIComponent(slug)}`);
      if (state.station && state.station.slug !== slug) stopPlayback();
      state.station = data.station;
      state.metaDirty = false;
      state.lastStation = slug; localStorage.setItem('konchelga.lastStation', slug);
      state.trackQuery = ''; els.trackSearch.value = '';
      const savedFormat = localStorage.getItem('konchelga.format');
      state.format = FORMATS[savedFormat] ? savedFormat : (data.station.last_build?.format in FORMATS ? data.station.last_build.format : 'ogg');
      els.emptyState.classList.add('hidden'); els.editor.classList.remove('hidden');
      closeSidebar(); renderEditor(); renderStationList();
    } catch (error) { toast(error.message, 'error', 6000); }
  }

  // ------------------------------------------------------------------ station actions
  async function createStation(name) {
    const data = await api('/api/stations', { method: 'POST', json: { name } });
    await refreshStateQuiet(); renderRuntime(); await openStation(data.station.slug);
    toast(`Станция «${data.station.name}» создана`, 'ok');
  }
  async function promptNewStation() {
    closeSidebar();
    const name = await showModal({ title: 'Новая станция', html: '<p>Начните с названия. Обложку, жанр и музыку добавите на следующих шагах.</p>', input: true, placeholder: 'Например, Konchelga FM', label: 'Название станции', hint: 'До 48 символов', okText: 'Создать станцию' });
    if (!name) return;
    try { await createStation(name); } catch (error) { toast(error.message, 'error'); }
  }
  async function deleteStation() {
    const st = state.station;
    if (!st) return;
    closeStationMenu();
    const installed = isInstalled();
    const accepted = await showModal({
      title: 'Удалить станцию?', danger: true, okText: 'Удалить безвозвратно',
      html: `<p><b>${esc(st.name)}</b> и ${st.tracks.length} ${trackWord(st.tracks.length)} будут удалены из <code>packs/${esc(st.slug)}/</code>. Собранный ZIP также придётся удалить вручную.</p><p>${installed ? 'Файлы, уже установленные в VODKA, <b>останутся в игре</b>. Сначала удалите станцию из игры, если она больше не нужна.' : 'Это действие нельзя отменить.'}</p>`
    });
    if (!accepted) return;
    try {
      stopPlayback(); await api(`/api/stations/${encodeURIComponent(st.slug)}`, { method: 'DELETE' });
      state.station = null; state.metaDirty = false; state.metaRevision++;
      clearTimeout(state.saveTimer);
      localStorage.removeItem('konchelga.lastStation'); state.lastStation = null;
      await refreshStateQuiet(); renderRuntime();
      if (state.stations.length) await openStation(state.stations[0].slug); else showEmpty();
      toast('Станция удалена из исходников', 'ok');
    } catch (error) { toast(error.message, 'error', 6000); }
  }
  function onMetaInput() {
    if (!state.station) return;
    const draft = readMeta();
    Object.assign(state.station, draft, { station_dir_name: safeName(draft.name || state.station.slug) });
    state.metaDirty = true; state.metaRevision++;
    els.nameCount.textContent = String(els.stName.value.length);
    els.descriptionCount.textContent = String(els.stDescription.value.length);
    els.breadcrumbName.textContent = draft.name || 'Без названия';
    els.stName.classList.toggle('invalid', !draft.name);
    setSaveState('saving'); renderPreflight(); renderInstall();
    clearTimeout(state.saveTimer); state.saveTimer = window.setTimeout(saveMeta, 550);
  }
  async function saveMeta() {
    const st = state.station;
    if (!st) return;
    if (state.savingMeta) {
      state.metaDirty = true;
      clearTimeout(state.saveTimer);
      state.saveTimer = window.setTimeout(saveMeta, 100);
      return;
    }
    const fields = readMeta();
    if (!fields.name) { setSaveState('error'); els.stName.classList.add('invalid'); return; }
    const slug = st.slug;
    const revision = state.metaRevision;
    state.savingMeta = true; setSaveState('saving');
    try {
      const data = await api(`/api/stations/${encodeURIComponent(slug)}`, { method: 'PATCH', json: fields });
      if (state.station?.slug === slug) {
        const latest = readMeta();
        state.station = data.station;
        state.metaDirty = false;
        if (revision !== state.metaRevision) {
          Object.assign(state.station, latest, { station_dir_name: safeName(latest.name || slug) });
          state.metaDirty = true;
          clearTimeout(state.saveTimer); state.saveTimer = window.setTimeout(saveMeta, 120);
        } else setSaveState('saved');
        await refreshStateQuiet(); renderRuntime(); renderStationList(); renderPreflight(); renderBuild();
      }
    } catch (error) { setSaveState('error'); toast(error.message, 'error', 6000); }
    finally { state.savingMeta = false; }
  }
  async function setColor(color) {
    const st = state.station;
    if (!st || !/^#[0-9a-f]{6}$/i.test(color)) return;
    try {
      await flushMeta();
      if (state.metaDirty) { toast('Цвет не изменён: сначала исправьте несохранённые поля.', 'error'); return; }
      const data = await api(`/api/stations/${encodeURIComponent(st.slug)}`, { method: 'PATCH', json: { color } });
      state.station = data.station; setSwatches(data.station.color);
      $('#studio-root').style.setProperty('--station-accent', data.station.color);
      await refreshStateQuiet(); renderStationList(); renderPreflight(); renderBuild();
    } catch (error) { toast(error.message, 'error'); }
  }
  function buildSwatches() {
    els.swatches.innerHTML = PALETTE.map((color) => `<button type="button" class="swatch" style="--swatch:${color}" data-color="${color}" aria-label="Цвет ${color}" title="${color}"></button>`).join('');
  }
  function setSwatches(color) {
    const value = String(color || '').toLowerCase();
    $$('.swatch', els.swatches).forEach((button) => button.classList.toggle('active', button.dataset.color === value));
    if (/^#[0-9a-f]{6}$/i.test(value)) els.stColorCustom.value = value;
  }

  // ------------------------------------------------------------------ track editing and order
  function trackById(id) { return state.station?.tracks.find((track) => track.id === id) || null; }
  async function saveOrder(ids) {
    const st = state.station;
    if (!st) return;
    try {
      const data = await api(`/api/stations/${encodeURIComponent(st.slug)}/order`, { method: 'POST', json: { ids } });
      state.station = data.station; renderTracks(); renderPreflight(); renderBuild(); await refreshStateQuiet(); renderStationList();
    } catch (error) { toast(error.message, 'error'); }
  }
  async function moveTrack(id, delta) {
    const st = state.station;
    if (!st || state.trackQuery) return;
    const index = st.tracks.findIndex((track) => track.id === id);
    const target = index + delta;
    if (index < 0 || target < 0 || target >= st.tracks.length) return;
    const ids = st.tracks.map((track) => track.id);
    [ids[index], ids[target]] = [ids[target], ids[index]];
    await saveOrder(ids);
  }
  async function deleteTrack(id) {
    const track = trackById(id);
    if (!track) return;
    const accepted = await showModal({ title: 'Удалить трек?', html: `<p><b>${esc(track.artist ? `${track.artist} — ` : '')}${esc(track.title)}</b></p><p>Файл <code>${esc(track.original_name)}</code> будет удалён из папки станции. Пакет потребует новой сборки.</p>`, okText: 'Удалить трек', danger: true });
    if (!accepted) return;
    try {
      if (state.playingId === id) stopPlayback();
      const data = await api(`/api/stations/${encodeURIComponent(state.station.slug)}/tracks/${encodeURIComponent(id)}`, { method: 'DELETE' });
      state.station = data.station; renderEditor(); await refreshStateQuiet(); renderStationList(); toast('Трек удалён', 'ok');
    } catch (error) { toast(error.message, 'error'); }
  }
  async function onTrackFieldChange(input) {
    const row = input.closest('.track');
    if (!row || !state.station) return;
    const id = row.dataset.id, field = input.dataset.field, value = input.value.trim();
    try {
      const data = await api(`/api/stations/${encodeURIComponent(state.station.slug)}/tracks/${encodeURIComponent(id)}`, { method: 'PATCH', json: { [field]: value } });
      if (data.station) state.station = data.station;
      else {
        const index = state.station.tracks.findIndex((track) => track.id === id);
        if (index >= 0) state.station.tracks[index] = data.track;
        state.station.last_build = null;
      }
      if (data.track && field in data.track) input.value = data.track[field] || '';
      if (state.playingId === id) updatePlayerUI();
      renderPreflight(); renderBuild(); setSaveState('saved');
    } catch (error) { toast(error.message, 'error'); }
  }

  // ------------------------------------------------------------------ uploads and drops
  async function uploadFiles(fileList) {
    if (state.uploadBusy || !state.station) return;
    await flushMeta();
    if (state.metaDirty) { toast('Сначала сохраните изменения станции: проверьте название и связь с сервером.', 'error'); return; }
    const all = Array.from(fileList || []);
    const files = all.filter((file) => AUDIO_RE.test(file.name));
    const skipped = all.length - files.length;
    if (skipped) toast(`Пропущено файлов не-аудио: ${skipped}`, 'warn');
    if (!files.length) { if (!skipped) toast('Среди файлов нет поддерживаемого аудио', 'warn'); return; }
    const slug = state.station.slug;
    state.uploadBusy = true; state.uploadCancel = false;
    els.musicDrop.classList.add('busy'); els.uploadProgress.classList.remove('hidden'); els.uploadCancel.classList.remove('hidden');
    els.uploadCancel.disabled = false;
    els.uploadBar.style.width = '0%'; renderBuild();
    let completed = 0;
    try {
      for (let i = 0; i < files.length; i++) {
        if (state.uploadCancel) break;
        const file = files[i];
        els.uploadBar.style.width = '0%';
        els.uploadLabel.textContent = `${state.demo ? 'Обработка' : 'Загрузка'} ${i + 1}/${files.length} · ${file.name}`;
        try {
          let data;
          if (state.demo) {
            data = await demoUploadTrack(file);
            els.uploadBar.style.width = `${Math.round(((i + 1) / files.length) * 100)}%`;
          } else {
            data = await uploadReal(`/api/stations/${encodeURIComponent(slug)}/tracks?filename=${encodeURIComponent(file.name)}`, file, (progress) => {
              const percent = Math.round(progress * 100);
              els.uploadBar.style.width = `${percent}%`;
              els.uploadLabel.textContent = `Загрузка ${i + 1}/${files.length} · ${file.name} — ${percent}%`;
            });
          }
          if (state.station?.slug === slug) { state.station = data.station; renderEditor(); }
          completed++;
        } catch (error) {
          if (error.name === 'AbortError') break;
          toast(`«${file.name}»: ${error.message}`, 'error', 6500);
        }
      }
    } finally {
      state.uploadBusy = false; state.currentXhr = null;
      els.musicDrop.classList.remove('busy'); els.uploadProgress.classList.add('hidden'); els.uploadCancel.classList.add('hidden');
      els.uploadBar.style.width = '0%'; renderBuild();
    }
    if (completed) { toast(`Добавлено: ${completed} ${trackWord(completed)}`, 'ok'); await refreshStateQuiet(); renderStationList(); renderEditor(); }
    else if (state.uploadCancel) toast('Добавление файлов остановлено', 'warn');
  }
  async function uploadIcon(file) {
    if (!file || !state.station) return;
    if (!IMAGE_RE.test(file.name)) { toast('Нужна картинка: PNG, JPG, WEBP, BMP или GIF', 'warn'); return; }
    await flushMeta();
    if (state.metaDirty) { toast('Обложка не загружена: сначала исправьте несохранённые поля.', 'error'); return; }
    try {
      const data = state.demo ? await demoUploadIcon(file) : await uploadReal(`/api/stations/${encodeURIComponent(state.station.slug)}/icon?filename=${encodeURIComponent(file.name)}`, file, () => {});
      state.station = data.station; renderEditor(); await refreshStateQuiet(); renderStationList(); toast('Обложка обновлена', 'ok');
    } catch (error) { toast(error.message, 'error', 6000); }
  }
  async function removeIcon() {
    if (!state.station) return;
    try {
      const data = await api(`/api/stations/${encodeURIComponent(state.station.slug)}/icon`, { method: 'DELETE' });
      state.station = data.station; renderEditor(); await refreshStateQuiet(); renderStationList(); toast('Обложка удалена', 'ok');
    } catch (error) { toast(error.message, 'error'); }
  }
  function walkEntry(entry, output) {
    return new Promise((resolve) => {
      if (entry.isFile) entry.file((file) => { output.push(file); resolve(); }, () => resolve());
      else if (entry.isDirectory) {
        const reader = entry.createReader();
        const readBatch = () => reader.readEntries(async (batch) => {
          if (!batch.length) return resolve();
          for (const child of batch) await walkEntry(child, output);
          readBatch();
        }, () => resolve());
        readBatch();
      } else resolve();
    });
  }
  async function collectFiles(dataTransfer) {
    const entries = [];
    for (const item of Array.from(dataTransfer.items || [])) {
      if (item.kind === 'file' && typeof item.webkitGetAsEntry === 'function') {
        const entry = item.webkitGetAsEntry(); if (entry) entries.push(entry);
      }
    }
    if (!entries.length) return Array.from(dataTransfer.files || []);
    const output = [];
    for (const entry of entries) await walkEntry(entry, output);
    return output;
  }
  function bindDropZone(zone) {
    let depth = 0;
    zone.addEventListener('dragenter', (event) => {
      if (state.dragTrackId) return;
      event.preventDefault(); depth++; zone.classList.add('dragging');
    });
    zone.addEventListener('dragover', (event) => {
      if (state.dragTrackId) return;
      event.preventDefault(); event.dataTransfer.dropEffect = 'copy'; zone.classList.add('dragging');
    });
    zone.addEventListener('dragleave', (event) => {
      depth = Math.max(0, depth - 1);
      if (!depth || !zone.contains(event.relatedTarget)) { depth = 0; zone.classList.remove('dragging'); }
    });
    zone.addEventListener('drop', (event) => {
      if (state.dragTrackId) return;
      event.preventDefault(); event.stopPropagation(); depth = 0; zone.classList.remove('dragging');
      const files = collectFiles(event.dataTransfer);
      files.then((list) => {
        if (zone === els.musicDrop) uploadFiles(list);
        else {
          const image = list.find((file) => IMAGE_RE.test(file.name));
          if (image) uploadIcon(image); else toast('Среди файлов нет поддерживаемого изображения', 'warn');
        }
      });
    });
  }

  // ------------------------------------------------------------------ build and install
  async function doBuild() {
    if (state.building || !state.station) return false;
    await flushMeta();
    if (!state.station.tracks.length) { toast('Добавьте хотя бы один трек перед сборкой', 'warn'); $('#playlist-section').scrollIntoView({ behavior: 'smooth' }); return false; }
    if (state.metaDirty) { toast('Сборка остановлена: изменения профиля не сохранены.', 'error'); return false; }
    state.building = true; renderBuild();
    try {
      const data = await api(`/api/stations/${encodeURIComponent(state.station.slug)}/build`, { method: 'POST', json: { format: state.format } });
      state.station = data.station;
      await refreshStateQuiet(); renderRuntime(); renderStationList(); renderEditor();
      const build = data.build || data.station.last_build;
      toast(state.demo ? 'Демо ZIP с исходниками готов' : `Пакет собран: ${build.tracks} ${trackWord(build.tracks)}, ${fmtSize(build.size_bytes)}`, 'ok');
      return true;
    } catch (error) { toast(error.message, 'error', 7000); return false; }
    finally { state.building = false; if (state.station) renderBuild(); }
  }
  async function doInstall() {
    const st = state.station;
    if (!st || state.installing) return;
    if (state.demo) {
      await showModal({ title: 'Установка доступна в Python-студии', html: '<p>Браузер не имеет доступа к VODKA и не будет имитировать установку.</p><p>Запустите <code>mods/konchelga radio/studio/run.py</code>. Тот же интерфейс автоматически подключится к API, соберёт OGG и скопирует станцию в <code>custom-radios/</code>.</p>', okText: 'Понятно', hideCancel: true });
      return;
    }
    await flushMeta();
    if (state.metaDirty) { toast('Установка остановлена: изменения профиля не сохранены.', 'error'); return; }
    if (!state.runtime?.vodka_found) { showEnvironment(); return; }
    if (isInstalled()) {
      const accepted = await showModal({ title: 'Обновить установленную станцию?', html: `<p>Папка <code>${esc(st.station_dir_name)}</code> в <code>custom-radios/</code> будет заменена текущей сборкой.</p><p>Исходники в <code>packs/</code> не изменятся. Ручные правки внутри установленной папки будут потеряны.</p>`, okText: 'Обновить установку' });
      if (!accepted) return;
    }
    if (!state.runtime.runtime_present) {
      const accepted = await showModal({ title: 'Custom Radio не обнаружен', html: '<p>Студия может скопировать файлы, но <b>станция не появится в радиоколесе</b>, пока в VODKA не установлен сторонний Custom Radio (bbc-mods).</p><p>Продолжить установку файлов?</p>', okText: 'Установить файлы' });
      if (!accepted) return;
    }
    if (!buildIsCurrent() || state.station.last_build.format !== state.format) {
      const built = await doBuild(); if (!built) return;
    }
    state.installing = true; renderInstall();
    try {
      const data = await api(`/api/stations/${encodeURIComponent(state.station.slug)}/install`, { method: 'POST', json: {} });
      if (data.station) state.station = data.station;
      await refreshStateQuiet(); renderRuntime(); renderEditor(); renderStationList();
      const install = data.install || {};
      if (install.note) {
        await showModal({ title: 'Файлы установлены, нужен рантайм', html: `<p>Станция: <b>${esc(state.station.name)}</b></p><p>Папка: <code>${esc(install.dest_dir)}</code></p><p>${esc(install.note)}</p>`, okText: 'Понятно', hideCancel: true });
      } else toast(`Станция «${state.station.name}» установлена в игру`, 'ok');
    } catch (error) { toast(error.message, 'error', 7000); }
    finally { state.installing = false; if (state.station) renderInstall(); }
  }
  async function doUninstall() {
    const st = state.station;
    if (!st || state.demo) return;
    const accepted = await showModal({ title: 'Удалить станцию из игры?', html: `<p>Папка <code>${esc(st.station_dir_name)}</code> будет удалена из <code>custom-radios/</code>.</p><p>Исходники, плейлист и собранный ZIP останутся в студии.</p>`, okText: 'Удалить из игры', danger: true });
    if (!accepted) return;
    state.installing = true; renderInstall();
    try {
      await api(`/api/stations/${encodeURIComponent(st.slug)}/uninstall`, { method: 'POST', json: {} });
      await refreshStateQuiet(); renderRuntime(); renderEditor(); toast('Станция удалена из VODKA. Исходники сохранены.', 'ok');
    } catch (error) { toast(error.message, 'error', 6000); }
    finally { state.installing = false; renderInstall(); }
  }
  async function openFolder(which) {
    closeStationMenu(); closeSidebar();
    if (state.demo) {
      const labels = { packs: 'Исходники packs/', dist: 'Сборки dist/', vodka: 'Папка VODKA/' };
      await showModal({ title: labels[which] || 'Системная папка', html: '<p>Браузерное демо не открывает системные папки. Эта кнопка вызывает существующий <code>POST /api/open-folder</code> в Python-студии.</p>', okText: 'Понятно', hideCancel: true });
      return;
    }
    try { await api('/api/open-folder', { method: 'POST', json: { which } }); }
    catch (error) { toast(error.message, 'error', 6000); }
  }

  // ------------------------------------------------------------------ player
  function updatePlayerUI() {
    const st = state.station;
    const track = trackById(state.playingId);
    if (!track) {
      els.playerTitle.textContent = 'Ничего не играет';
      els.playerArtist.textContent = 'Выберите трек в плейлисте';
      els.playerArt.innerHTML = icon('music'); els.plPlay.innerHTML = icon('play');
      els.plCur.textContent = '0:00'; els.plDur.textContent = '0:00';
      els.plFill.style.width = '0%'; els.plThumb.style.left = '0%';
      els.demoPreviewLabel.classList.add('hidden'); return;
    }
    els.playerTitle.textContent = track.title || 'Без названия';
    els.playerArtist.textContent = `${track.artist ? `${track.artist} · ` : ''}${st?.name || ''}`;
    els.playerArt.innerHTML = st?.icon_url ? `<img src="${esc(st.icon_url)}" alt="">` : icon('music');
    els.plDur.textContent = fmtTime(track.duration);
    els.demoPreviewLabel.classList.toggle('hidden', !track.demoTone);
  }
  function syncPlayButtons() {
    const playing = !els.audio.paused && !els.audio.ended;
    els.plPlay.innerHTML = icon(playing ? 'pause' : 'play');
    els.plPlay.setAttribute('aria-label', playing ? 'Пауза' : 'Воспроизвести');
    $$('.track', els.trackList).forEach((row) => {
      const current = row.dataset.id === state.playingId;
      row.classList.toggle('playing', current);
      const button = $('[data-play]', row);
      if (button) { button.innerHTML = icon(current && playing ? 'pause' : 'play'); button.setAttribute('aria-label', current && playing ? 'Пауза' : 'Слушать'); }
    });
  }
  function stopPlayback() {
    if (!els.audio) return;
    state.playToken++;
    els.audio.pause(); els.audio.removeAttribute('src');
    try { els.audio.load(); } catch (error) { /* ignored */ }
    state.playingId = null;
    if (els.playerTitle) updatePlayerUI();
    if (els.trackList) syncPlayButtons();
  }
  async function playTrack(id, autoplay = true) {
    const st = state.station, track = trackById(id);
    if (!st || !track) return;
    const token = ++state.playToken;
    state.playingId = id; updatePlayerUI(); syncPlayButtons();
    els.plDur.textContent = fmtTime(track.duration);
    try {
      const url = state.demo ? await demoTrackUrl(demoRaw(st.slug), track) : `/api/stations/${encodeURIComponent(st.slug)}/tracks/${encodeURIComponent(id)}/audio?v=${encodeURIComponent(st.updated || Date.now())}`;
      if (token !== state.playToken) return;
      els.audio.src = url; els.audio.load();
      if (autoplay) await els.audio.play();
    } catch (error) {
      if (token === state.playToken) toast(`Не удалось воспроизвести: ${error.message}`, 'error', 6000);
    }
    updatePlayerUI(); syncPlayButtons();
  }
  function toggleTrack(id) {
    if (state.playingId === id && els.audio.src) {
      if (els.audio.paused) els.audio.play().catch((error) => toast(error.message, 'error'));
      else els.audio.pause();
    } else playTrack(id, true);
  }
  function nextTrack(direction) {
    const st = state.station;
    if (!st?.tracks.length) return;
    let index = st.tracks.findIndex((track) => track.id === state.playingId);
    if (index < 0) index = direction > 0 ? -1 : 0;
    const next = (index + direction + st.tracks.length) % st.tracks.length;
    playTrack(st.tracks[next].id, true);
  }
  function updateTimeline() {
    const current = els.audio.currentTime || 0;
    const duration = Number.isFinite(els.audio.duration) ? els.audio.duration : trackById(state.playingId)?.duration || 0;
    const ratio = duration > 0 ? clamp(current / duration, 0, 1) : 0;
    els.plCur.textContent = fmtTime(current); els.plDur.textContent = fmtTime(duration);
    els.plFill.style.width = `${ratio * 100}%`; els.plThumb.style.left = `${ratio * 100}%`;
    if (els.audio.buffered.length && duration > 0) els.plBuffer.style.width = `${clamp(els.audio.buffered.end(els.audio.buffered.length - 1) / duration, 0, 1) * 100}%`;
  }

  // ------------------------------------------------------------------ navigation and events
  function closeSidebar() {
    $('#studio-root').classList.remove('sidebar-open'); els.sidebarBackdrop.classList.add('hidden'); els.sidebarToggle.setAttribute('aria-expanded', 'false');
  }
  function closeStationMenu() { els.stationMenu.classList.add('hidden'); els.stationMenuButton.setAttribute('aria-expanded', 'false'); }
  function clearDragMarks() { $$('.track.drag-over-top, .track.drag-over-bottom', els.trackList).forEach((row) => row.classList.remove('drag-over-top', 'drag-over-bottom')); }
  function bindEvents() {
    els.modalOk.addEventListener('click', modalOk);
    els.modalCancel.addEventListener('click', () => closeModal(null));
    els.modalClose.addEventListener('click', () => closeModal(null));
    els.modal.addEventListener('mousedown', (event) => { if (event.target === els.modal) closeModal(null); });
    els.modalInput.addEventListener('keydown', (event) => { if (event.key === 'Enter') { event.preventDefault(); modalOk(); } });
    els.runtimeChip.addEventListener('click', showEnvironment);
    els.environmentDetails.addEventListener('click', showEnvironment);
    els.helpButton.addEventListener('click', showHelp);
    els.sidebarToggle.addEventListener('click', () => {
      const root = $('#studio-root'); const open = root.classList.toggle('sidebar-open');
      els.sidebarBackdrop.classList.toggle('hidden', !open); els.sidebarToggle.setAttribute('aria-expanded', String(open));
    });
    els.sidebarBackdrop.addEventListener('click', closeSidebar);
    els.stationSearch.addEventListener('input', () => { state.stationQuery = els.stationSearch.value; renderStationList(); });
    els.trackSearch.addEventListener('input', () => { state.trackQuery = els.trackSearch.value; renderTracks(); });
    const clearTrackSearch = () => { state.trackQuery = ''; els.trackSearch.value = ''; renderTracks(); els.trackSearch.focus(); };
    els.clearTrackSearch.addEventListener('click', clearTrackSearch); els.emptyClearSearch.addEventListener('click', clearTrackSearch);
    els.stationList.addEventListener('click', (event) => { const card = event.target.closest('.station-card'); if (card && card.dataset.slug !== state.station?.slug) openStation(card.dataset.slug); else closeSidebar(); });
    els.btnNewStationWide.addEventListener('click', promptNewStation);
    els.createForm.addEventListener('submit', async (event) => {
      event.preventDefault(); const name = els.createName.value.trim(); if (!name) return els.createName.focus();
      try { await createStation(name); els.createName.value = ''; } catch (error) { toast(error.message, 'error'); }
    });
    els.stationMenuButton.addEventListener('click', (event) => {
      event.stopPropagation(); const open = els.stationMenu.classList.toggle('hidden') === false; els.stationMenuButton.setAttribute('aria-expanded', String(open));
    });
    els.menuDeleteStation.addEventListener('click', deleteStation);
    document.addEventListener('click', (event) => {
      if (!event.target.closest('.heading-actions')) closeStationMenu();
      const folder = event.target.closest('[data-open-folder]'); if (folder) openFolder(folder.dataset.openFolder);
      const step = event.target.closest('[data-scroll-to]');
      if (step) { document.getElementById(step.dataset.scrollTo)?.scrollIntoView({ behavior: 'smooth', block: 'start' }); closeStationMenu(); }
    });
    [els.stName, els.stTagline, els.stGenre, els.stDescription].forEach((input) => {
      input.addEventListener('input', onMetaInput);
      input.addEventListener('blur', () => { clearTimeout(state.saveTimer); if (state.metaDirty) saveMeta(); });
      if (input !== els.stDescription) input.addEventListener('keydown', (event) => { if (event.key === 'Enter') { event.preventDefault(); input.blur(); } });
    });
    els.swatches.addEventListener('click', (event) => { const swatch = event.target.closest('.swatch'); if (swatch) setColor(swatch.dataset.color); });
    els.stColorCustom.addEventListener('input', () => {
      const color = els.stColorCustom.value; $('#studio-root').style.setProperty('--station-accent', color);
      clearTimeout(colorTimer); colorTimer = window.setTimeout(() => setColor(color), 250);
    });
    const chooseIcon = () => els.fileIcon.click();
    els.iconDrop.addEventListener('click', chooseIcon);
    els.iconDrop.addEventListener('keydown', (event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); chooseIcon(); } });
    els.removeIcon.addEventListener('click', removeIcon);
    els.fileIcon.addEventListener('change', () => { if (els.fileIcon.files?.[0]) uploadIcon(els.fileIcon.files[0]); els.fileIcon.value = ''; });
    bindDropZone(els.iconDrop); bindDropZone(els.musicDrop);
    els.btnAddFiles.addEventListener('click', () => els.fileMusic.click());
    els.fileMusic.addEventListener('change', () => { if (els.fileMusic.files?.length) uploadFiles(els.fileMusic.files); els.fileMusic.value = ''; });
    els.uploadCancel.addEventListener('click', () => { state.uploadCancel = true; if (state.currentXhr) state.currentXhr.abort(); els.uploadCancel.disabled = true; });
    window.addEventListener('dragover', (event) => event.preventDefault());
    window.addEventListener('drop', (event) => {
      event.preventDefault();
      if (!event.target.closest?.('.music-drop, .icon-drop') && Array.from(event.dataTransfer?.types || []).includes('Files')) toast('Музыку перетащите в плейлист, а изображение — на обложку станции', 'warn');
    });
    els.trackList.addEventListener('click', (event) => {
      const row = event.target.closest('.track'); if (!row) return;
      const id = row.dataset.id;
      if (event.target.closest('[data-play]')) { toggleTrack(id); return; }
      const action = event.target.closest('[data-act]')?.dataset.act;
      if (action === 'up') moveTrack(id, -1); else if (action === 'down') moveTrack(id, 1); else if (action === 'del') deleteTrack(id);
    });
    els.trackList.addEventListener('change', (event) => { const input = event.target.closest('input[data-field]'); if (input) onTrackFieldChange(input); });
    els.trackList.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' && event.target.matches('input[data-field]')) { event.preventDefault(); event.target.blur(); }
      if (event.altKey && event.target.closest('.track') && (event.key === 'ArrowUp' || event.key === 'ArrowDown')) { event.preventDefault(); moveTrack(event.target.closest('.track').dataset.id, event.key === 'ArrowUp' ? -1 : 1); }
    });
    els.trackList.addEventListener('dragstart', (event) => {
      const grip = event.target.closest('.track-grip'); const row = event.target.closest('.track');
      if (!grip || !row || state.trackQuery) { event.preventDefault(); return; }
      state.dragTrackId = row.dataset.id; row.classList.add('dragging-row'); event.dataTransfer.effectAllowed = 'move';
      try { event.dataTransfer.setData('text/plain', state.dragTrackId); } catch (error) { /* old browsers */ }
    });
    els.trackList.addEventListener('dragend', (event) => { event.target.closest('.track')?.classList.remove('dragging-row'); clearDragMarks(); state.dragTrackId = null; });
    els.trackList.addEventListener('dragover', (event) => {
      if (!state.dragTrackId) return;
      const row = event.target.closest('.track'); if (!row) return;
      event.preventDefault(); event.dataTransfer.dropEffect = 'move'; clearDragMarks(); if (row.dataset.id === state.dragTrackId) return;
      const rect = row.getBoundingClientRect(); row.classList.add(event.clientY > rect.top + rect.height / 2 ? 'drag-over-bottom' : 'drag-over-top');
    });
    els.trackList.addEventListener('drop', async (event) => {
      if (!state.dragTrackId) return;
      const row = event.target.closest('.track'); if (!row) return;
      event.preventDefault(); event.stopPropagation();
      const rect = row.getBoundingClientRect(), after = event.clientY > rect.top + rect.height / 2;
      const targetId = row.dataset.id, movingId = state.dragTrackId;
      clearDragMarks(); state.dragTrackId = null; if (targetId === movingId) return;
      const ids = state.station.tracks.map((track) => track.id).filter((id) => id !== movingId);
      let index = ids.indexOf(targetId); if (after) index++;
      ids.splice(index, 0, movingId);
      if (ids.join() !== state.station.tracks.map((track) => track.id).join()) await saveOrder(ids);
    });
    els.formatSeg.addEventListener('click', (event) => {
      const button = event.target.closest('button[data-fmt]'); if (!button || state.demo) return;
      state.format = button.dataset.fmt; localStorage.setItem('konchelga.format', state.format); renderBuild();
    });
    els.btnBuild.addEventListener('click', doBuild); els.btnInstall.addEventListener('click', doInstall); els.btnUninstall.addEventListener('click', doUninstall);
    els.btnDownload.addEventListener('click', (event) => {
      if (els.btnDownload.classList.contains('disabled')) { event.preventDefault(); return; }
      if (state.demo) { event.preventDefault(); downloadDemo(); }
    });
    els.plPlay.addEventListener('click', () => {
      if (!state.playingId) { const first = state.station?.tracks[0]; if (first) playTrack(first.id, true); else toast('Сначала добавьте трек в плейлист', 'warn'); return; }
      if (els.audio.paused) els.audio.play().catch((error) => toast(error.message, 'error')); else els.audio.pause();
    });
    els.plPrev.addEventListener('click', () => { if (els.audio.currentTime > 3) els.audio.currentTime = 0; else nextTrack(-1); });
    els.plNext.addEventListener('click', () => nextTrack(1));
    const seek = (event) => {
      const rect = els.plProgress.getBoundingClientRect();
      const ratio = clamp((event.clientX - rect.left) / rect.width, 0, 1);
      const duration = Number.isFinite(els.audio.duration) ? els.audio.duration : trackById(state.playingId)?.duration;
      if (duration > 0 && state.playingId) els.audio.currentTime = ratio * duration;
    };
    els.plProgress.addEventListener('click', seek);
    els.plProgress.addEventListener('keydown', (event) => {
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
      event.preventDefault(); const duration = Number.isFinite(els.audio.duration) ? els.audio.duration : 0; if (!duration) return;
      if (event.key === 'Home') els.audio.currentTime = 0;
      else if (event.key === 'End') els.audio.currentTime = duration;
      else els.audio.currentTime = clamp(els.audio.currentTime + (event.key === 'ArrowRight' ? 5 : -5), 0, duration);
    });
    const updateVolume = () => {
      els.audio.volume = Number(els.plVol.value); els.audio.muted = false;
      localStorage.setItem('konchelga.volume', els.plVol.value);
      els.plMute.innerHTML = icon(Number(els.plVol.value) === 0 ? 'muted' : 'volume');
    };
    els.plVol.addEventListener('input', updateVolume);
    els.plMute.addEventListener('click', () => {
      els.audio.muted = !els.audio.muted; els.plMute.innerHTML = icon(els.audio.muted ? 'muted' : 'volume');
      els.plMute.setAttribute('aria-label', els.audio.muted ? 'Включить звук' : 'Выключить звук');
    });
    els.audio.addEventListener('play', syncPlayButtons); els.audio.addEventListener('pause', syncPlayButtons);
    els.audio.addEventListener('ended', () => nextTrack(1)); els.audio.addEventListener('timeupdate', updateTimeline);
    els.audio.addEventListener('progress', updateTimeline); els.audio.addEventListener('loadedmetadata', updateTimeline);
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') {
        if (!els.modal.classList.contains('hidden')) closeModal(null); else { closeStationMenu(); closeSidebar(); }
        return;
      }
      if (!els.modal.classList.contains('hidden')) {
        if (event.key === 'Tab') {
          const focusable = $$('button:not(.hidden):not(:disabled), input:not(.hidden), a[href], summary', els.modal).filter((node) => node.offsetParent !== null);
          const first = focusable[0], last = focusable[focusable.length - 1];
          if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
          else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
        }
        return;
      }
      const typing = event.target.matches('input, textarea, [contenteditable="true"]');
      const interactive = !!event.target.closest('button, a, select, [role="button"]');
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); els.stationSearch.focus(); els.stationSearch.select(); return; }
      if (!typing && event.key === '/') { event.preventDefault(); els.trackSearch.focus(); return; }
      if (!typing && !interactive && event.code === 'Space' && state.station) { event.preventDefault(); els.plPlay.click(); }
    });
    window.addEventListener('beforeunload', (event) => {
      if (state.metaDirty || state.uploadBusy || state.building || state.installing) { event.preventDefault(); event.returnValue = ''; }
    });
  }

  // ------------------------------------------------------------------ boot
  async function init() {
    if (state.initialized || state.initializing) return;
    if (!document.getElementById('studio-root')) return;
    state.initializing = true;
    const ids = ['runtimeChip','runtimeChipText','modeBadge','helpButton','sidebarToggle','sidebarBackdrop','sidebar','stationCount','stationSearch','stationList','stationSearchEmpty','btnNewStationWide','emptyState','createForm','createName','editor','breadcrumbName','saveState','stationMenuButton','stationMenu','menuDeleteStation','profileStatus','iconDrop','iconImg','removeIcon','stName','stTagline','stGenre','stDescription','nameCount','descriptionCount','swatches','stColorCustom','stationSlug','statTracks','statDuration','statSize','musicDrop','btnAddFiles','uploadProgress','uploadLabel','uploadBar','uploadCancel','trackSearch','trackFilterCount','clearTrackSearch','trackColumns','trackList','trackEmpty','trackSearchEmpty','emptyClearSearch','readinessScore','preflightList','preflightNotes','formatFieldset','formatSeg','formatDescription','btnBuild','buildProgressNote','buildInfo','btnDownload','installStatus','installPath','btnInstall','btnUninstall','environmentDetails','playerArt','playerTitle','playerArtist','plPrev','plPlay','plNext','plCur','plDur','plProgress','plBuffer','plFill','plThumb','plMute','plVol','demoPreviewLabel','audio','fileMusic','fileIcon','toasts','modal','modalTitle','modalText','modalInputWrap','modalInputLabel','modalInput','modalInputHint','modalOk','modalCancel','modalClose'];
    const special = { fileMusic: 'file-input-music', fileIcon: 'file-input-icon', stColorCustom: 'st-color-custom' };
    ids.forEach((id) => {
      const domId = special[id] || id.replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`);
      els[id] = document.getElementById(domId);
      if (!els[id]) console.warn(`[konchelga] Missing #${domId}`);
    });
    buildSwatches();
    const savedVolume = localStorage.getItem('konchelga.volume');
    els.plVol.value = savedVolume ?? '0.75'; els.audio.volume = Number(els.plVol.value);
    bindEvents();
    try {
      await refreshState();
    } catch (error) {
      state.demo = true; demoData = loadDemo(); await hydrateDemoIcons();
      await refreshState();
      window.setTimeout(() => toast('Python API не найден: включено локальное демо. Установка в игру отключена.', 'warn', 6500), 400);
    }
    renderRuntime(); renderStationList();
    const remembered = state.stations.find((station) => station.slug === state.lastStation);
    const slug = remembered?.slug || state.stations[0]?.slug;
    if (slug) await openStation(slug); else showEmpty();
    state.initialized = true; state.initializing = false;
    window.KonchelgaStudio.state = state;
  }

  window.KonchelgaStudio = { mount: init, state };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, { once: true });
  else queueMicrotask(init);
})();

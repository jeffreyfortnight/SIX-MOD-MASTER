/* Konchelga Radio Studio — frontend (vanilla JS, no build step) */
(() => {
  'use strict';

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const PALETTE = ['#ff3d81', '#2ee6d6', '#ffb020', '#8b5cf6', '#34d399', '#f97316', '#60a5fa', '#f43f5e'];
  const AUDIO_RE = /\.(mp3|wav|flac|ogg|oga|opus|m4a|aac|wma|aiff|aif)$/i;
  const IMAGE_RE = /\.(png|jpe?g|webp|bmp|gif)$/i;

  const state = {
    stations: [],
    station: null,
    runtime: null,
    format: 'ogg',
    playingId: null,
    uploadBusy: false,
    building: false,
    saveTimer: null,
    saveHideTimer: null,
    lastStation: localStorage.getItem('konchelga.lastStation') || null,
  };

  const els = {};
  let modalResolve = null;
  let dragTrackId = null;

  // ------------------------------------------------------------------ helpers

  const esc = (s) => String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');

  function fmtTime(sec) {
    sec = Math.max(0, Math.round(Number(sec) || 0));
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${m}:${String(s).padStart(2, '0')}`;
  }

  function fmtLong(sec) {
    sec = Math.max(0, Math.round(Number(sec) || 0));
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    const s = sec % 60;
    return h ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}` : `${m}:${String(s).padStart(2, '0')}`;
  }

  function fmtSize(bytes) {
    let x = Number(bytes) || 0;
    if (x < 1024) return `${Math.round(x)} Б`;
    const units = ['КБ', 'МБ', 'ГБ'];
    for (const u of units) {
      x /= 1024;
      if (x < 1024 || u === 'ГБ') return `${x.toFixed(x < 10 ? 2 : 1)} ${u}`;
    }
    return `${x} Б`;
  }

  function fmtDate(iso) {
    if (!iso) return '';
    const d = new Date(iso);
    if (isNaN(d)) return iso;
    return d.toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  }

  function toast(msg, type = '', ms = 3800) {
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.textContent = msg;
    els.toasts.appendChild(el);
    setTimeout(() => {
      el.classList.add('leaving');
      setTimeout(() => el.remove(), 250);
    }, ms);
  }

  async function api(path, { method = 'GET', json } = {}) {
    const opts = { method, headers: {} };
    if (json !== undefined) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(json);
    }
    let res;
    try {
      res = await fetch(path, opts);
    } catch (e) {
      throw new Error('Нет связи со студией. Сервер запущен?');
    }
    let data = null;
    try { data = await res.json(); } catch (e) { /* not json */ }
    if (!res.ok || (data && data.ok === false)) {
      throw new Error((data && data.error) || `Ошибка запроса (${res.status})`);
    }
    return data;
  }

  function uploadWithProgress(url, file, onProgress) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open('POST', url);
      xhr.setRequestHeader('Content-Type', 'application/octet-stream');
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable && onProgress) onProgress(e.loaded / e.total);
      };
      xhr.onload = () => {
        let data = null;
        try { data = JSON.parse(xhr.responseText); } catch (e) { /* ignore */ }
        if (xhr.status >= 200 && xhr.status < 300 && data && data.ok) resolve(data);
        else reject(new Error((data && data.error) || `Ошибка загрузки (${xhr.status})`));
      };
      xhr.onerror = () => reject(new Error('Сеть недоступна'));
      xhr.send(file);
    });
  }

  // ------------------------------------------------------------------ modal

  function showModal({ title, html = '', input = false, value = '', placeholder = '', okText = 'OK', cancelText = 'Отмена', hideCancel = false, danger = false }) {
    els.modalTitle.textContent = title;
    els.modalText.innerHTML = html;
    els.modalInput.classList.toggle('hidden', !input);
    els.modalInput.value = value;
    els.modalInput.placeholder = placeholder;
    els.modalOk.textContent = okText;
    els.modalOk.classList.toggle('btn-danger-solid', !!danger);
    els.modalCancel.textContent = cancelText;
    els.modalCancel.classList.toggle('hidden', !!hideCancel);
    els.modal.classList.remove('hidden');
    setTimeout(() => {
      if (input) { els.modalInput.focus(); els.modalInput.select(); } else { els.modalOk.focus(); }
    }, 30);
    return new Promise((resolve) => { modalResolve = resolve; });
  }

  function closeModal(result) {
    els.modal.classList.add('hidden');
    const r = modalResolve;
    modalResolve = null;
    if (r) r(result);
  }

  function modalOk() {
    if (els.modalInput.classList.contains('hidden')) return closeModal(true);
    const v = els.modalInput.value.trim();
    if (!v) { els.modalInput.focus(); return; }
    closeModal(v);
  }

  // ------------------------------------------------------------------ state / rendering

  async function refreshState() {
    const d = await api('/api/state');
    state.stations = d.stations || [];
    state.runtime = d.runtime || null;
  }

  async function refreshStateQuiet() {
    try { await refreshState(); } catch (e) { /* keep old */ }
  }

  function renderRuntime() {
    const r = state.runtime;
    const chip = els.runtimeChip;
    if (!r || !r.vodka_found) {
      chip.className = 'chip off';
      chip.innerHTML = '<span class="dot"></span>VODKA не найден — установка в игру недоступна';
      chip.title = 'Папка VODKA не найдена. Проверьте путь C:\\unreal_project\\VODKA или переменную KONCHELGA_VODKA_DIR.';
      return;
    }
    if (r.runtime_present) {
      chip.className = 'chip ok';
      chip.innerHTML = '<span class="dot"></span>VODKA на связи · Custom Radio установлен';
      chip.title = `VODKA: ${r.vodka_dir}\ncustom-radios: ${r.custom_radios_dir || '—'}\nСтанций в custom-radios: ${(r.installed || []).length}`;
    } else {
      chip.className = 'chip warn';
      chip.innerHTML = '<span class="dot"></span>VODKA найден · рантайм Custom Radio не установлен';
      chip.title = r.runtime_note || '';
    }
  }

  function renderStationList() {
    const list = els.stationList;
    if (!state.stations.length) { list.innerHTML = ''; return; }
    list.innerHTML = state.stations.map((s) => {
      const active = state.station && state.station.slug === s.slug;
      const icon = s.icon_url
        ? `<img src="${esc(s.icon_url)}" alt="">`
        : esc((s.name || '?').trim().charAt(0).toUpperCase());
      return `<button type="button" class="station-card${active ? ' active' : ''}" data-slug="${esc(s.slug)}" style="--c:${esc(s.color || '#ff3d81')}">
        <span class="sc-icon">${icon}</span>
        <span class="sc-info"><b>${esc(s.name)}</b><small>${s.track_count} трек(ов) · ${fmtLong(s.total_duration)}</small></span>
      </button>`;
    }).join('');
  }

  function showEmpty() {
    state.station = null;
    els.editor.classList.add('hidden');
    els.emptyState.classList.remove('hidden');
    els.stationList.innerHTML = '';
    stopPlayback();
  }

  function buildSwatches() {
    const wrap = els.swatches;
    wrap.innerHTML = '';
    PALETTE.forEach((c) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'swatch';
      b.style.background = c;
      b.dataset.color = c;
      b.title = c;
      wrap.appendChild(b);
    });
    const custom = document.createElement('label');
    custom.className = 'swatch-custom';
    custom.title = 'Свой цвет';
    const inp = document.createElement('input');
    inp.type = 'color';
    inp.id = 'st-color-custom';
    inp.value = '#ff3d81';
    custom.appendChild(inp);
    wrap.appendChild(custom);
  }

  function setSwatches(color) {
    const c = (color || '').toLowerCase();
    $$('.swatch', els.swatches).forEach((b) => b.classList.toggle('active', b.dataset.color === c));
    if (els.colorCustom) els.colorCustom.value = /^#[0-9a-f]{6}$/.test(c) ? c : '#ff3d81';
  }

  async function openStation(slug) {
    try {
      const d = await api(`/api/stations/${slug}`);
      if (state.station && state.station.slug !== slug) stopPlayback();
      state.station = d.station;
      state.lastStation = slug;
      localStorage.setItem('konchelga.lastStation', slug);
      state.format = (d.station.last_build && d.station.last_build.format) || 'ogg';
      els.emptyState.classList.add('hidden');
      els.editor.classList.remove('hidden');
      renderEditor();
      renderStationList();
    } catch (e) {
      toast(e.message, 'error');
    }
  }

  function updateStats() {
    const st = state.station;
    if (!st) return;
    els.statTracks.textContent = String(st.track_count);
    els.statDuration.textContent = fmtLong(st.total_duration);
    const b = st.last_build;
    els.statBuild.textContent = b ? 'собран' : 'не собран';
    els.statBuild.className = b ? 'good' : 'warn';
    const installed = !!(state.runtime && (state.runtime.installed || []).includes(st.station_dir_name));
    els.statInstalled.textContent = installed ? 'установлена' : 'не установлена';
    els.statInstalled.className = installed ? 'good' : 'warn';
  }

  function renderEditor() {
    const st = state.station;
    if (!st) return;
    els.editor.style.setProperty('--st', st.color || '#ff3d81');
    if (document.activeElement !== els.stName) els.stName.value = st.name || '';
    if (document.activeElement !== els.stTagline) els.stTagline.value = st.tagline || '';
    if (document.activeElement !== els.stGenre) els.stGenre.value = st.genre || '';
    if (document.activeElement !== els.stDescription) els.stDescription.value = st.description || '';
    setSwatches(st.color);

    if (st.icon_url) {
      els.iconDrop.classList.add('has-icon');
      els.iconImg.src = st.icon_url;
    } else {
      els.iconDrop.classList.remove('has-icon');
      els.iconImg.removeAttribute('src');
    }

    $$('#format-seg button').forEach((b) => b.classList.toggle('active', b.dataset.fmt === state.format));

    renderTracks();
    renderBuild();
    updateStats();
    updatePlayerUI();
  }

  function renderTracks() {
    const st = state.station;
    if (!st) return;
    const playing = state.playingId && !els.audio.paused;
    els.trackList.innerHTML = st.tracks.map((t, i) => {
      const cur = state.playingId === t.id;
      return `<li class="track${cur ? ' playing' : ''}" data-id="${esc(t.id)}" draggable="true">
        <span class="t-handle" title="Перетащите строку, чтобы изменить порядок">⋮⋮</span>
        <span class="t-num">${String(i + 1).padStart(2, '0')}</span>
        <button class="t-play" type="button" data-play title="Играть / пауза">${cur && playing ? '❚❚' : '▶'}</button>
        <div class="t-fields">
          <input class="t-title" data-field="title" maxlength="120" value="${esc(t.title || '')}" placeholder="Название трека" spellcheck="false" autocomplete="off">
          <input class="t-artist" data-field="artist" maxlength="120" value="${esc(t.artist || '')}" placeholder="Исполнитель" spellcheck="false" autocomplete="off">
        </div>
        <span class="t-dur">${fmtTime(t.duration)}</span>
        <div class="t-actions">
          <button type="button" data-act="up" title="Выше"${i === 0 ? ' disabled' : ''}>↑</button>
          <button type="button" data-act="down" title="Ниже"${i === st.tracks.length - 1 ? ' disabled' : ''}>↓</button>
          <button type="button" data-act="del" title="Удалить трек">✕</button>
        </div>
      </li>`;
    }).join('');
    els.trackEmpty.classList.toggle('hidden', st.tracks.length > 0);
  }

  function renderBuild() {
    const st = state.station;
    if (!st) return;
    const b = st.last_build;
    if (!b) {
      els.buildInfo.innerHTML = 'Пакет ещё не собирался. Нажмите «Собрать пакет» — студия сконвертирует треки и разложит пакет в <code>dist\\' + esc(st.slug) + '\\</code>.';
      els.btnDownload.classList.add('disabled');
      els.btnDownload.removeAttribute('href');
      return;
    }
    const warnings = (b.warnings || []).map((w) => `<div class="warn-line">⚠ ${esc(w)}</div>`).join('');
    els.buildInfo.innerHTML = `<b>Пакет собран</b> · ${esc(fmtDate(b.at))} · ${b.tracks} трек(ов) · ${esc(fmtLong(b.duration))} · ${esc(fmtSize(b.size_bytes))} · ${esc(String(b.format || '').toUpperCase())}<br>
      Папка: <code>dist\\${esc(st.slug)}\\</code><br>
      Для Custom Radio: <code>${esc(b.bbc_dir || '')}</code>${warnings}`;
    els.btnDownload.classList.remove('disabled');
    els.btnDownload.href = `/api/stations/${st.slug}/download`;
  }

  function setSaveState(kind) {
    clearTimeout(state.saveHideTimer);
    const el = els.saveState;
    el.classList.remove('show', 'saving');
    if (kind === 'saving') { el.textContent = 'Сохранение…'; el.classList.add('show', 'saving'); return; }
    if (kind === 'saved') {
      el.textContent = 'Сохранено ✓';
      el.classList.add('show');
      state.saveHideTimer = setTimeout(() => el.classList.remove('show'), 1800);
    }
  }

  // ------------------------------------------------------------------ station actions

  async function createStation(name) {
    const d = await api('/api/stations', { method: 'POST', json: { name } });
    await refreshStateQuiet();
    renderRuntime();
    renderStationList();
    await openStation(d.station.slug);
    toast(`Станция «${d.station.name}» создана`, 'ok');
  }

  async function promptNewStation() {
    const name = await showModal({ title: 'Новая станция', html: 'Как назовём станцию? Название можно поменять в любой момент.', input: true, placeholder: 'Например: Konchelga FM', okText: 'Создать' });
    if (!name) return;
    try { await createStation(name); } catch (e) { toast(e.message, 'error'); }
  }

  async function deleteStation() {
    const st = state.station;
    if (!st) return;
    const ok = await showModal({
      title: 'Удалить станцию?',
      html: `Станция <b>${esc(st.name)}</b> и все её треки (${st.track_count} шт.) будут удалены из <code>packs\\${esc(st.slug)}\\</code>.<br>Уже установленные в VODKA файлы это не удалит.`,
      okText: 'Удалить', danger: true,
    });
    if (!ok) return;
    try {
      stopPlayback();
      await api(`/api/stations/${st.slug}`, { method: 'DELETE' });
      state.station = null;
      await refreshStateQuiet();
      renderStationList();
      if (state.stations.length) await openStation(state.stations[0].slug);
      else showEmpty();
      toast('Станция удалена', 'ok');
    } catch (e) { toast(e.message, 'error'); }
  }

  async function saveMeta() {
    const st = state.station;
    if (!st) return;
    const name = els.stName.value.trim();
    if (!name) { setSaveState(''); return; }
    const fields = { name, tagline: els.stTagline.value.trim(), genre: els.stGenre.value.trim(), description: els.stDescription.value.trim() };
    try {
      const d = await api(`/api/stations/${st.slug}`, { method: 'PATCH', json: fields });
      if (state.station && state.station.slug === d.station.slug) {
        state.station = d.station;
        setSaveState('saved');
        updateStats();
        renderStationList();
      }
    } catch (e) { setSaveState(''); toast(e.message, 'error'); }
  }

  function onMetaInput() {
    if (!state.station) return;
    setSaveState('saving');
    clearTimeout(state.saveTimer);
    state.saveTimer = setTimeout(saveMeta, 550);
  }

  async function setColor(color) {
    const st = state.station;
    if (!st || !/^#[0-9a-f]{6}$/i.test(color)) return;
    try {
      const d = await api(`/api/stations/${st.slug}`, { method: 'PATCH', json: { color } });
      state.station = d.station;
      els.editor.style.setProperty('--st', d.station.color);
      setSwatches(d.station.color);
      renderStationList();
      updatePlayerUI();
    } catch (e) { toast(e.message, 'error'); }
  }

  // ------------------------------------------------------------------ tracks

  function trackById(id) {
    return state.station ? state.station.tracks.find((t) => t.id === id) : null;
  }

  async function moveTrack(id, delta) {
    const st = state.station;
    const i = st.tracks.findIndex((t) => t.id === id);
    const j = i + delta;
    if (i < 0 || j < 0 || j >= st.tracks.length) return;
    const ids = st.tracks.map((t) => t.id);
    [ids[i], ids[j]] = [ids[j], ids[i]];
    await saveOrder(ids);
  }

  async function saveOrder(ids) {
    const st = state.station;
    if (!st) return;
    try {
      const d = await api(`/api/stations/${st.slug}/order`, { method: 'POST', json: { ids } });
      state.station = d.station;
      renderTracks();
      renderBuild();
      updateStats();
    } catch (e) { toast(e.message, 'error'); }
  }

  async function deleteTrack(id) {
    const t = trackById(id);
    if (!t) return;
    const ok = await showModal({ title: 'Удалить трек?', html: `<b>${esc(t.title || t.original_name || 'Трек')}</b><br>Файл будет удалён из папки станции.`, okText: 'Удалить', danger: true });
    if (!ok) return;
    try {
      if (state.playingId === id) stopPlayback();
      const d = await api(`/api/stations/${state.station.slug}/tracks/${id}`, { method: 'DELETE' });
      state.station = d.station;
      renderEditor();
      renderStationList();
      toast('Трек удалён', 'ok');
    } catch (e) { toast(e.message, 'error'); }
  }

  async function onTrackFieldChange(input) {
    const li = input.closest('.track');
    const st = state.station;
    if (!li || !st) return;
    const id = li.dataset.id;
    const field = input.dataset.field;
    const value = input.value.trim();
    try {
      const d = await api(`/api/stations/${st.slug}/tracks/${id}`, { method: 'PATCH', json: { [field]: value } });
      const idx = state.station.tracks.findIndex((t) => t.id === id);
      if (idx >= 0) state.station.tracks[idx] = d.track;
      if (state.playingId === id) updatePlayerUI();
      setSaveState('saved');
    } catch (e) { toast(e.message, 'error'); }
  }

  // ------------------------------------------------------------------ uploads

  function walkEntry(entry, out) {
    return new Promise((resolve) => {
      if (entry.isFile) {
        entry.file((f) => { out.push(f); resolve(); }, () => resolve());
      } else if (entry.isDirectory) {
        const reader = entry.createReader();
        const readBatch = () => reader.readEntries(async (batch) => {
          if (!batch.length) { resolve(); return; }
          for (const e of batch) await walkEntry(e, out);
          readBatch();
        }, () => resolve());
        readBatch();
      } else { resolve(); }
    });
  }

  async function collectFiles(dataTransfer) {
    const items = dataTransfer.items ? Array.from(dataTransfer.items) : [];
    const entries = [];
    for (const it of items) {
      if (it.kind === 'file' && typeof it.webkitGetAsEntry === 'function') {
        const en = it.webkitGetAsEntry();
        if (en) entries.push(en);
      }
    }
    if (!entries.length) return Array.from(dataTransfer.files || []);
    const out = [];
    for (const en of entries) await walkEntry(en, out);
    return out;
  }

  async function uploadFiles(fileList) {
    if (state.uploadBusy || !state.station) return;
    const all = Array.from(fileList || []);
    const files = all.filter((f) => AUDIO_RE.test(f.name));
    const skipped = all.length - files.length;
    if (skipped > 0) toast(`Пропущено файлов не-аудио: ${skipped}`, 'warn');
    if (!files.length) { if (!skipped) toast('Среди файлов нет аудио', 'warn'); return; }

    state.uploadBusy = true;
    els.musicDrop.classList.add('busy');
    els.uploadProgress.classList.remove('hidden');
    let okCount = 0;
    const slug = state.station.slug;
    try {
      for (let i = 0; i < files.length; i++) {
        const f = files[i];
        const label = `Загрузка ${i + 1} из ${files.length}: ${f.name}`;
        els.uploadLabel.textContent = label;
        els.uploadBar.style.width = '0%';
        try {
          const d = await uploadWithProgress(`/api/stations/${slug}/tracks?filename=${encodeURIComponent(f.name)}`, f, (p) => {
            const pct = Math.round(p * 100);
            els.uploadBar.style.width = `${pct}%`;
            els.uploadLabel.textContent = `${label} — ${pct}%`;
          });
          if (state.station && state.station.slug === slug) {
            state.station = d.station;
            renderEditor();
          }
          okCount++;
        } catch (err) {
          toast(`«${f.name}»: ${err.message}`, 'error', 6000);
        }
      }
    } finally {
      state.uploadBusy = false;
      els.musicDrop.classList.remove('busy');
      els.uploadProgress.classList.add('hidden');
      els.uploadBar.style.width = '0%';
    }
    if (okCount) {
      toast(`Добавлено треков: ${okCount}`, 'ok');
      await refreshStateQuiet();
      renderStationList();
    }
  }

  async function uploadIcon(file) {
    if (!file || !state.station) return;
    if (!IMAGE_RE.test(file.name)) { toast('Нужна картинка: PNG, JPG, WEBP, BMP или GIF', 'warn'); return; }
    try {
      const d = await uploadWithProgress(`/api/stations/${state.station.slug}/icon?filename=${encodeURIComponent(file.name)}`, file, () => {});
      state.station = d.station;
      renderEditor();
      renderStationList();
      toast('Картинка станции обновлена', 'ok');
    } catch (e) { toast(e.message, 'error'); }
  }

  // ------------------------------------------------------------------ build / install

  function setBtnBusy(btn, busy, text) {
    btn.disabled = busy;
    btn.textContent = text;
  }

  async function doBuild() {
    if (state.building || !state.station) return;
    state.building = true;
    setBtnBusy(els.btnBuild, true, 'Сборка…');
    try {
      const d = await api(`/api/stations/${state.station.slug}/build`, { method: 'POST', json: { format: state.format } });
      state.station = d.station;
      renderEditor();
      await refreshStateQuiet();
      renderStationList();
      const b = d.build;
      toast(`Пакет собран: ${b.tracks} трек(ов), ${fmtSize(b.size_bytes)}`, 'ok');
      if (b.warnings && b.warnings.length) toast(b.warnings.join(' '), 'warn', 6500);
    } catch (e) {
      toast(e.message, 'error', 6500);
    } finally {
      state.building = false;
      setBtnBusy(els.btnBuild, false, 'Собрать пакет');
    }
  }

  async function doInstall() {
    if (!state.station) return;
    setBtnBusy(els.btnInstall, true, 'Установка…');
    try {
      const d = await api(`/api/stations/${state.station.slug}/install`, { method: 'POST', json: {} });
      state.station = d.station;
      await refreshStateQuiet();
      renderRuntime();
      renderEditor();
      renderStationList();
      const inst = d.install;
      if (inst.note) {
        await showModal({
          title: 'Файлы станции установлены',
          html: `Станция: <b>${esc(state.station.name)}</b><br>Куда: <code>${esc(inst.dest_dir)}</code><br><br>${esc(inst.note)}`,
          okText: 'Понятно', hideCancel: true,
        });
      } else {
        toast(`Станция «${state.station.name}» установлена в игру`, 'ok');
      }
    } catch (e) {
      toast(e.message, 'error', 6500);
    } finally {
      setBtnBusy(els.btnInstall, false, 'Установить в игру');
    }
  }

  // ------------------------------------------------------------------ player

  function stopPlayback() {
    els.audio.pause();
    els.audio.removeAttribute('src');
    try { els.audio.load(); } catch (e) { /* ignore */ }
    state.playingId = null;
    updatePlayerUI();
    renderTracksSafe();
  }

  function renderTracksSafe() {
    if (state.station) renderTracks();
  }

  function updatePlayerUI() {
    const st = state.station;
    const t = trackById(state.playingId);
    if (!t) {
      els.playerTitle.textContent = 'Ничего не играет';
      els.playerArtist.textContent = 'Нажмите ▶ на треке в плейлисте';
      els.playerArt.innerHTML = '♪';
      els.plPlay.textContent = '▶';
      els.plCur.textContent = '0:00';
      els.plDur.textContent = '0:00';
      els.plFill.style.width = '0%';
      return;
    }
    els.playerTitle.textContent = t.title || 'Без названия';
    els.playerArtist.textContent = t.artist ? `${t.artist}${st && st.name ? ' · ' + st.name : ''}` : (st ? st.name : '');
    if (st && st.icon_url) els.playerArt.innerHTML = `<img src="${esc(st.icon_url)}" alt="">`;
    else els.playerArt.textContent = '♪';
  }

  function syncPlayButtons() {
    const playing = !els.audio.paused && !els.audio.ended;
    els.plPlay.textContent = playing ? '❚❚' : '▶';
    $$('.track', els.trackList).forEach((li) => {
      const cur = li.dataset.id === state.playingId;
      li.classList.toggle('playing', cur);
      const btn = li.querySelector('.t-play');
      if (btn) btn.textContent = cur && playing ? '❚❚' : '▶';
    });
  }

  function playTrack(id, autoplay = true) {
    const st = state.station;
    const t = trackById(id);
    if (!st || !t) return;
    state.playingId = id;
    els.audio.src = `/api/stations/${st.slug}/tracks/${id}/audio?v=${encodeURIComponent(st.updated || Date.now())}`;
    els.audio.load();
    if (autoplay) {
      els.audio.play().catch((err) => toast('Не удалось воспроизвести: ' + err.message, 'error'));
    }
    updatePlayerUI();
    renderTracks();
    syncPlayButtons();
  }

  function toggleTrack(id) {
    if (state.playingId === id) {
      if (els.audio.paused) els.audio.play().catch((err) => toast('Не удалось воспроизвести: ' + err.message, 'error'));
      else els.audio.pause();
    } else {
      playTrack(id, true);
    }
  }

  function nextTrack(dir) {
    const st = state.station;
    if (!st || !st.tracks.length) return;
    let i = st.tracks.findIndex((t) => t.id === state.playingId);
    if (i < 0) i = dir > 0 ? -1 : 0;
    const n = (i + dir + st.tracks.length) % st.tracks.length;
    playTrack(st.tracks[n].id, true);
  }

  // ------------------------------------------------------------------ events

  function bindEvents() {
    // modal
    els.modalOk.addEventListener('click', modalOk);
    els.modalCancel.addEventListener('click', () => closeModal(null));
    els.modal.addEventListener('mousedown', (e) => { if (e.target === els.modal) closeModal(null); });
    els.modalInput.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); modalOk(); } });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !els.modal.classList.contains('hidden')) closeModal(null);
    });

    // station list
    els.stationList.addEventListener('click', (e) => {
      const card = e.target.closest('.station-card');
      if (!card) return;
      if (state.station && state.station.slug === card.dataset.slug) return;
      openStation(card.dataset.slug);
    });
    els.btnNewStation.addEventListener('click', promptNewStation);
    els.createForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const name = els.createName.value.trim();
      if (!name) { els.createName.focus(); return; }
      try { await createStation(name); els.createName.value = ''; } catch (err) { toast(err.message, 'error'); }
    });

    // meta fields
    [els.stName, els.stTagline, els.stGenre, els.stDescription].forEach((inp) => {
      inp.addEventListener('input', onMetaInput);
      inp.addEventListener('blur', () => { clearTimeout(state.saveTimer); saveMeta(); });
      inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') inp.blur(); });
    });

    // color
    els.swatches.addEventListener('click', (e) => {
      const b = e.target.closest('.swatch');
      if (b) setColor(b.dataset.color);
    });
    els.colorCustom = $('#st-color-custom');
    if (els.colorCustom) {
      let colorTimer = null;
      els.colorCustom.addEventListener('input', () => {
        const c = els.colorCustom.value;
        els.editor.style.setProperty('--st', c);
        clearTimeout(colorTimer);
        colorTimer = setTimeout(() => setColor(c), 250);
      });
    }

    // icon drop / click
    els.iconDrop.addEventListener('click', () => els.fileIcon.click());
    els.fileIcon.addEventListener('change', () => {
      if (els.fileIcon.files && els.fileIcon.files[0]) uploadIcon(els.fileIcon.files[0]);
      els.fileIcon.value = '';
    });
    bindDropZone(els.iconDrop);
    bindDropZone(els.musicDrop);
    els.btnAddFiles.addEventListener('click', () => els.fileMusic.click());
    els.fileMusic.addEventListener('change', () => {
      if (els.fileMusic.files && els.fileMusic.files.length) uploadFiles(els.fileMusic.files);
      els.fileMusic.value = '';
    });

    // global drag guards (don't let the browser open dropped files)
    window.addEventListener('dragover', (e) => e.preventDefault());
    window.addEventListener('drop', (e) => {
      e.preventDefault();
      const inside = e.target.closest && e.target.closest('.music-drop, .icon-drop');
      if (!inside && e.dataTransfer && e.dataTransfer.types && Array.from(e.dataTransfer.types).includes('Files')) {
        toast('Перетащите музыку в область плейлиста, а картинку — на квадрат станции', '', 3200);
      }
    });

    // track list: clicks, edits
    els.trackList.addEventListener('click', (e) => {
      const li = e.target.closest('.track');
      if (!li) return;
      const id = li.dataset.id;
      const playBtn = e.target.closest('[data-play]');
      if (playBtn) { toggleTrack(id); return; }
      const act = e.target.closest('[data-act]');
      if (act) {
        const a = act.dataset.act;
        if (a === 'up') moveTrack(id, -1);
        else if (a === 'down') moveTrack(id, 1);
        else if (a === 'del') deleteTrack(id);
      }
    });
    els.trackList.addEventListener('change', (e) => {
      const inp = e.target.closest('input[data-field]');
      if (inp) onTrackFieldChange(inp);
    });
    els.trackList.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && e.target.matches('input[data-field]')) { e.preventDefault(); e.target.blur(); }
    });

    // track reorder via HTML5 drag & drop
    els.trackList.addEventListener('dragstart', (e) => {
      const li = e.target.closest('.track');
      if (!li) return;
      dragTrackId = li.dataset.id;
      li.classList.add('dragging-row');
      e.dataTransfer.effectAllowed = 'move';
      try { e.dataTransfer.setData('text/plain', dragTrackId); } catch (err) { /* IE */ }
    });
    els.trackList.addEventListener('dragend', (e) => {
      const li = e.target.closest('.track');
      if (li) li.classList.remove('dragging-row');
      clearDragMarks();
      dragTrackId = null;
    });
    els.trackList.addEventListener('dragover', (e) => {
      if (!dragTrackId) return;
      const li = e.target.closest('.track');
      if (!li) return;
      e.preventDefault();
      e.dataTransfer.dropEffect = 'move';
      clearDragMarks();
      if (li.dataset.id === dragTrackId) return;
      const rect = li.getBoundingClientRect();
      const after = e.clientY > rect.top + rect.height / 2;
      li.classList.add(after ? 'drag-over-bottom' : 'drag-over-top');
    });
    els.trackList.addEventListener('drop', async (e) => {
      if (!dragTrackId) return;
      const li = e.target.closest('.track');
      if (!li) return;
      e.preventDefault();
      e.stopPropagation();
      const rect = li.getBoundingClientRect();
      const after = e.clientY > rect.top + rect.height / 2;
      const targetId = li.dataset.id;
      const moving = dragTrackId;
      clearDragMarks();
      dragTrackId = null;
      if (targetId === moving) return;
      const ids = state.station.tracks.map((t) => t.id).filter((id) => id !== moving);
      let idx = ids.indexOf(targetId);
      if (idx < 0) idx = ids.length; else if (after) idx += 1;
      ids.splice(idx, 0, moving);
      if (ids.join() === state.station.tracks.map((t) => t.id).join()) return;
      await saveOrder(ids);
    });

    // format seg
    $('#format-seg').addEventListener('click', (e) => {
      const b = e.target.closest('button[data-fmt]');
      if (!b) return;
      state.format = b.dataset.fmt;
      $$('#format-seg button').forEach((x) => x.classList.toggle('active', x === b));
    });

    // build / install / download / delete
    els.btnBuild.addEventListener('click', doBuild);
    els.btnInstall.addEventListener('click', doInstall);
    els.btnDownload.addEventListener('click', (e) => { if (els.btnDownload.classList.contains('disabled')) e.preventDefault(); });
    els.btnDeleteStation.addEventListener('click', deleteStation);

    // open folders
    $$('[data-open-folder]').forEach((b) => b.addEventListener('click', async () => {
      try { await api('/api/open-folder', { method: 'POST', json: { which: b.dataset.openFolder } }); }
      catch (e) { toast(e.message, 'error'); }
    }));

    // player
    els.plPlay.addEventListener('click', () => {
      if (!state.playingId) {
        const first = state.station && state.station.tracks[0];
        if (first) playTrack(first.id, true);
        return;
      }
      if (els.audio.paused) els.audio.play().catch((err) => toast('Не удалось воспроизвести: ' + err.message, 'error'));
      else els.audio.pause();
    });
    els.plPrev.addEventListener('click', () => {
      if (els.audio.currentTime > 3) { els.audio.currentTime = 0; return; }
      nextTrack(-1);
    });
    els.plNext.addEventListener('click', () => nextTrack(1));
    els.plProgress.addEventListener('click', (e) => {
      const rect = els.plProgress.getBoundingClientRect();
      const ratio = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
      if (isFinite(els.audio.duration) && els.audio.duration > 0) els.audio.currentTime = ratio * els.audio.duration;
    });
    els.plVol.addEventListener('input', () => {
      els.audio.volume = Number(els.plVol.value);
      localStorage.setItem('konchelga.volume', els.plVol.value);
    });

    // audio events
    els.audio.addEventListener('play', syncPlayButtons);
    els.audio.addEventListener('pause', syncPlayButtons);
    els.audio.addEventListener('ended', () => nextTrack(1));
    els.audio.addEventListener('timeupdate', () => {
      const cur = els.audio.currentTime || 0;
      const dur = isFinite(els.audio.duration) ? els.audio.duration : (trackById(state.playingId) || {}).duration || 0;
      els.plCur.textContent = fmtTime(cur);
      els.plDur.textContent = fmtTime(dur);
      els.plFill.style.width = dur > 0 ? `${Math.min(100, (cur / dur) * 100)}%` : '0%';
    });
    els.audio.addEventListener('loadedmetadata', () => {
      els.plDur.textContent = fmtTime(isFinite(els.audio.duration) ? els.audio.duration : 0);
    });
  }

  function clearDragMarks() {
    $$('.track.drag-over-top, .track.drag-over-bottom', els.trackList).forEach((li) => li.classList.remove('drag-over-top', 'drag-over-bottom'));
  }

  function bindDropZone(zone) {
    let depth = 0;
    zone.addEventListener('dragenter', (e) => {
      if (dragTrackId) return;
      e.preventDefault();
      depth++;
      zone.classList.add('dragging');
    });
    zone.addEventListener('dragover', (e) => {
      if (dragTrackId) return;
      e.preventDefault();
      e.dataTransfer.dropEffect = 'copy';
      zone.classList.add('dragging');
    });
    zone.addEventListener('dragleave', (e) => {
      depth = Math.max(0, depth - 1);
      if (depth === 0 || !zone.contains(e.relatedTarget)) { depth = 0; zone.classList.remove('dragging'); }
    });
    zone.addEventListener('drop', (e) => {
      if (dragTrackId) return;
      e.preventDefault();
      e.stopPropagation();
      depth = 0;
      zone.classList.remove('dragging');
      const dt = e.dataTransfer;
      if (!dt) return;
      const filesPromise = collectFiles(dt); // must start synchronously while items are valid
      filesPromise.then((files) => onDropFiles(zone, files));
    });
    function onDropFiles(z, files) {
      if (z === els.musicDrop) uploadFiles(files);
      else if (z === els.iconDrop) {
        const img = files.find((f) => IMAGE_RE.test(f.name));
        if (!img) { toast('Нужна картинка: PNG, JPG, WEBP, BMP или GIF', 'warn'); return; }
        uploadIcon(img);
      }
    }
  }

  // ------------------------------------------------------------------ boot

  async function init() {
    const ids = ['runtimeChip', 'stationList', 'btnNewStation', 'emptyState', 'editor', 'iconDrop', 'iconImg', 'stName', 'stTagline', 'stGenre', 'stDescription', 'swatches', 'saveState', 'statTracks', 'statDuration', 'statBuild', 'statInstalled', 'btnDeleteStation', 'musicDrop', 'uploadProgress', 'uploadBar', 'uploadLabel', 'btnAddFiles', 'fileMusic', 'fileIcon', 'trackList', 'trackEmpty', 'formatSeg', 'buildInfo', 'btnBuild', 'btnInstall', 'btnDownload', 'playerTitle', 'playerArtist', 'playerArt', 'plPrev', 'plPlay', 'plNext', 'plProgress', 'plFill', 'plCur', 'plDur', 'plVol', 'audio', 'toasts', 'modal', 'modalTitle', 'modalText', 'modalInput', 'modalOk', 'modalCancel', 'createForm', 'createName'];
    ids.forEach((id) => {
      let domId = id;
      if (id === 'fileMusic') domId = 'file-input-music';
      else if (id === 'fileIcon') domId = 'file-input-icon';
      else domId = id.replace(/[A-Z]/g, (m) => '-' + m.toLowerCase());
      els[id] = document.getElementById(domId);
      if (!els[id]) console.warn('[konchelga] element not found: #' + domId);
    });

    buildSwatches();
    els.colorCustom = $('#st-color-custom');

    const savedVol = localStorage.getItem('konchelga.volume');
    if (savedVol !== null) { els.plVol.value = savedVol; els.audio.volume = Number(savedVol); }
    else els.audio.volume = Number(els.plVol.value);

    bindEvents();

    try {
      await refreshState();
    } catch (e) {
      toast('Не удалось загрузить состояние студии: ' + e.message, 'error', 6000);
    }
    renderRuntime();
    renderStationList();

    const exists = state.stations.find((s) => s.slug === state.lastStation);
    const slug = exists ? state.lastStation : (state.stations[0] && state.stations[0].slug);
    if (slug) await openStation(slug);
    else showEmpty();
  }

  document.addEventListener('DOMContentLoaded', init);
})();

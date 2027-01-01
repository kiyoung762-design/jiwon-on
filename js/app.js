/* 「지원ON」 앱 로직 — 화면 전환, 1분 진단 마법사, 매칭 결과, 전체 검색, 즐겨찾기, 상세 시트.
 * 모든 데이터는 js/data.js(2027-01-01 확인)이며, 외부 서버로 아무것도 보내지 않습니다. */
(function () {
  'use strict';

  const DATA = window.JIWON_DATA;
  const ENGINE = window.JIWON_ENGINE;
  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.prototype.slice.call((root || document).querySelectorAll(sel));

  const LS_FAV = 'jiwonon_favs_v1';
  const LS_PROFILE = 'jiwonon_profile_v1';
  const LS_CHECKS = 'jiwonon_checks_v1';

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function readLS(key, fallback) {
    try {
      const v = localStorage.getItem(key);
      return v ? JSON.parse(v) : fallback;
    } catch (e) { return fallback; }
  }
  function writeLS(key, val) {
    try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) { /* 저장 불가 시 무시 */ }
  }

  /* ── 상태 ── */
  const state = {
    view: 'home',
    step: 0,
    profile: Object.assign({ region: '', tenure: '', concerns: [], age: '', ind: '' }, readLS(LS_PROFILE, {})),
    results: [],
    resultLimit: 12,
    all: { q: '', type: '', region: '', tenure: '', limit: 20 },
    favs: readLS(LS_FAV, []),
    checks: readLS(LS_CHECKS, {}),
    sheetId: null
  };
  if (!Array.isArray(state.profile.concerns)) state.profile.concerns = [];

  const TYPE_CLASS = {
    '자금·융자': 'b-win', '보조금·바우처': 'b-sub', '보증': 'b-boh', '고용·보험': 'b-job',
    '폐업·재기': 'b-close', '세제': 'b-tax', '컨설팅': 'b-con', '공식창구': 'b-hub'
  };
  function typeBadge(t) {
    return '<span class="badge type ' + (TYPE_CLASS[t] || '') + '">' + esc(t) + '</span>';
  }
  function isSoon(p) {
    return /예정|추후|확인/.test(p.status || '');
  }
  function statusBadge(p) {
    return '<span class="badge status' + (isSoon(p) ? ' soon' : '') + '">' + esc(p.status || '') + '</span>';
  }
  function isFav(id) { return state.favs.indexOf(id) !== -1; }
  function toggleFav(id) {
    const i = state.favs.indexOf(id);
    if (i === -1) state.favs.push(id); else state.favs.splice(i, 1);
    writeLS(LS_FAV, state.favs);
    $$('[data-fav="' + id + '"]').forEach((b) => {
      b.classList.toggle('on', isFav(id));
      b.setAttribute('aria-pressed', isFav(id) ? 'true' : 'false');
      b.innerHTML = isFav(id) ? '★' : '☆';
    });
    if (state.view === 'favs') renderFavs();
    toast(isFav(id) ? '즐겨찾기에 저장했습니다' : '즐겨찾기에서 뺐습니다');
  }

  let toastTimer = null;
  function toast(msg) {
    const el = $('#toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove('show'), 1800);
  }

  /* ── 화면 전환 ── */
  const VIEWS = ['home', 'diagnose', 'results', 'all', 'broker', 'favs'];
  function go(view, opts) {
    opts = opts || {};
    if (VIEWS.indexOf(view) === -1) view = 'home';
    state.view = view;
    VIEWS.forEach((v) => {
      const el = $('#view-' + v);
      if (el) el.hidden = (v !== view);
    });
    $$('.nav-item').forEach((b) => {
      const on = (b.getAttribute('data-nav') === view) ||
        (view === 'results' && b.getAttribute('data-nav') === 'diagnose');
      b.classList.toggle('on', on);
    });
    if (!opts.noHash && location.hash !== '#/' + view) {
      history.pushState(null, '', '#/' + view);
    }
    window.scrollTo({ top: 0, behavior: 'auto' });
    if (view === 'results') renderResults();
    if (view === 'all') renderAll();
    if (view === 'favs') renderFavs();
    if (view === 'diagnose') renderWizard();
  }

  /* ── 홈 ── */
  function renderHome() {
    $('#statCount').textContent = DATA.programs.length;
    const counts = {};
    DATA.types.forEach((t) => { counts[t] = 0; });
    DATA.programs.forEach((p) => { counts[p.type] = (counts[p.type] || 0) + 1; });
    $('#typeGrid').innerHTML = DATA.types.map((t) =>
      '<button type="button" class="type-tile" data-type="' + esc(t) + '">' +
        '<b>' + esc(t) + '</b><span>' + counts[t] + '건</span>' +
      '</button>'
    ).join('');
    $$('#typeGrid .type-tile').forEach((b) => {
      b.addEventListener('click', () => {
        state.all.type = b.getAttribute('data-type');
        state.all.q = ''; state.all.region = ''; state.all.tenure = ''; state.all.limit = 20;
        $('#allSearch').value = '';
        $('#allRegion').value = ''; $('#allTenure').value = '';
        syncFilterChips();
        go('all');
      });
    });
  }

  /* ── 진단 마법사 ── */
  const STEPS = [
    {
      key: 'region', q: '어디에서 사업하고 계세요?', desc: '시·군·구가 아니라 시도만 고르면 됩니다. 지역 전용 지원도 함께 찾아드립니다.',
      type: 'single', skipLabel: '전국 사업만 볼게요',
      options: () => [{ code: '', label: '전국 공통', desc: '지역 무관 지원제도' }].concat(
        DATA.regions.map((r) => ({ code: r.code, label: r.name, desc: r.code === '전남광주' ? '구 광주·전남 포함' : '' }))
      )
    },
    {
      key: 'tenure', q: '사업한 지 얼마나 됐어요?', desc: '업력이 있어도 받을 수 있는 지원이 많습니다. 폐업·재기는 따로 고르세요.',
      type: 'single', skipLabel: '잘 모르겠어요',
      options: () => DATA.tenures.map((t) => ({
        code: t.code, label: t.label,
        desc: { pre: '사업자등록 전', lt1: '1년 안', '1to3': '1년~3년', '3to7': '3년~7년', '7plus': '7년 이상', closed: '폐업·재기' }[t.code] || ''
      }))
    },
    {
      key: 'concerns', q: '지금 가장 큰 고민은 무엇인가요?', desc: '여러 개 고를 수 있어요. 고민에 맞는 지원을 위로 올려 드립니다.',
      type: 'multi', skipLabel: '해당 없음',
      options: () => DATA.concerns.map((c) => ({ code: c.code, label: c.label, emoji: c.emoji }))
    },
    {
      key: 'age', q: '대표님 연령대는요?', desc: '청년 전용 지원(안심보험·청년 특례보증 등)을 구분하기 위해 씁니다.',
      type: 'single', skipLabel: '상관없어요',
      options: () => DATA.ages.map((a) => ({ code: a.code === 'all' ? '' : a.code, label: a.label, desc: a.code === 'youth' ? '만 39세 이하' : a.code === 'mid' ? '만 40세 이상' : '' }))
    },
    {
      key: 'ind', q: '어떤 업종인가요?', desc: '제조·소공인 전용 지원(스마트제조 등)을 구분합니다.',
      type: 'single', skipLabel: '상관없어요',
      options: () => DATA.industries.map((i) => ({
        code: i.code, label: i.label,
        desc: { food: '음식점·카페·숙박', retail: '마트·의류·온라인 판매', mfg: '공장·공방·소공인', service: '미용·세탁·학원·수리', other: '그 밖의 업종' }[i.code] || ''
      }))
    }
  ];

  function renderWizard() {
    const step = STEPS[state.step];
    $('#wizLabel').textContent = (state.step + 1) + ' / ' + STEPS.length;
    $('#wizBars').innerHTML = STEPS.map((_, i) => '<i class="' + (i <= state.step ? 'on' : '') + '"></i>').join('');
    const opts = step.options();
    const cur = state.profile[step.key];
    const cols = step.type === 'multi' ? 'opt-grid' : (opts.length <= 6 ? 'opt-grid' : 'opt-grid');
    let html = '<div class="wiz-q">' + esc(step.q) + '</div><div class="wiz-desc">' + esc(step.desc) + '</div>';
    html += '<div class="' + cols + '" role="group" aria-label="' + esc(step.q) + '">';
    opts.forEach((o) => {
      let sel = false;
      if (step.type === 'multi') sel = cur.indexOf(o.code) !== -1;
      else sel = (cur || '') === o.code;
      html += '<button type="button" class="opt' + (sel ? ' sel' : '') + '" data-opt="' + esc(o.code) + '" aria-pressed="' + (sel ? 'true' : 'false') + '">' +
        '<b>' + (o.emoji ? o.emoji + ' ' : '') + esc(o.label) + '</b>' +
        (o.desc ? '<span>' + esc(o.desc) + '</span>' : '') +
        '</button>';
    });
    html += '</div>';
    $('#wizCard').innerHTML = html;

    $$('#wizCard .opt').forEach((b) => {
      b.addEventListener('click', () => {
        const code = b.getAttribute('data-opt');
        if (step.type === 'multi') {
          const arr = state.profile.concerns;
          const i = arr.indexOf(code);
          if (i === -1) arr.push(code); else arr.splice(i, 1);
          b.classList.toggle('sel', i === -1);
          b.setAttribute('aria-pressed', i === -1 ? 'true' : 'false');
          saveProfile();
        } else {
          state.profile[step.key] = code;
          saveProfile();
          $$('#wizCard .opt').forEach((x) => {
            x.classList.toggle('sel', x === b);
            x.setAttribute('aria-pressed', x === b ? 'true' : 'false');
          });
        }
      });
    });

    $('#wizPrev').disabled = state.step === 0;
    $('#wizNext').textContent = state.step === STEPS.length - 1 ? '매칭 결과 보기 →' : '다음 →';
    $('#wizSkip').textContent = step.skipLabel + ' (건너뛰기)';
  }

  function saveProfile() {
    writeLS(LS_PROFILE, state.profile);
  }

  function nextStep() {
    if (state.step < STEPS.length - 1) {
      state.step += 1;
      renderWizard();
    } else {
      runMatch();
    }
  }
  function prevStep() {
    if (state.step > 0) { state.step -= 1; renderWizard(); }
  }
  function skipStep() {
    const step = STEPS[state.step];
    if (step.type === 'multi') state.profile.concerns = [];
    else state.profile[step.key] = '';
    saveProfile();
    nextStep();
  }

  function runMatch() {
    saveProfile();
    state.results = ENGINE.match(state.profile);
    state.resultLimit = 12;
    go('results');
  }

  /* ── 결과 ── */
  function profileChipsHtml() {
    const p = state.profile;
    const chips = [];
    chips.push('<span class="pc' + (p.region ? '' : ' gold') + '">' + esc(p.region ? ENGINE.regionLabel(p.region) : '전국 공통') + '</span>');
    if (p.tenure) chips.push('<span class="pc">업력 ' + esc(ENGINE.tenureLabel(p.tenure)) + '</span>');
    (p.concerns || []).forEach((c) => chips.push('<span class="pc gold">' + esc(ENGINE.concernLabel(c)) + '</span>'));
    if (p.age && p.age !== 'all') chips.push('<span class="pc">' + esc(ENGINE.ageLabel(p.age)) + '</span>');
    if (p.ind && p.ind !== 'all') chips.push('<span class="pc">' + esc(ENGINE.industryLabel(p.ind)) + '</span>');
    return chips.join('');
  }

  function cardHtml(p, i, reasons, opts) {
    opts = opts || {};
    const rank = opts.rank ? '<div class="rank' + (i < 3 ? ' r' + (i + 1) : '') + '">' + (i + 1) + '</div>' : '';
    const fav = isFav(p.id);
    const whyReason = reasons && reasons.length ? '<div class="small muted" style="margin-top:-3px">' + esc(reasons.slice(0, 3).join(' · ')) + '</div>' : '';
    const top = i < 3 && opts.rank ? ' top' : '';
    return '<article class="result-card' + top + '" data-card="' + esc(p.id) + '">' +
      '<div class="result-top">' + rank +
        '<div style="flex:1;min-width:0">' +
          '<div class="result-title">' + esc(p.title) + '</div>' +
          '<div class="result-org">' + esc(p.org) + '</div>' +
        '</div>' +
        '<button type="button" class="star-btn' + (fav ? ' on' : '') + '" data-fav="' + esc(p.id) + '" aria-pressed="' + (fav ? 'true' : 'false') + '" aria-label="즐겨찾기">' + (fav ? '★' : '☆') + '</button>' +
      '</div>' +
      '<div class="result-meta">' + typeBadge(p.type) + statusBadge(p) + (p.region !== '전국' ? '<span class="chip gold" style="padding:2px 8px;font-size:10.5px">' + esc(ENGINE.regionLabel(p.region[0])) + '</span>' : '') + '</div>' +
      (opts.rank ? '<div class="why"><span class="q">✔</span><span>' + esc(p.why) + '</span></div>' + whyReason : '') +
      '<p class="result-sum">' + esc(p.summary) + '</p>' +
      '<div class="result-actions">' +
        '<a class="btn btn-sm btn-primary" href="' + esc(p.url) + '" target="_blank" rel="noopener noreferrer">공식 신청 링크 열기 ↗</a>' +
        (p.phone ? '<a class="btn btn-sm btn-ghost" href="tel:' + esc(p.phone.replace(/[^0-9]/g, '')) + '" aria-label="' + esc(p.phone) + ' 전화">📞 ' + esc(p.phone) + '</a>' : '') +
      '</div>' +
      '<button type="button" class="detail-toggle" data-detail="' + esc(p.id) + '">대상·준비서류·문의처 자세히 보기 ›</button>' +
    '</article>';
  }

  function renderResults() {
    const list = state.results;
    $('#resCount').textContent = list.length;
    $('#resProfile').innerHTML = profileChipsHtml();
    const hasCond = state.profile.tenure || (state.profile.concerns || []).length || state.profile.age || state.profile.ind || state.profile.region;
    $('#resSummary').textContent = hasCond
      ? '선택하신 조건에 맞는 지원제도를 점수순으로 정리했습니다. 1~3순위부터 확인하고, 공식 링크에서 공고문을 꼭 다시 확인하세요.'
      : '조건을 고르지 않아 전체 지원제도를 보여드립니다. &ldquo;조건 수정&rdquo;에서 지역·업력·고민을 고르면 더 정확해집니다.';

    const wrap = $('#resList');
    if (!list.length) {
      wrap.innerHTML = '<div class="empty"><b>조건에 맞는 제도가 없습니다</b>조건을 조금 넓혀 다시 찾아보세요. (예: 업력 건너뛰기)</div>';
      $('#resMoreWrap').innerHTML = '';
      return;
    }
    const shown = list.slice(0, state.resultLimit);
    wrap.innerHTML = shown.map((it, i) => cardHtml(it.p, i, it.reasons, { rank: true })).join('');
    bindCards(wrap);
    $('#resMoreWrap').innerHTML = list.length > shown.length
      ? '<button type="button" class="btn btn-ghost btn-sm" id="resMoreBtn">더 보기 (' + (list.length - shown.length) + '건)</button>'
      : '';
    const mb = $('#resMoreBtn');
    if (mb) mb.addEventListener('click', () => { state.resultLimit += 12; renderResults(); });
  }

  function bindCards(root) {
    $$('[data-fav]', root).forEach((b) => b.addEventListener('click', (ev) => {
      ev.stopPropagation();
      toggleFav(b.getAttribute('data-fav'));
    }));
    $$('[data-detail]', root).forEach((b) => b.addEventListener('click', () => openSheet(b.getAttribute('data-detail'))));
  }

  /* ── 전체 목록 ── */
  function syncFilterChips() {
    $('#allTypeFilters').innerHTML = ['전체'].concat(DATA.types).map((t) => {
      const val = t === '전체' ? '' : t;
      return '<button type="button" class="fchip' + (state.all.type === val ? ' on' : '') + '" data-ft="' + esc(val) + '">' + esc(t) + '</button>';
    }).join('');
    $$('#allTypeFilters .fchip').forEach((b) => b.addEventListener('click', () => {
      state.all.type = b.getAttribute('data-ft');
      state.all.limit = 20;
      syncFilterChips();
      renderAll();
    }));
  }

  function filteredPrograms() {
    const f = state.all;
    const q = (f.q || '').trim().toLowerCase();
    const list = DATA.programs.filter((p) => {
      if (f.type && p.type !== f.type) return false;
      if (f.region && p.region !== '전국' && p.region.indexOf(f.region) === -1) return false;
      if (f.tenure && p.tenure.indexOf('all') === -1 && p.tenure.indexOf(f.tenure) === -1) return false;
      if (q) {
        const hay = (p.title + ' ' + p.org + ' ' + p.summary + ' ' + p.target + ' ' + p.type + ' ' + p.status).toLowerCase();
        const words = q.split(/\s+/);
        for (let i = 0; i < words.length; i++) { if (hay.indexOf(words[i]) === -1) return false; }
      }
      return true;
    });
    /* 지역·업력 필터를 고르면 그 지역·업력 전용 제도를 먼저 보여준다 */
    if (f.region || f.tenure) {
      list.sort((a, b) => {
        const ra = (f.region && a.region !== '전국') ? 0 : 1;
        const rb = (f.region && b.region !== '전국') ? 0 : 1;
        if (ra !== rb) return ra - rb;
        const ta = (f.tenure && a.tenure.indexOf('all') === -1) ? 0 : 1;
        const tb = (f.tenure && b.tenure.indexOf('all') === -1) ? 0 : 1;
        return ta - tb;
      });
    }
    return list;
  }

  function renderAll() {
    const list = filteredPrograms();
    $('#allCountTop').textContent = '총 ' + DATA.programs.length + '건 · 확인일 ' + DATA.checked;
    $('#allCount').innerHTML = '조건에 맞는 제도 <b>' + list.length + '</b>건';
    const wrap = $('#allList');
    if (!list.length) {
      wrap.innerHTML = '<div class="empty"><b>검색 결과가 없습니다</b>다른 검색어나 필터를 시도해 보세요.</div>';
      $('#allMoreWrap').innerHTML = '';
      return;
    }
    const shown = list.slice(0, state.all.limit);
    wrap.innerHTML = shown.map((p, i) => cardHtml(p, i, null, { rank: false })).join('');
    bindCards(wrap);
    $('#allMoreWrap').innerHTML = list.length > shown.length
      ? '<button type="button" class="btn btn-ghost btn-sm" id="allMoreBtn">더 보기 (' + (list.length - shown.length) + '건)</button>'
      : '';
    const mb = $('#allMoreBtn');
    if (mb) mb.addEventListener('click', () => { state.all.limit += 20; renderAll(); });
  }

  /* ── 즐겨찾기 ── */
  function renderFavs() {
    const list = DATA.programs.filter((p) => isFav(p.id));
    $('#favCount').textContent = list.length + '건';
    $('#favEmpty').hidden = list.length > 0;
    const wrap = $('#favList');
    wrap.innerHTML = list.map((p, i) => cardHtml(p, i, null, { rank: false })).join('');
    bindCards(wrap);
  }

  /* ── 상세 시트 ── */
  function openSheet(id) {
    const p = DATA.programs.find((x) => x.id === id);
    if (!p) return;
    state.sheetId = id;
    const matched = state.results.find((r) => r.p.id === id);
    const checks = state.checks[id] || [];
    const docsHtml = (p.docs && p.docs.length)
      ? '<div class="sheet-check">' + p.docs.map((d, i) =>
          '<label><input type="checkbox" data-chk="' + i + '"' + (checks[i] ? ' checked' : '') + '><span>' + esc(d) + '</span></label>'
        ).join('') + '</div>'
      : '<p class="muted small">별도로 준비할 서류는 없습니다. 사업자등록번호와 본인인증 수단만 준비하세요.</p>';
    const html =
      '<div class="sheet-backdrop" id="sheetBackdrop">' +
        '<div class="sheet" role="dialog" aria-modal="true" aria-labelledby="sheetTitle">' +
          '<div class="sheet-grip"></div>' +
          '<div class="sheet-head">' +
            '<div style="flex:1;min-width:0">' +
              '<div class="sheet-title" id="sheetTitle">' + esc(p.title) + '</div>' +
              '<div class="sheet-org">' + esc(p.org) + '</div>' +
            '</div>' +
            '<button type="button" class="sheet-close" id="sheetClose" aria-label="닫기">✕</button>' +
          '</div>' +
          '<div class="sheet-meta">' + typeBadge(p.type) + statusBadge(p) +
            '<span class="chip gold" style="padding:2px 8px;font-size:10.5px">' + esc(p.region === '전국' ? '전국' : ENGINE.regionLabel(p.region[0])) + '</span>' +
            '<span class="chip" style="padding:2px 8px;font-size:10.5px">확인일 ' + esc(DATA.checked) + '</span>' +
          '</div>' +
          (matched && matched.reasons && matched.reasons.length ? '<div class="sheet-block"><h4>✔ 왜 해당되나요</h4><p>' + esc(p.why) + '<br><span class="small muted">' + esc(matched.reasons.slice(0, 4).join(' · ')) + '</span></p></div>' : '') +
          '<div class="sheet-block"><h4>📌 핵심 지원 내용</h4><p>' + esc(p.summary) + '</p></div>' +
          '<div class="sheet-block"><h4>👤 누가 받나요</h4><p>' + esc(p.target) + '</p></div>' +
          '<div class="sheet-block"><h4>📝 어떻게 신청하나요</h4><p>' + esc(p.how) + '</p></div>' +
          '<div class="sheet-block"><h4>📋 준비서류 체크리스트</h4>' + docsHtml +
            '<p class="small muted" style="margin-top:8px">※ 일반 준비서류입니다. 정확한 목록은 공고문을 확인하세요. 체크한 내용은 이 기기에만 저장됩니다.</p></div>' +
          '<div class="sheet-actions">' +
            '<a class="btn btn-primary btn-block" href="' + esc(p.url) + '" target="_blank" rel="noopener noreferrer">' + esc(p.linkLabel || '공식 사이트 열기') + ' ↗</a>' +
            '<div class="row">' +
              (p.phone ? '<a class="btn btn-navy" href="tel:' + esc(p.phone.replace(/[^0-9]/g, '')) + '">📞 ' + esc(p.phone) + '</a>' : '') +
              '<button type="button" class="btn btn-ghost" id="sheetFav"' + (isFav(p.id) ? ' data-on="1"' : '') + '>' + (isFav(p.id) ? '★ 저장됨' : '☆ 저장하기') + '</button>' +
            '</div>' +
          '</div>' +
          (p.phoneLabel ? '<p class="small muted" style="margin-top:8px">문의: ' + esc(p.phoneLabel) + '</p>' : '') +
          '<div class="sheet-source">출처: ' + esc(p.source) + '<br>확인일: ' + esc(DATA.checked) + ' · 금액·일정은 개별 공고에 따라 바뀔 수 있으니 신청 전 공고문 원문을 확인하세요.</div>' +
        '</div>' +
      '</div>';
    const root = $('#sheetRoot');
    root.innerHTML = html;

    const close = () => { root.innerHTML = ''; state.sheetId = null; document.body.style.overflow = ''; };
    document.body.style.overflow = 'hidden';
    $('#sheetClose').addEventListener('click', close);
    $('#sheetBackdrop').addEventListener('click', (ev) => { if (ev.target.id === 'sheetBackdrop') close(); });
    $('#sheetFav').addEventListener('click', (ev) => {
      toggleFav(p.id);
      const on = isFav(p.id);
      ev.currentTarget.textContent = on ? '★ 저장됨' : '☆ 저장하기';
    });
    $$('.sheet-check input', root).forEach((cb) => cb.addEventListener('change', () => {
      const arr = p.docs.map((_, i) => {
        const el = root.querySelector('.sheet-check input[data-chk="' + i + '"]');
        return !!(el && el.checked);
      });
      state.checks[p.id] = arr;
      writeLS(LS_CHECKS, state.checks);
    }));
    $('#sheetClose').focus();
  }

  /* ── 이벤트 바인딩 ── */
  function bindEvents() {
    $('#heroStartBtn').addEventListener('click', () => { state.step = 0; go('diagnose'); });
    $('#heroAllBtn').addEventListener('click', () => go('all'));
    $('#homeAllLink').addEventListener('click', () => go('all'));
    $('#topBrokerBtn').addEventListener('click', () => go('broker'));
    $('#homeBrokerBanner').addEventListener('click', () => go('broker'));

    $$('[data-quick]').forEach((b) => b.addEventListener('click', () => {
      const k = b.getAttribute('data-quick');
      state.profile = { region: state.profile.region || '', tenure: '', concerns: [], age: '', ind: '' };
      if (k === '7plus' || k === 'closed' || k === 'pre' || k === 'lt1') state.profile.tenure = k;
      else if (k === 'close') state.profile.concerns = ['close'];
      else state.profile.concerns = [k];
      saveProfile();
      runMatch();
    }));
    $$('[data-goto-concern]').forEach((b) => b.addEventListener('click', () => {
      state.profile = { region: '', tenure: '', concerns: [b.getAttribute('data-goto-concern')], age: '', ind: '' };
      saveProfile();
      runMatch();
    }));

    $$('.nav-item').forEach((b) => b.addEventListener('click', () => go(b.getAttribute('data-nav'))));

    /* 진단 */
    $('#wizNext').addEventListener('click', nextStep);
    $('#wizPrev').addEventListener('click', prevStep);
    $('#wizSkip').addEventListener('click', skipStep);
    $('#nlBtn').addEventListener('click', () => {
      const parsed = ENGINE.parseText($('#nlInput').value);
      state.profile = {
        region: parsed.region || '',
        tenure: parsed.tenure || '',
        concerns: parsed.concerns || [],
        age: parsed.age || '',
        ind: parsed.ind || ''
      };
      saveProfile();
      if (parsed.concerns.length === 0 && !parsed.tenure && !parsed.ind) {
        toast('고민 키워드를 찾지 못했어요. 5단계 선택으로 진행해 주세요');
        state.step = 0;
        renderWizard();
        return;
      }
      runMatch();
    });
    $('#nlInput').addEventListener('keydown', (ev) => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key === 'Enter') $('#nlBtn').click();
    });

    /* 결과 */
    $('#resEditBtn').addEventListener('click', () => { state.step = 0; go('diagnose'); });
    $('#resAllBtn').addEventListener('click', () => go('all'));

    /* 전체 목록 */
    let searchTimer = null;
    $('#allSearch').addEventListener('input', (ev) => {
      clearTimeout(searchTimer);
      const v = ev.target.value;
      searchTimer = setTimeout(() => { state.all.q = v; state.all.limit = 20; renderAll(); }, 120);
    });
    const regSel = $('#allRegion');
    regSel.innerHTML = '<option value="">지역: 전체</option><option value="전국">전국 공통만</option>' +
      DATA.regions.map((r) => '<option value="' + esc(r.code) + '">' + esc(r.name) + '</option>').join('');
    regSel.addEventListener('change', () => { state.all.region = regSel.value; state.all.limit = 20; renderAll(); });
    const tenSel = $('#allTenure');
    tenSel.innerHTML = '<option value="">업력: 전체</option>' + DATA.tenures.map((t) => '<option value="' + esc(t.code) + '">' + esc(t.label) + '</option>').join('');
    tenSel.addEventListener('change', () => { state.all.tenure = tenSel.value; state.all.limit = 20; renderAll(); });

    /* 브라우저 뒤로가기 */
    window.addEventListener('popstate', () => {
      const h = (location.hash || '').replace(/^#\/?/, '');
      go(VIEWS.indexOf(h) !== -1 ? h : 'home', { noHash: true });
    });
    window.addEventListener('hashchange', () => {
      const h = (location.hash || '').replace(/^#\/?/, '');
      if (VIEWS.indexOf(h) !== -1 && h !== state.view) go(h, { noHash: true });
    });
    document.addEventListener('keydown', (ev) => {
      if (ev.key === 'Escape' && state.sheetId) { $('#sheetRoot').innerHTML = ''; state.sheetId = null; document.body.style.overflow = ''; }
    });
  }

  /* ── 시작 ── */
  function init() {
    renderHome();
    syncFilterChips();
    bindEvents();
    const h = (location.hash || '').replace(/^#\/?/, '');
    const start = VIEWS.indexOf(h) !== -1 ? h : 'home';
    if (start === 'results' && !state.results.length) {
      state.results = ENGINE.match(state.profile);
    }
    go(start, { noHash: true });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();

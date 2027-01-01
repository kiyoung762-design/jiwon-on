/* 「정책자금백서」 앱 로직 v1.2.0 — 화면 전환, 투트랙(기존 사장님 / 창업 준비·초기), 1분 진단 마법사,
 * 매칭 결과, 전체 검색(트랙 세그먼트·창업 단계·유형·업종 필터), 재단·기관 찾기, 즐겨찾기,
 * 상세 시트(따라하기 3단계·공고 요약 복사).
 * 모든 데이터는 js/data.js + js/data-startup.js(2027-01-02 확인)이며, 외부 서버로 아무것도 보내지 않습니다. */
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
    try { const v = localStorage.getItem(key); return v ? JSON.parse(v) : fallback; } catch (e) { return fallback; }
  }
  function writeLS(key, val) {
    try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) { /* 저장 불가 시 무시 */ }
  }

  /* ── 어려운 말 풀이 (해당 사업 글에 나온 용어만 표시) ── */
  const GLOSSARY = [
    ['이차보전', '이자 일부를 나라·지자체가 대신 내줌'],
    ['대리대출', '가까운 은행 창구에서 신청하는 저금리 대출'],
    ['직접대출', '소진공(소상공인시장진흥공단)에 바로 신청하는 대출'],
    ['대환대출', '비싼 대출을 싼 이자로 갈아타기'],
    ['특례보증', '담보 없어도 재단이 보증 서주기'],
    ['NCB', '신용점수(낮아도 받을 수 있는 자금이 있음)'],
    ['소공인', '직원 10명 미만 동네 제조·가공 사장님'],
    ['재도전특별자금', '한 번 닫고 다시 시작하는 사장님 대출'],
    ['희망리턴패키지', '폐업·철거비·재취업 돕는 묶음 지원'],
    ['두루누리', '직원 4대보험료 일부 깎아주기'],
    ['예산 소진 시', '돈 다 떨어지면 일찍 마감'],
    ['거치', '원금은 안 갚고 이자만 내는 기간'],
    ['보증료', '보증 받을 때 내는 수수료'],
    ['노란우산', '폐업 때 목돈 받는 소기업 공제(세금 혜택)'],
    ['상환연장', '갚는 기간을 늘려 매달 부담 줄이기'],
    ['바우처', '정해진 곳에 쓸 수 있는 이용권'],
    ['자부담', '내가 내는 몫'],
    ['온누리상품권', '전통시장에서 통하는 상품권'],
    ['가산금리', '기본 금리에 더 붙는 이자'],
    ['팁스', '민간 투자사가 먼저 투자하고 정부가 R&D를 보태 주는 사업'],
    ['TIPS', '민간 투자사가 먼저 투자하고 정부가 R&D를 보태 주는 사업'],
    ['운영사', '창업기업을 골라 투자·보육하는 민간 투자사'],
    ['초격차', 'AI·반도체·로봇 등 딥테크 기업을 키우는 사업'],
    ['딥테크', '기술 난도가 높은 첨단 기술 창업'],
    ['마일스톤', '성과를 통과하면 다음 단계 자금을 더 주는 방식'],
    ['업력', '사업을 시작한 뒤 지난 기간'],
    ['재창업', '폐업한 뒤 새로 사업을 다시 시작함'],
    ['예비창업자', '아직 사업자등록을 하지 않은 창업 준비 중인 사람'],
    ['창업기업확인서', '업력·창업 여부를 기관에서 증명해 주는 서류'],
    ['지방우대권역', '2027년부터 세액감면에 쓰는 지역 구분(1~4권역)'],
    ['엔젤투자', '개인이 창업 초기 기업에 직접 돈을 투자하는 것'],
    ['크라우드펀딩', '온라인으로 여러 사람에게서 자금을 모으는 것'],
    ['소득공제', '소득에서 빼고 세금을 매기는 금액'],
    ['세액감면', '내야 할 세금 자체를 깎아 주는 것']
  ];
  function glossaryFor(p) {
    const hay = [p.title, p.summary, p.easyDesc, p.target, p.how, p.amount, p.period].join(' ');
    const out = [];
    GLOSSARY.forEach((g) => { if (hay.indexOf(g[0]) !== -1 && out.length < 6 && !out.some((o) => o[0] === g[0])) out.push(g); });
    return out;
  }

  /* ── 상태 ── */
  const state = {
    view: 'home',
    step: 0,
    profile: Object.assign({ track: '', region: '', tenure: '', concerns: [], age: '', ind: '' }, readLS(LS_PROFILE, {})),
    results: [],
    resultLimit: 12,
    all: { q: '', track: '', stage: '', type: '', region: '', tenure: '', ind: '', limit: 20 },
    orgsRegion: '',
    favs: readLS(LS_FAV, []),
    checks: readLS(LS_CHECKS, {}),
    sheetId: null
  };
  if (!Array.isArray(state.profile.concerns)) state.profile.concerns = [];
  if (state.profile.track !== 'existing' && state.profile.track !== 'startup') state.profile.track = '';

  const TYPE_CLASS = {
    '자금·융자': 'b-win', '보조금·바우처': 'b-sub', '보증': 'b-boh', '고용·보험': 'b-job',
    '폐업·재기': 'b-close', '세제': 'b-tax', '컨설팅': 'b-con', '공식창구': 'b-hub'
  };
  function typeBadge(t) {
    return '<span class="badge type ' + (TYPE_CLASS[t] || '') + '">' + esc(t) + '</span>';
  }
  function isSoon(p) { return /예정|추후|확인|미발표/.test(p.status || ''); }
  function statusBadge(p) {
    return '<span class="badge status' + (isSoon(p) ? ' soon' : '') + '">' + esc(p.status || '') + '</span>';
  }
  function indInfo(code) { return DATA.industries.find((x) => x.code === code); }
  function indBadge(p) {
    const arr = p.ind || ['all'];
    if (arr.indexOf('all') !== -1) return '<span class="ind-badge all">전 업종</span>';
    const first = indInfo(arr[0]);
    const name = first ? first.label : arr[0];
    return '<span class="ind-badge">' + (first && first.emoji ? esc(first.emoji) + ' ' : '') + esc(name) + (arr.length > 1 ? ' +' + (arr.length - 1) : '') + '</span>';
  }
  function stageBadges(p) {
    if (!p.stage || !p.stage.length) return '';
    return p.stage.slice(0, 2).map((code) => {
      const s = ENGINE.stageInfo(code);
      return s ? '<span class="badge stage">' + s.emoji + ' ' + esc(s.label) + '</span>' : '';
    }).join('');
  }
  function regionChip(p) {
    if (p.region === '전국') return '';
    return '<span class="chip gold" style="padding:2px 8px;font-size:10.5px">' + esc(ENGINE.regionLabel(p.region)) + '</span>';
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
    toastTimer = setTimeout(() => el.classList.remove('show'), 2000);
  }

  /* ── 화면 전환 ── */
  const VIEWS = ['home', 'diagnose', 'results', 'all', 'orgs', 'broker', 'favs'];
  function go(view, opts) {
    opts = opts || {};
    if (VIEWS.indexOf(view) === -1) view = 'home';
    state.view = view;
    VIEWS.forEach((v) => { const el = $('#view-' + v); if (el) el.hidden = (v !== view); });
    $$('.nav-item').forEach((b) => {
      const on = (b.getAttribute('data-nav') === view) ||
        (view === 'results' && b.getAttribute('data-nav') === 'diagnose');
      b.classList.toggle('on', on);
    });
    if (!opts.noHash && location.hash !== '#/' + view) history.pushState(null, '', '#/' + view);
    window.scrollTo({ top: 0, behavior: 'auto' });
    if (view === 'results') renderResults();
    if (view === 'all') { syncFilterChips(); renderAll(); }
    if (view === 'orgs') renderOrgs();
    if (view === 'favs') renderFavs();
    if (view === 'diagnose') renderWizard();
  }

  /* ── 홈 ── */
  function trackCounts() {
    let existing = 0, startup = 0;
    DATA.programs.forEach((p) => {
      if (p.track !== 'startup') existing += 1;
      if (p.track !== 'existing') startup += 1;
    });
    return { existing: existing, startup: startup };
  }

  function renderHome() {
    $('#statCount').textContent = DATA.programs.length;
    const tc = trackCounts();
    const ce = $('#trackCountExisting'); if (ce) ce.textContent = tc.existing;
    const cs = $('#trackCountStartup'); if (cs) cs.textContent = tc.startup;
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
        state.all.track = ''; state.all.stage = '';
        state.all.q = ''; state.all.region = ''; state.all.tenure = ''; state.all.ind = ''; state.all.limit = 20;
        const s = $('#allSearch'); if (s) s.value = '';
        const r = $('#allRegion'); if (r) r.value = '';
        const tn = $('#allTenure'); if (tn) tn.value = '';
        syncFilterChips();
        go('all');
      });
    });
  }

  /* ── 진단 마법사 (첫 단계에서 트랙을 먼저 가름) ── */
  function tenureMap() {
    return { pre: '사업자등록 전', lt1: '1년 안', '1to3': '1년~3년', '3to7': '3년~7년', '7plus': '7년 이상', closed: '폐업·재기' };
  }
  const STARTUP_CONCERNS = ['fund', 'growth', 'digital', 'labor', 'tax', 'close'];

  function steps() {
    const track = state.profile.track || '';
    const tm = tenureMap();
    let tCodes = ['pre', 'lt1', '1to3', '3to7', '7plus', 'closed'];
    if (track === 'existing') tCodes = ['lt1', '1to3', '3to7', '7plus', 'closed'];
    if (track === 'startup') tCodes = ['pre', 'lt1', '1to3', '3to7'];
    const concernCodes = track === 'startup' ? STARTUP_CONCERNS : DATA.concerns.map((c) => c.code);
    return [
      {
        key: 'track', q: '어느 쪽이세요?', desc: '둘 중 하나만 고르면 그 트랙에 맞는 질문만 이어집니다.',
        type: 'single', skipLabel: '둘 다 볼게요',
        options: () => [
          { code: 'existing', emoji: '🏪', label: '기존 사장님', desc: '운영 중 · 폐업 예정 사장님' },
          { code: 'startup', emoji: '🚀', label: '창업 준비·초기', desc: '예비창업 · 초기 3년↓ · 재창업' }
        ]
      },
      {
        key: 'region', q: '어디에서 사업하고 계세요?', desc: '시·군·구가 아니라 시도만 고르면 됩니다. 지역 전용 지원도 함께 찾아드립니다.',
        type: 'single', skipLabel: '전국 사업만 볼게요',
        options: () => [{ code: '', label: '전국 공통', desc: '지역 무관 지원제도' }].concat(
          DATA.regions.map((r) => ({ code: r.code, label: r.name, desc: r.code === '전남광주' ? '구 광주·전남 포함' : '' }))
        )
      },
      {
        key: 'tenure',
        q: track === 'startup' ? '창업 단계가 어디인가요?' : '사업한 지 얼마나 됐어요? (업력)',
        desc: track === 'startup' ? '아직 사업자등록 전이면 예비창업을 고르세요. 업력 기준은 공고일 기준입니다.'
          : '업력이 있어도 받을 수 있는 지원이 많습니다. 폐업·재기는 따로 고르세요.',
        type: 'single', skipLabel: '잘 모르겠어요',
        options: () => tCodes.map((c) => ({ code: c, label: ENGINE.tenureLabel(c), desc: tm[c] || '' }))
      },
      {
        key: 'concerns', q: track === 'startup' ? '지금 가장 필요한 것은?' : '지금 가장 큰 고민은 무엇인가요?',
        desc: '여러 개 고를 수 있어요. 고른 것에 맞는 지원을 위로 올려 드립니다.',
        type: 'multi', skipLabel: '해당 없음',
        options: () => DATA.concerns.filter((c) => concernCodes.indexOf(c.code) !== -1).map((c) => ({ code: c.code, label: c.label, emoji: c.emoji }))
      },
      {
        key: 'age', q: '대표님 연령대는요?', desc: '청년·중장년 전용 지원(청년창업사관학교·중장년 기술창업센터 등)을 구분하기 위해 씁니다.',
        type: 'single', skipLabel: '상관없어요',
        options: () => DATA.ages.map((a) => ({ code: a.code === 'all' ? '' : a.code, label: a.label, desc: a.code === 'youth' ? '만 39세 이하' : a.code === 'mid' ? '만 40세 이상' : '' }))
      },
      {
        key: 'ind', q: '어떤 업종인가요?', desc: '업종 전용 지원(외식·전통시장·제조 등)을 골라 드립니다.',
        type: 'single', skipLabel: '상관없어요',
        options: () => DATA.industries.map((i) => ({ code: i.code, label: i.label, emoji: i.emoji }))
      }
    ];
  }

  function setTrack(t) {
    const prev = state.profile.track || '';
    const next = (t === 'existing' || t === 'startup') ? t : '';
    state.profile.track = next;
    const ten = state.profile.tenure;
    if (next === 'existing' && ten === 'pre') state.profile.tenure = '';
    if (next === 'startup' && (ten === '7plus' || ten === 'closed')) state.profile.tenure = '';
    /* 트랙을 바꾸면 앞서 고른 고민은 의미가 달라지므로 비워 둔다 */
    if (prev !== next && Array.isArray(state.profile.concerns)) state.profile.concerns = [];
    saveProfile();
  }

  function renderWizard() {
    const STEPS = steps();
    if (state.step < 0) state.step = 0;
    if (state.step > STEPS.length - 1) state.step = STEPS.length - 1;
    const step = STEPS[state.step];
    $('#wizLabel').textContent = (state.step + 1) + ' / ' + STEPS.length;
    $('#wizBars').innerHTML = STEPS.map((_, i) => '<i class="' + (i <= state.step ? 'on' : '') + '"></i>').join('');
    const hint = $('#diagStepHint');
    if (hint) hint.textContent = state.profile.track === 'existing' ? '🏪 기존 사장님 트랙' : (state.profile.track === 'startup' ? '🚀 창업 준비·초기 트랙' : '트랙부터 고르세요');
    const opts = step.options();
    const cur = state.profile[step.key];
    let html = '<div class="wiz-q">' + esc(step.q) + '</div><div class="wiz-desc">' + esc(step.desc) + '</div>';
    html += '<div class="opt-grid' + (step.key === 'track' ? ' one' : '') + '" role="group" aria-label="' + esc(step.q) + '">';
    opts.forEach((o) => {
      let sel = false;
      if (step.type === 'multi') sel = (cur || []).indexOf(o.code) !== -1;
      else sel = (cur || '') === o.code;
      html += '<button type="button" class="opt' + (o.code === '' ? ' opt-common' : '') + (sel ? ' sel' : '') + '" data-opt="' + esc(o.code) + '" aria-pressed="' + (sel ? 'true' : 'false') + '">' +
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
        } else if (step.key === 'track') {
          setTrack(code);
          renderWizard();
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

  function saveProfile() { writeLS(LS_PROFILE, state.profile); }
  function nextStep() {
    if (state.step < steps().length - 1) { state.step += 1; renderWizard(); }
    else runMatch();
  }
  function prevStep() { if (state.step > 0) { state.step -= 1; renderWizard(); } }
  function skipStep() {
    const step = steps()[state.step];
    if (step.key === 'track') setTrack('');
    else if (step.type === 'multi') state.profile.concerns = [];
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
    if (p.track) chips.push('<span class="pc track">' + esc(ENGINE.trackLabel(p.track)) + '</span>');
    chips.push('<span class="pc' + (p.region ? '' : ' gold') + '">' + esc(p.region ? ENGINE.regionLabel(p.region) : '전국 공통') + '</span>');
    if (p.tenure) chips.push('<span class="pc">업력 ' + esc(ENGINE.tenureLabel(p.tenure)) + '</span>');
    (p.concerns || []).forEach((c) => chips.push('<span class="pc gold">' + esc(ENGINE.concernLabel(c)) + '</span>'));
    if (p.age && p.age !== 'all') chips.push('<span class="pc">' + esc(ENGINE.ageLabel(p.age)) + '</span>');
    if (p.ind && p.ind !== 'all') chips.push('<span class="pc">' + esc(ENGINE.industryLabel(p.ind)) + '</span>');
    return chips.join('');
  }

  function keyInfoHtml(p) {
    return '<div class="keyinfo">' +
      '<div class="ki ki-period"><span class="ki-ico" aria-hidden="true">📅</span><span class="ki-body"><b>신청기간</b><span>' + esc(p.period || '개별 공고 확인') + '</span></span></div>' +
      '<div class="ki ki-amount"><span class="ki-ico" aria-hidden="true">💰</span><span class="ki-body"><b>지원금액</b><span>' + esc(p.amount || '개별 공고 확인') + '</span></span></div>' +
      '</div>';
  }

  function applyRowHtml(p, big, label) {
    const mainLabel = label || (p.isOrg ? '공식 홈페이지 ↗' : '공식 신청 바로가기 ↗');
    return '<div class="apply-row' + (big ? ' big' : '') + '">' +
      '<a class="btn btn-primary apply-main" href="' + esc(p.url) + '" target="_blank" rel="noopener noreferrer">' + esc(mainLabel) + '</a>' +
      (p.phone
        ? '<a class="btn btn-navy apply-tel" href="tel:' + esc(p.phone.replace(/[^0-9]/g, '')) + '" aria-label="' + esc(p.phone) + ' 전화 문의">📞 전화 문의</a>'
        : '') +
      '</div>';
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
      '<div class="result-meta">' + typeBadge(p.type) + statusBadge(p) + regionChip(p) + indBadge(p) + stageBadges(p) + '</div>' +
      (p.easyDesc ? '<p class="result-easy">' + esc(p.easyDesc) + '</p>' : '') +
      keyInfoHtml(p) +
      (opts.rank ? '<div class="why"><span class="q">✔</span><span>' + esc(p.why) + '</span></div>' + whyReason : '') +
      '<p class="result-sum">' + esc(p.summary) + '</p>' +
      applyRowHtml(p, false) +
      '<button type="button" class="detail-toggle" data-detail="' + esc(p.id) + '">따라하기 3단계 · 준비서류 자세히 보기 ›</button>' +
    '</article>';
  }

  function renderResults() {
    const list = state.results;
    $('#resCount').textContent = list.length;
    $('#resProfile').innerHTML = profileChipsHtml();
    const hasCond = state.profile.tenure || (state.profile.concerns || []).length || state.profile.age || state.profile.ind || state.profile.region || state.profile.track;
    $('#resSummary').textContent = hasCond
      ? '선택하신 조건에 맞는 지원제도를 점수순으로 정리했습니다. 1~3순위부터 확인하고, 공식 링크에서 공고문을 꼭 다시 확인하세요.'
      : '조건을 고르지 않아 전체 지원제도를 보여드립니다. “조건 수정”에서 트랙·지역·업력·고민을 고르면 더 정확해집니다.';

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
  function typeFilterList() {
    if (state.all.track === 'startup') return ['전체'].concat(DATA.types).concat(['재단·기관']);
    return ['전체'].concat(DATA.types).concat(['🚀 창업']).concat(['재단·기관']);
  }

  function syncFilterChips() {
    const tr = state.all.track || '';
    /* 트랙 세그먼트 스위치 */
    $$('#allTrackSeg .seg-btn').forEach((b) => {
      b.classList.toggle('on', (b.getAttribute('data-track') || '') === tr);
    });
    /* 창업 단계 칩 (창업 트랙일 때만) */
    const stageRow = $('#allStageFilters');
    const stageLabel = $('#stageFilterLabel');
    if (tr === 'startup') {
      stageRow.hidden = false; stageLabel.hidden = false;
      stageRow.innerHTML = '<button type="button" class="fchip' + (state.all.stage === '' ? ' on' : '') + '" data-fs="">전체 단계</button>' +
        DATA.startupStages.map((s) =>
          '<button type="button" class="fchip' + (state.all.stage === s.code ? ' on' : '') + '" data-fs="' + esc(s.code) + '">' + esc(s.emoji + ' ' + s.label) + '</button>'
        ).join('');
      $$('#allStageFilters .fchip').forEach((b) => b.addEventListener('click', () => {
        state.all.stage = b.getAttribute('data-fs');
        state.all.limit = 20;
        syncFilterChips();
        renderAll();
      }));
    } else {
      stageRow.hidden = true; stageRow.innerHTML = ''; stageLabel.hidden = true; state.all.stage = '';
    }
    /* 유형 칩 */
    $('#allTypeFilters').innerHTML = typeFilterList().map((t) => {
      const val = t === '전체' ? '' : (t === '재단·기관' ? '__org' : (t === '🚀 창업' ? '__startup' : t));
      return '<button type="button" class="fchip' + (state.all.type === val ? ' on' : '') + '" data-ft="' + esc(val) + '">' + esc(t) + '</button>';
    }).join('');
    $$('#allTypeFilters .fchip').forEach((b) => b.addEventListener('click', () => {
      const v = b.getAttribute('data-ft');
      if (v === '__startup') { setAllTrack('startup'); return; }
      state.all.type = v;
      state.all.limit = 20;
      syncFilterChips();
      renderAll();
    }));
    /* 업종 칩: 창업 트랙에서는 숨김 (사장님·전체 트랙에서 11종 노출) */
    const indBlock = $('#indFilterBlock');
    if (indBlock) indBlock.hidden = (tr === 'startup');
    $('#allIndFilters').innerHTML = ['전체'].concat(DATA.industries.map((i) => i.code)).map((code) => {
      if (code === '전체') return '<button type="button" class="fchip ind' + (state.all.ind === '' ? ' on' : '') + '" data-fi="">전체 업종</button>';
      const it = indInfo(code);
      return '<button type="button" class="fchip ind' + (state.all.ind === code ? ' on' : '') + '" data-fi="' + esc(code) + '">' + esc(it.emoji + ' ' + it.label) + '</button>';
    }).join('');
    $$('#allIndFilters .fchip').forEach((b) => b.addEventListener('click', () => {
      state.all.ind = b.getAttribute('data-fi');
      state.all.limit = 20;
      syncFilterChips();
      renderAll();
    }));
    /* 업력 셀렉트는 창업 트랙에서는 단계 칩이 대신하므로 숨김 */
    const sel = $('#allTenure');
    if (sel) sel.style.display = (tr === 'startup') ? 'none' : '';
  }

  function setAllTrack(t) {
    state.all.track = t || '';
    state.all.stage = '';
    state.all.type = '';
    state.all.limit = 20;
    if (t === 'startup') state.all.ind = '';
    syncFilterChips();
    renderAll();
  }

  function filteredPrograms() {
    const f = state.all;
    const q = (f.q || '').trim().toLowerCase();
    const list = DATA.programs.filter((p) => {
      if (f.track === 'existing' && p.track === 'startup') return false;
      if (f.track === 'startup' && p.track === 'existing') return false;
      if (f.stage && (p.stage || []).indexOf(f.stage) === -1) return false;
      if (f.type === '__org') { if (!p.isOrg) return false; }
      else if (f.type && p.type !== f.type) return false;
      if (f.region && p.region !== '전국' && p.region.indexOf(f.region) === -1) return false;
      if (f.tenure && p.tenure.indexOf('all') === -1 && p.tenure.indexOf(f.tenure) === -1) return false;
      if (f.ind) {
        const ind = p.ind || ['all'];
        if (ind.indexOf('all') === -1 && ind.indexOf(f.ind) === -1) return false;
      }
      if (q) {
        const hay = (p.title + ' ' + p.org + ' ' + (p.easyDesc || '') + ' ' + p.summary + ' ' + p.target + ' ' + p.type + ' ' + p.status).toLowerCase();
        const words = q.split(/\s+/);
        for (let i = 0; i < words.length; i++) { if (hay.indexOf(words[i]) === -1) return false; }
      }
      return true;
    });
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
    /* 창업 트랙: 창업 전용 사업 → 공통(both) → 창업 기관 순으로 먼저 보여 줌 */
    if (f.track === 'startup' && !f.region && !f.tenure) {
      const rk = (p) => (p.track === 'startup' && !p.isOrg) ? 0 : (p.track === 'both' ? 1 : 2);
      list.sort((a, b) => rk(a) - rk(b));
    }
    return list;
  }

  function trackScopeText() {
    const tr = state.all.track;
    if (tr === 'startup') return ' · 🚀 창업 트랙';
    if (tr === 'existing') return ' · 🏪 사장님 트랙';
    return '';
  }

  function renderAll() {
    const f = state.all;
    let list = filteredPrograms();
    $('#allCountTop').textContent = '총 ' + DATA.programs.length + '건 · 확인일 ' + DATA.checked;
    const wrap = $('#allList');

    if (f.ind) {
      const spec = list.filter((p) => (p.ind || ['all']).indexOf('all') === -1 && (p.ind || []).indexOf(f.ind) !== -1);
      const common = list.filter((p) => (p.ind || ['all']).indexOf('all') !== -1);
      const it = indInfo(f.ind);
      $('#allCount').innerHTML = '조건에 맞는 제도 <b>' + list.length + '</b>건' + trackScopeText() + ' · ' + esc(it.emoji + ' ' + it.label) + ' 전용 <b>' + spec.length + '</b>건';
      if (!list.length) {
        wrap.innerHTML = '<div class="empty"><b>검색 결과가 없습니다</b>다른 업종·검색어나 필터를 시도해 보세요.</div>';
        $('#allMoreWrap').innerHTML = '';
        return;
      }
      const specShown = spec.slice(0, f.limit);
      const commonShown = common.slice(0, Math.max(0, f.limit - specShown.length));
      let html = '';
      if (spec.length) {
        html += '<div class="group-head spec">' + esc(it.emoji + ' ' + it.label) + ' 전용 지원 <b>' + spec.length + '</b>건</div>';
        html += specShown.map((p, i) => cardHtml(p, i, null, { rank: false })).join('');
      }
      if (common.length) {
        html += '<div class="group-head">모든 업종 공통 지원 <b>' + common.length + '</b>건</div>';
        html += commonShown.map((p, i) => cardHtml(p, i, null, { rank: false })).join('');
      }
      wrap.innerHTML = html;
      bindCards(wrap);
      const shownN = specShown.length + commonShown.length;
      $('#allMoreWrap').innerHTML = list.length > shownN
        ? '<button type="button" class="btn btn-ghost btn-sm" id="allMoreBtn">더 보기 (' + (list.length - shownN) + '건)</button>' : '';
      const mb = $('#allMoreBtn');
      if (mb) mb.addEventListener('click', () => { f.limit += 20; renderAll(); });
      return;
    }

    $('#allCount').innerHTML = '조건에 맞는 제도 <b>' + list.length + '</b>건' + trackScopeText();
    if (!list.length) {
      wrap.innerHTML = '<div class="empty"><b>검색 결과가 없습니다</b>다른 검색어나 필터를 시도해 보세요.</div>';
      $('#allMoreWrap').innerHTML = '';
      return;
    }
    const shown = list.slice(0, f.limit);
    wrap.innerHTML = shown.map((p, i) => cardHtml(p, i, null, { rank: false })).join('');
    bindCards(wrap);
    $('#allMoreWrap').innerHTML = list.length > shown.length
      ? '<button type="button" class="btn btn-ghost btn-sm" id="allMoreBtn">더 보기 (' + (list.length - shown.length) + '건)</button>' : '';
    const mb = $('#allMoreBtn');
    if (mb) mb.addEventListener('click', () => { f.limit += 20; renderAll(); });
  }

  /* ── 재단·기관 찾기 (지역별) ── */
  function renderOrgs() {
    const wrap = $('#orgsChips');
    const cur = state.orgsRegion;
    wrap.innerHTML = '<button type="button" class="fchip' + (cur === '' ? ' on' : '') + '" data-or="">전체</button>' +
      DATA.regions.map((r) => '<button type="button" class="fchip' + (cur === r.code ? ' on' : '') + '" data-or="' + esc(r.code) + '">' + esc(r.name) + '</button>').join('');
    $$('#orgsChips .fchip').forEach((b) => b.addEventListener('click', () => { state.orgsRegion = b.getAttribute('data-or'); renderOrgs(); }));

    const orgs = DATA.programs.filter((p) => p.isOrg);
    let mine = [], national = [];
    if (cur === '') {
      mine = orgs.filter((p) => p.region !== '전국');
      national = orgs.filter((p) => p.region === '전국');
    } else {
      mine = orgs.filter((p) => p.region !== '전국' && p.region.indexOf(cur) !== -1);
      national = orgs.filter((p) => p.region === '전국');
    }
    const regionName = cur ? ENGINE.regionLabel(cur) : '';
    const card = (p) =>
      '<article class="org-card" data-card="' + esc(p.id) + '">' +
        '<div class="org-top">' +
          '<div class="org-mark" aria-hidden="true">' + (p.track === 'startup' ? '🚀' : '🏢') + '</div>' +
          '<div style="flex:1;min-width:0"><div class="result-title">' + esc(p.title) + '</div><div class="result-org">' + esc(p.org) + '</div></div>' +
        '</div>' +
        (p.easyDesc ? '<p class="result-easy">' + esc(p.easyDesc) + '</p>' : '') +
        (p.addr ? '<div class="org-addr"><span aria-hidden="true">📍</span> ' + esc(p.addr) + '</div>' : '') +
        applyRowHtml(p, false) +
        '<button type="button" class="detail-toggle" data-detail="' + esc(p.id) + '">자세히 보기 ›</button>' +
      '</article>';
    let html = '';
    html += '<div class="group-head spec">' + (cur ? esc(regionName) + ' 재단·기관 <b>' + mine.length + '</b>곳' : '지역 재단·기관 <b>' + mine.length + '</b>곳') + '</div>';
    html += mine.length ? mine.map(card).join('') : '<div class="empty"><b>해당 지역 기관이 없습니다</b>다른 지역을 골라 보세요. 전국 기관은 아래에 있습니다.</div>';
    if (national.length) {
      html += '<div class="group-head">전국 기관 <b>' + national.length + '</b>곳</div>';
      html += national.map(card).join('');
    }
    const list = $('#orgsList');
    list.innerHTML = html;
    bindCards(list);
    $('#orgsCount').textContent = '재단·기관 총 ' + orgs.length + '곳';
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
  function stepsFor(p) {
    const type = p.type || '';
    if (p.isOrg) {
      return [
        '상담할 내용과 준비물(사업자등록증·신분증)을 챙겨요',
        '아래 [공식 신청 바로가기]를 눌러 홈페이지에서 상담 예약을 하거나 [📞 전화 문의]로 바로 전화해요',
        '예약 일시·담당자 이름을 메모해 두고 방문 전에 한 번 더 확인해요'
      ];
    }
    if (p.track === 'startup') {
      return [
        '공고문에서 업력 기준일·나이·자격을 먼저 확인하고, 사업계획서 양식을 내려받아요',
        '[공식 신청 바로가기](K-Startup·창업진흥원 등)를 눌러 본인인증 후 온라인 접수해요',
        '접수번호와 담당 기관 연락처를 저장하고, 서류 원본은 접수 마감 전까지 보관해요'
      ];
    }
    if (type === '보증') {
      return [
        '사업자등록증·매출 증빙(부가세 과세표준증명 등)을 준비해요',
        '[공식 신청 바로가기]에서 재단 상담·보증 신청(또는 보증드림 앱)을 하고 본인인증을 해요',
        '보증서를 받으면 은행에 내고 대출을 실행한 뒤 접수번호를 저장해요'
      ];
    }
    if (type === '자금·융자') {
      return [
        '사업자등록증·부가세 과세표준증명원·신용조회 동의서를 준비해요',
        '[공식 신청 바로가기]를 누르고 본인인증(공동·간편인증)으로 신청해요',
        '신청서·사업계획서를 내고 접수번호와 담당자 연락처를 저장해요'
      ];
    }
    if (type === '폐업·재기') {
      return [
        '사업자등록증명원·폐업(예정) 확인 서류·임대차계약서를 준비해요',
        '[공식 신청 바로가기](소상공인24·소진공)에서 상담·교육을 신청해요',
        '상담·교육 일정을 확인하고 접수번호를 저장해요'
      ];
    }
    if (type === '고용·보험') {
      return [
        '사업자등록증·보험 가입 증빙(고용·산재보험 등)을 준비해요',
        '[공식 신청 바로가기]에서 본인인증 후 신청해요',
        '승인·환급 내역을 확인하고 접수번호를 저장해요'
      ];
    }
    if (type === '세제') {
      return [
        '납부·신고 내역과 필요 서류를 확인해요',
        '[공식 신청 바로가기](홈택스 등)에 공동인증서·간편인증으로 로그인해요',
        '신청·신고 후 접수증을 저장해 두세요'
      ];
    }
    if (type === '컨설팅') {
      return [
        '사업자등록증과 최근 매출표(부가세 증명)를 준비해요',
        '[공식 신청 바로가기]에서 신청서를 작성해요',
        '상담 일정을 잡고 담당자 연락처를 저장해요'
      ];
    }
    return [
      '사업자등록증·필요 서류를 준비해요',
      '[공식 신청 바로가기]를 누르고 본인인증을 해요',
      '신청서를 제출하고 접수번호를 저장해요'
    ];
  }

  function summaryText(p) {
    return '[정책자금백서] ' + p.title + '\n' +
      '· 기관: ' + p.org + '\n' +
      '· 신청기간: ' + (p.period || '공고 확인') + '\n' +
      '· 지원금액: ' + (p.amount || '공고 확인') + '\n' +
      '· 문의: ' + (p.phone ? p.phone + (p.phoneLabel ? ' (' + p.phoneLabel + ')' : '') : '공고 확인') + '\n' +
      '· 공식링크: ' + p.url;
  }
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(() => true).catch(() => fallbackCopy(text));
    }
    return Promise.resolve(fallbackCopy(text));
  }
  function fallbackCopy(text) {
    try {
      const ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.left = '-9999px';
      document.body.appendChild(ta); ta.select();
      const ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch (e) { return false; }
  }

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
    const terms = glossaryFor(p);
    const termsHtml = terms.length
      ? '<div class="sheet-block"><h4>🔎 어려운 말 풀이</h4><div class="term-chips">' +
          terms.map((t) => '<span class="term-chip"><b>' + esc(t[0]) + '</b> ' + esc(t[1]) + '</span>').join('') +
        '</div></div>'
      : '';
    const stepsList = stepsFor(p);
    const stepsHtml = '<div class="steps-box"><h4>🚀 따라하기 3단계</h4><ol class="steps">' +
      stepsList.map((s) => '<li>' + esc(s) + '</li>').join('') + '</ol></div>';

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
          (p.easyDesc ? '<p class="sheet-easy">' + esc(p.easyDesc) + '</p>' : '') +
          keyInfoHtml(p) +
          '<div class="sheet-meta">' + typeBadge(p.type) + statusBadge(p) +
            '<span class="chip gold" style="padding:2px 8px;font-size:10.5px">' + esc(p.region === '전국' ? '전국' : ENGINE.regionLabel(p.region)) + '</span>' +
            indBadge(p) + stageBadges(p) +
            '<span class="chip" style="padding:2px 8px;font-size:10.5px">확인일 ' + esc(DATA.checked) + '</span>' +
          '</div>' +
          stepsHtml +
          (matched && matched.reasons && matched.reasons.length ? '<div class="sheet-block"><h4>✔ 왜 해당되나요</h4><p>' + esc(p.why) + '<br><span class="small muted">' + esc(matched.reasons.slice(0, 4).join(' · ')) + '</span></p></div>' : '') +
          '<div class="sheet-block"><h4>📌 핵심 지원 내용</h4><p>' + esc(p.summary) + '</p></div>' +
          '<div class="sheet-block"><h4>👤 누가 받나요</h4><p>' + esc(p.target) + '</p></div>' +
          '<div class="sheet-block"><h4>📝 어떻게 신청하나요</h4><p>' + esc(p.how) + '</p></div>' +
          '<div class="sheet-block"><h4>📋 준비서류 체크리스트</h4>' + docsHtml +
            '<p class="small muted" style="margin-top:8px">※ 일반 준비서류입니다. 정확한 목록은 공고문을 확인하세요. 체크한 내용은 이 기기에만 저장됩니다.</p></div>' +
          termsHtml +
          '<div class="sheet-actions">' +
            '<a class="btn btn-primary btn-block" href="' + esc(p.url) + '" target="_blank" rel="noopener noreferrer">' + (p.isOrg ? '공식 홈페이지 열기 ↗' : '공식 신청 바로가기 ↗') + '</a>' +
            '<div class="row">' +
              (p.phone ? '<a class="btn btn-navy" href="tel:' + esc(p.phone.replace(/[^0-9]/g, '')) + '">📞 ' + esc(p.phone) + '</a>' : '') +
              '<button type="button" class="btn btn-ghost" id="sheetCopy">📋 공고 요약 복사</button>' +
            '</div>' +
            '<div class="row">' +
              '<button type="button" class="btn btn-ghost" id="sheetFav"' + (isFav(p.id) ? ' data-on="1"' : '') + '>' + (isFav(p.id) ? '★ 저장됨' : '☆ 저장하기') + '</button>' +
            '</div>' +
          '</div>' +
          (p.phoneLabel ? '<p class="small muted" style="margin-top:8px">문의: ' + esc(p.phoneLabel) + '</p>' : '') +
          (p.addr ? '<p class="small muted" style="margin-top:4px">주소: ' + esc(p.addr) + '</p>' : '') +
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
    $('#sheetCopy').addEventListener('click', () => {
      copyText(summaryText(p)).then((ok) => toast(ok ? '공고 요약을 복사했어요. 카톡·메모에 붙여넣으세요' : '복사가 안 됐어요. 길게 눌러 복사해 주세요'));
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
  function startDiagnose(track) {
    if (track) { setTrack(track); state.step = 1; }
    else state.step = 0;
    go('diagnose');
  }

  function bindEvents() {
    $('#heroStartBtn').addEventListener('click', () => { state.step = 0; go('diagnose'); });
    $('#heroAllBtn').addEventListener('click', () => { state.all.track = ''; state.all.type = ''; go('all'); });
    $('#homeAllLink').addEventListener('click', () => { state.all.track = ''; state.all.type = ''; go('all'); });
    const hOrgs = $('#homeOrgsBtn'); if (hOrgs) hOrgs.addEventListener('click', () => go('orgs'));
    $('#topBrokerBtn').addEventListener('click', () => go('broker'));
    $('#homeBrokerBanner').addEventListener('click', () => go('broker'));

    /* 홈 2대 트랙 카드 */
    $$('[data-track-go]').forEach((b) => b.addEventListener('click', () => {
      const t = b.getAttribute('data-track-go');
      state.all.track = t; state.all.stage = ''; state.all.type = ''; state.all.ind = ''; state.all.q = '';
      state.all.region = ''; state.all.tenure = ''; state.all.limit = 20;
      const s = $('#allSearch'); if (s) s.value = '';
      const r = $('#allRegion'); if (r) r.value = '';
      const tn = $('#allTenure'); if (tn) tn.value = '';
      go('all');
    }));
    $$('[data-track-diag]').forEach((b) => b.addEventListener('click', () => startDiagnose(b.getAttribute('data-track-diag'))));

    $$('[data-quick]').forEach((b) => b.addEventListener('click', () => {
      const k = b.getAttribute('data-quick');
      state.profile = { track: '', region: state.profile.region || '', tenure: '', concerns: [], age: '', ind: '' };
      if (k === '7plus') { state.profile.track = 'existing'; state.profile.tenure = '7plus'; }
      else if (k === 'pre') { state.profile.track = 'startup'; state.profile.tenure = 'pre'; }
      else if (k === 'early') { state.profile.track = 'startup'; }
      else if (k === 'lt1') state.profile.tenure = k;
      else if (k === 'closed') state.profile.tenure = k;
      else state.profile.concerns = [k];
      saveProfile();
      runMatch();
    }));
    $$('[data-goto-concern]').forEach((b) => b.addEventListener('click', () => {
      state.profile = { track: '', region: '', tenure: '', concerns: [b.getAttribute('data-goto-concern')], age: '', ind: '' };
      saveProfile();
      runMatch();
    }));

    $$('.nav-item').forEach((b) => b.addEventListener('click', () => go(b.getAttribute('data-nav'))));

    /* 전체 목록: 트랙 세그먼트 */
    $$('#allTrackSeg .seg-btn').forEach((b) => b.addEventListener('click', () => setAllTrack(b.getAttribute('data-track'))));

    /* 진단 */
    $('#wizNext').addEventListener('click', nextStep);
    $('#wizPrev').addEventListener('click', prevStep);
    $('#wizSkip').addEventListener('click', skipStep);
    $('#nlBtn').addEventListener('click', () => {
      const parsed = ENGINE.parseText($('#nlInput').value);
      state.profile = {
        track: parsed.track || '',
        region: parsed.region || '', tenure: parsed.tenure || '', concerns: parsed.concerns || [],
        age: parsed.age || '', ind: parsed.ind || ''
      };
      if (state.profile.track === 'existing' && state.profile.tenure === 'pre') state.profile.tenure = '';
      saveProfile();
      if (parsed.concerns.length === 0 && !parsed.tenure && !parsed.ind && !parsed.track) {
        toast('고민 키워드를 찾지 못했어요. 선택형으로 진행해 주세요');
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
    if (start === 'results' && !state.results.length) state.results = ENGINE.match(state.profile);
    go(start, { noHash: true });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();

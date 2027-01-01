/* 「정책자금백서」 매칭 엔진 — 규칙 기반, 서버·추적 없음.
 * 프로필(지역·업력·고민·나이·업종)을 지원제도의 대상 조건과 대조해 점수·이유를 계산하고,
 * 자연어 고민 입력은 키워드 사전으로 프로필+문장으로 해석합니다.
 */
(function () {
  'use strict';

  const TYPE_ORDER = ['자금·융자', '보조금·바우처', '보증', '폐업·재기', '고용·보험', '세제', '컨설팅', '공식창구'];

  function tenureLabel(code) {
    const t = window.JIWON_DATA.tenures.find((x) => x.code === code);
    return t ? t.label : '';
  }
  function concernLabel(code) {
    const c = window.JIWON_DATA.concerns.find((x) => x.code === code);
    return c ? c.label : '';
  }
  function regionLabel(code) {
    const r = window.JIWON_DATA.regions.find((x) => x.code === code);
    return r ? r.name : '';
  }
  function ageLabel(code) {
    const a = window.JIWON_DATA.ages.find((x) => x.code === code);
    return a ? a.label : '';
  }
  function industryLabel(code) {
    const i = window.JIWON_DATA.industries.find((x) => x.code === code);
    return i ? i.label : '';
  }
  function trackLabel(code) {
    const list = window.JIWON_DATA.tracks || [];
    const t = list.find((x) => x.code === code);
    return t ? t.label : '';
  }
  function stageInfo(code) {
    const list = window.JIWON_DATA.startupStages || [];
    return list.find((x) => x.code === code) || null;
  }
  function stageLabel(code) {
    const s = stageInfo(code);
    return s ? s.label : '';
  }

  function has(arr, v) { return Array.isArray(arr) && arr.indexOf(v) !== -1; }

  /**
   * 프로필로 지원제도 점수·이유 계산.
   * 반환: [{ p, score, reasons: [] }] — 조건에 맞지 않는 제도는 제외.
   */
  function match(profile) {
    const out = [];
    const hasTenure = !!profile.tenure;
    const hasAge = !!profile.age && profile.age !== 'all';
    const hasInd = !!profile.ind && profile.ind !== 'all';
    const hasConcerns = Array.isArray(profile.concerns) && profile.concerns.length > 0;

    window.JIWON_DATA.programs.forEach((p) => {
      let score = 0;
      const reasons = [];

      /* 투트랙: 기존 사장님 트랙 / 창업 트랙. 'both'는 양쪽 모두에 포함 */
      if (profile.track === 'existing' && p.track === 'startup') return;
      if (profile.track === 'startup' && p.track === 'existing') return;
      if (profile.track && p.track === profile.track) score += 0.3;

      /* 지역: '전국'은 누구나, 지역 지정 제도는 해당 지역만 */
      if (p.region !== '전국') {
        if (profile.region && has(p.region, profile.region)) {
          score += 1;
          reasons.push(regionLabel(profile.region) + ' 사업장 대상');
        } else {
          return; // 다른 지역 전용 제도 → 결과에서 제외
        }
      } else {
        score += 1;
      }

      /* 업력: 'all'이면 누구나, 아니면 선택한 업력과 겹쳐야 함(적합성은 필터로 판단) */
      let tenureMatched = false;
      if (hasTenure) {
        if (has(p.tenure, 'all')) {
          score += 0.5;
        } else if (has(p.tenure, profile.tenure)) {
          score += 0.5;
          tenureMatched = true;
          reasons.push('업력 ' + tenureLabel(profile.tenure) + ' 대상');
        } else {
          return;
        }
      }

      /* 나이: 'all'이면 누구나. 청년 전용 등 대상이 좁은 제도는 해당자에게 가점 */
      if (hasAge) {
        if (has(p.age, 'all') || has(p.age, profile.age)) {
          if (!has(p.age, 'all')) { score += 0.5; reasons.push(ageLabel(profile.age) + ' 대상'); }
        } else {
          return;
        }
      }

      /* 업종: 'all'이면 누구나, 아니면 선택한 업종과 겹쳐야 함 */
      if (hasInd) {
        if (has(p.ind, 'all')) {
          /* 가점 없음 */
        } else if (has(p.ind, profile.ind)) {
          reasons.push(industryLabel(profile.ind) + ' 업종 대상');
        } else {
          return;
        }
      }

      /* 고민(상황): 겹치는 개수만큼 가점. 하나도 안 겹치면 업력이 정확히 맞는 제도만 남기고 제외 */
      if (hasConcerns) {
        const hit = profile.concerns.filter((c) => has(p.concerns, c));
        if (hit.length) {
          score += hit.length * 3;
          hit.slice(0, 3).forEach((c) => reasons.push('고민: ' + concernLabel(c)));
        } else if (tenureMatched) {
          score -= 1;
        } else {
          return;
        }
      }

      /* 유형 가점(운영 기본) */
      if (p.type === '공식창구') score -= 0.5;

      out.push({ p: p, score: score, reasons: reasons });
    });

    out.sort((a, b) => {
      if (b.score !== a.score) return b.score - a.score;
      const ta = TYPE_ORDER.indexOf(a.p.type), tb = TYPE_ORDER.indexOf(b.p.type);
      if (ta !== tb) return ta - tb;
      return a.p.title.localeCompare(b.p.title, 'ko');
    });
    return out;
  }

  /* ── 자연어 고민 해석 사전 ── */
  const CONCERN_WORDS = {
    fund: ['운영자금', '자금', '돈', '급해', '급한', '생활비', '재고', '자재', '임대료', '월세', '인테리어', '리모델링', '간판', '보증금', '융자'],
    debt: ['대출', '이자', '고금리', '연체', '상환', '빚', '갚', '대환', '카드론', '신용', '체납'],
    sales: ['매출', '장사', '손님', '감소', '줄었', '줄어', '안돼', '안 팔', '배달', '수수료', '폐점', '상권'],
    labor: ['직원', '알바', '인건비', '보험료', '4대', '두루누리', '고용', '채용', '산재', '급여'],
    digital: ['키오스크', '로봇', '설비', '스마트', '온라인', '쇼핑몰', '홈페이지', '디지털', 'AI', '포장', '홍보', '마케팅', '브랜딩'],
    close: ['폐업', '접을', '접으', '접고', '그만', '철거', '정리', '재창업', '다시 시작', '재기', '문 닫', '닫아', '닫을', '손절'],
    tax: ['세금', '부가세', '부가가치세', '소득세', '종소세', '노란우산', '절세', '납부', '세무'],
    growth: ['성장', '수출', '판로', '브랜드', '확장', '투자', '펀딩', '키우', '늘리', '커지'],
    health: ['건강', '검진', '병원', '아파', '치료', '다쳤']
  };

  const IND_WORDS = {
    food: ['치킨', '식당', '카페', '커피', '음식', '분식', '고기', '술집', '호프', '제과', '베이커리', '빵', '레스토랑', '반찬', '김밥', '떡볶이', '외식'],
    retail: ['마트', '슈퍼', '편의점', '옷', '의류', '신발', '화장품', '문구', '잡화', '도매', '소매'],
    beauty: ['미용실', '헤어', '네일', '뷰티', '피부', '바버'],
    mfg: ['제조', '공장', '공방', '기계', '가공', '인쇄', '제작', '의상실', '목공', '용접', '소공인'],
    build: ['건설', '설비', '시공', '인테리어', '전기', '배관', '냉난방', '에어컨', '환기'],
    transport: ['화물', '택배', '운송', '배달', '용달', '지게차', '대리운전', '택시'],
    tour: ['숙박', '호텔', '펜션', '모텔', '게스트하우스', '관광', '여행'],
    edu: ['학원', '교습', '과외', '세탁', '수리', '부동산', '병원', '약국', '서비스'],
    market: ['전통시장', '상점가', '골목', '상인회', '시장'],
    online: ['온라인', '쇼핑몰', '스마트스토어', '홈페이지', '입점'],
    farm: ['농산물', '수산', '식품', '가공식품', '농장', '축산']
  };

  function includesAny(text, words) {
    for (let i = 0; i < words.length; i++) {
      if (text.indexOf(words[i]) !== -1) return words[i];
    }
    return null;
  }

  /**
   * 자연어 문장 → 프로필 조각 + 매칭된 키워드
   * 반환: { tenure, concerns:[], age, ind, region, hits:[] }
   */
  function parseText(raw) {
    const text = String(raw || '').replace(/\s+/g, ' ');
    const res = { tenure: '', concerns: [], age: '', ind: '', region: '', track: '', hits: [] };
    if (!text) return res;

    /* 창업 트랙 단서 (예비·창업 준비·재창업) */
    const startupHit = includesAny(text, ['예비창업', '예비 창업', '예비', '창업 준비', '창업하려', '창업할', '창업 중', '창업을', '스타트업', '사업자등록 전', '개업 전', '곧 창업', '재창업', '재도전']);
    if (startupHit) res.track = 'startup';

    /* 폐업/예비/업력 */
    if (includesAny(text, ['예비', '창업 준비', '창업하려', '개업 전', '사업자등록 전', '곧 창업'])) res.tenure = 'pre';
    else if (includesAny(text, ['재창업', '재도전'])) res.tenure = 'closed';
    else if (includesAny(text, ['폐업', '접을', '접으', '접고', '그만', '닫을', '닫아', '문 닫'])) res.tenure = 'closed';
    else {
      const m = text.match(/(\d+)\s*년\s*(?:째|차|동안|된|됐|운영|장사|하고|째라|째인)/);
      if (m) {
        const n = parseInt(m[1], 10);
        res.tenure = n < 1 ? 'lt1' : (n < 3 ? '1to3' : (n < 7 ? '3to7' : '7plus'));
        res.hits.push('업력 ' + n + '년');
      } else if (includesAny(text, ['신규', '올해 개업', '1년도 안', '한 달', '몇 달'])) res.tenure = 'lt1';
      else if (includesAny(text, ['오래', '십 년', '십년', '20년', '30년', '노포', '오래된 가게', '대대로'])) res.tenure = '7plus';
    }

    /* 나이 */
    if (includesAny(text, ['청년', '20대', '30대', '젊', '사회초년'])) res.age = 'youth';
    else if (includesAny(text, ['40대', '50대', '60대', '중장년', '장년', '은퇴', '고령'])) res.age = 'mid';

    /* 업종 */
    for (const k in IND_WORDS) {
      if (includesAny(text, IND_WORDS[k])) { res.ind = k; break; }
    }

    /* 지역 */
    const regionWords = [
      ['전남광주', ['광주', '전남', '목포', '여수', '순천', '나주', '광양']],
      ['서울', ['서울']], ['부산', ['부산']], ['대구', ['대구']], ['인천', ['인천']],
      ['대전', ['대전']], ['울산', ['울산']], ['세종', ['세종']], ['경기', ['경기', '수원', '성남', '고양', '용인', '부천']],
      ['강원', ['강원', '춘천', '원주', '강릉']], ['충북', ['충북', '청주', '충주']], ['충남', ['충남', '천안', '아산']],
      ['전북', ['전북', '전주']], ['경북', ['경북', '포항', '구미']], ['경남', ['경남', '창원', '진주']], ['제주', ['제주']]
    ];
    for (let i = 0; i < regionWords.length; i++) {
      if (includesAny(text, regionWords[i][1])) { res.region = regionWords[i][0]; break; }
    }

    /* 고민 */
    for (const k in CONCERN_WORDS) {
      const hit = includesAny(text, CONCERN_WORDS[k]);
      if (hit) { res.concerns.push(k); res.hits.push(hit); }
    }
    return res;
  }

  window.JIWON_ENGINE = {
    TYPE_ORDER: TYPE_ORDER,
    match: match,
    parseText: parseText,
    tenureLabel: tenureLabel,
    concernLabel: concernLabel,
    regionLabel: regionLabel,
    ageLabel: ageLabel,
    industryLabel: industryLabel,
    trackLabel: trackLabel,
    stageLabel: stageLabel,
    stageInfo: stageInfo
  };
})();

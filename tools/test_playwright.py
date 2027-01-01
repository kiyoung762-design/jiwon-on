#!/usr/bin/env python3
"""「정책자금백서」 v1.2.1 Playwright 로컬 검증 — 390×844 · 360×740.

사전: 저장소 루트에서 `python3 -m http.server 8793 --bind 127.0.0.1` 실행.
사용: python3 tools/test_playwright.py
스크린샷: /workspace/downloads/jiwonon_v121_home_390.png, jiwonon_v121_startup_390.png 등
결과: tools/test-result.json
"""
import json
import os
import sys

os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/.sysroot/root/usr/lib/x86_64-linux-gnu:/workspace/.sysroot/root/lib/x86_64-linux-gnu",
)
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = os.environ.get("JIWONON_URL", "http://127.0.0.1:8793/index.html")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = "/workspace/downloads"
os.makedirs(SHOTS, exist_ok=True)
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")

BAD_WORD = "\ud53c\ud074"          # 사용자 화면에 나오면 안 되는 서비스명
OLD_BRAND = "\uc9c0\uc6d0ON"       # 옛 브랜드명(정책자금백서로 전면 교체)
BRAND = "정책자금백서"

checks = []


def ck(name, cond, detail=""):
    checks.append({"name": name, "ok": bool(cond), "detail": str(detail)[:200]})
    if not cond:
        print("  ✗ FAIL:", name, "|", str(detail)[:200])
    return bool(cond)


def new_page(browser, w, h):
    ctx = browser.new_context(
        viewport={"width": w, "height": h}, device_scale_factor=3, is_mobile=True,
        has_touch=True, user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul",
    )
    page = ctx.new_page()
    errs, fails, bad = [], [], []
    page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    page.on("requestfailed", lambda r: fails.append(r.url))
    page.on("response", lambda r: bad.append(f"{r.status} {r.url}")
            if r.status >= 400 and "127.0.0.1" in r.url else None)
    return ctx, page, errs, fails, bad


def overflow(page):
    return page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ═══════════ 390×844 ═══════════
        ctx, page, errs, fails, bad = new_page(browser, 390, 844)
        page.goto(BASE, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(800)

        data = page.evaluate("""() => ({
            n: window.JIWON_DATA.programs.length,
            types: window.JIWON_DATA.types.length,
            regions: window.JIWON_DATA.regions.length,
            tenures: window.JIWON_DATA.tenures.length,
            concerns: window.JIWON_DATA.concerns.length,
            stages: (window.JIWON_DATA.startupStages || []).length,
            tracks: (window.JIWON_DATA.tracks || []).length,
            title: document.title
        })""")
        ck("홈: 제목 정책자금백서", BRAND in data["title"], data["title"])
        ck("홈: 옛 브랜드 0건", OLD_BRAND not in data["title"] and OLD_BRAND not in page.content())
        ck("홈: 데이터 280건 이상 (v1.2.1)", data["n"] >= 280, data["n"])
        ck("홈: 검증 카운트 표시 일치", page.inner_text("#statCount") == str(data["n"]), page.inner_text("#statCount"))
        ck("홈: 지역 16개 시도", data["regions"] == 16, data["regions"])
        ck("홈: 창업 단계 6개 정의", data["stages"] == 6, data["stages"])
        ck("홈: 트랙 2개 정의", data["tracks"] == 2, data["tracks"])
        body = page.inner_text("body")
        ck("홈: 금지 문구 0건", BAD_WORD not in body)
        ck("홈: 옛 브랜드 표기 0건(body)", OLD_BRAND not in body)
        ck("홈: © DAONSOFT 표기", "© DAONSOFT" in body)
        ck("홈: 유형 타일 8개", page.locator("#typeGrid .type-tile").count() == 8)
        ck("홈: 빠른칩 8개(창업 2개 포함)", page.locator("#quickChips .quick-chip").count() == 8,
           page.locator("#quickChips .quick-chip").count())
        o = overflow(page)
        ck("홈: 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        ck("홈: 390 뷰포트", o["iw"] == 390, o)

        # ── 브랜드·로고·히어로 카피·영상 ──
        ck("브랜드: 헤더 로고 펼친 책 SVG", page.locator(".topbar .brand-mark svg").count() == 1)
        ck("브랜드: 헤더 이름 정책자금백서", "정책자금백서" in page.inner_text(".brand-name"))
        h1 = page.inner_text(".hero h1")
        ck("히어로: 확정 헤드라인", ("몰라서 못 받던 정책자금" in h1) and ("브로커 없이" in h1) and ("직접 찾으세요" in h1), h1)
        sub = page.inner_text(".hero p")
        ck("히어로: 확정 부제", ("사장님도, 창업 준비 중도" in sub) and ("수수료 0원" in sub), sub)
        h1ls = page.evaluate("() => { const h=document.querySelector('.hero h1'); const cs=getComputedStyle(h); return {wb: cs.wordBreak, ow: cs.overflowWrap}; }")
        ck("히어로: 제목 keep-all(단어 단위 줄바꿈)", h1ls["wb"] == "keep-all" and h1ls["ow"] == "break-word", h1ls)
        vid = page.evaluate("""() => { const v=document.querySelector('.story-video'); if(!v) return null;
            const s=v.querySelector('source'); const f=document.querySelector('.story-frame').getBoundingClientRect();
            return {w:v.videoWidth, h:v.videoHeight, rs:v.readyState, paused:v.paused, muted:v.muted, loop:v.loop,
                    inline:v.hasAttribute('playsinline'), autoplay:v.autoplay, poster:v.getAttribute('poster'),
                    src: s ? s.getAttribute('src') : '', fw:f.width, fh:f.height}; }""")
        ck("홈 전면: 드라마 영상 요소 존재(.story-video)", bool(vid), vid)
        ck("홈 전면: 영상 1280×720 16:9 로드", vid and vid["w"] == 1280 and vid["h"] == 720 and vid["rs"] >= 2, vid)
        ck("홈 전면: 영상 muted·loop·playsinline·autoplay", vid and vid["muted"] and vid["loop"] and vid["inline"] and vid["autoplay"], vid)
        ck("홈 전면: 영상 poster 지정", vid and vid["poster"] == "assets/story_broker_smile_poster.jpg", vid and vid["poster"])
        ck("홈 전면: 영상 소스 story_broker_smile_10s.mp4", vid and vid["src"] == "assets/story_broker_smile_10s.mp4", vid and vid["src"])
        ck("홈 전면: 영상 재생 중(paused=false)", vid and vid["paused"] is False, vid)
        ck("홈 전면: 프레임 16:9 비율", vid and abs(vid["fw"] / vid["fh"] - 16 / 9) < 0.04, vid and (vid["fw"], vid["fh"]))
        ck("홈 전면: 캡션 1줄", page.inner_text(".story-caption").strip() == "브로커 없이, 직접 찾는 순간", page.inner_text(".story-caption"))
        ck("홈 전면: 히어로 배경 영상 제거(가벼움)", page.locator(".hero-video").count() == 0)
        ck("홈 전면: 영상 프레임이 히어로보다 위", page.evaluate("() => { const a=document.querySelector('.story-card').getBoundingClientRect(), b=document.querySelector('.hero').getBoundingClientRect(); return a.top < b.top; }"))
        poster_ok = page.evaluate("() => new Promise(r => { const i=new Image(); i.onload=()=>r(i.naturalWidth>0); i.onerror=()=>r(false); i.src='assets/story_broker_smile_poster.jpg'; })")
        ck("홈 전면: 포스터 이미지 로드", poster_ok)

        # ── 2대 트랙 카드 ──
        ck("트랙: 홈 2대 트랙 선택 카드 2개", page.locator("#trackPick .track-card").count() == 2)
        tc = page.evaluate("""() => { const ps=window.JIWON_DATA.programs;
            return { ex: ps.filter(p=>p.track!=='startup').length, st: ps.filter(p=>p.track!=='existing').length,
                     total: ps.length, both: ps.filter(p=>p.track==='both').length }; }""")
        ck("트랙: 기존 사장님 실시간 건수 일치", page.inner_text("#trackCountExisting") == str(tc["ex"]), (page.inner_text("#trackCountExisting"), tc))
        ck("트랙: 창업 준비·초기 실시간 건수 일치", page.inner_text("#trackCountStartup") == str(tc["st"]), (page.inner_text("#trackCountStartup"), tc))
        ck("트랙: existing + startup - both = total", tc["ex"] + tc["st"] - tc["both"] == tc["total"], tc)
        ck("트랙: 카드 문구(기존)", "업력 3년·7년+" in page.inner_text('[data-track-card="existing"]'))
        ck("트랙: 카드 문구(창업)", "예비창업" in page.inner_text('[data-track-card="startup"]') and "재창업" in page.inner_text('[data-track-card="startup"]'))
        ck("트랙: 카드마다 전체 보기+1분 진단 버튼", page.locator("#trackPick .track-go").count() == 2 and page.locator("#trackPick .track-diag").count() == 2)

        page.screenshot(path=os.path.join(SHOTS, "jiwonon_v121_home_390.png"))
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_home_390.png"))

        # ── 데이터 무결성 ──
        integ = page.evaluate("""() => { const ps=window.JIWON_DATA.programs;
            const ids=ps.map(p=>p.id);
            const tr=new Set(['existing','startup','both']);
            const newOnes=ps.filter(p=>p.id.startsWith('st-')||p.id.startsWith('cc-'));
            const stages={}; ps.forEach(p=>(p.stage||[]).forEach(s=>{stages[s]=(stages[s]||0)+1;}));
            const regionsWithStartupOrg=new Set(ps.filter(p=>p.isOrg && p.track==='startup' && p.region!=='전국').map(p=>p.region));
            return {
              dup: ids.length - new Set(ids).size,
              badTrack: ps.filter(p=>!tr.has(p.track)).map(p=>p.id),
              badStage: ps.filter(p=>!Array.isArray(p.stage)).map(p=>p.id),
              newCount: newOnes.length,
              newMissing: newOnes.filter(p=>!(p.period&&p.amount&&p.easyDesc&&p.url&&p.phone&&p.source&&p.why&&p.title&&p.org&&p.summary&&p.target&&p.how)).map(p=>p.id),
              allMissing: ps.filter(p=>!(p.period&&p.amount&&p.easyDesc)).map(p=>p.id),
              stages: stages,
              startupOrgs: ps.filter(p=>p.isOrg && p.track==='startup').length,
              regionsWithStartupOrg: regionsWithStartupOrg.size,
              httpsAll: ps.every(p=>String(p.url).startsWith('https://')),
              telAll: ps.every(p=>/^[0-9-]+$/.test(p.phone)),
              ccei: ps.filter(p=>p.id.startsWith('cc-')).length,
            }; }""")
        ck("데이터: 중복 id 0건", integ["dup"] == 0, integ["dup"])
        ck("데이터: 모든 항목 track 부여(existing/startup/both)", len(integ["badTrack"]) == 0, integ["badTrack"][:5])
        ck("데이터: 모든 항목 stage 배열", len(integ["badStage"]) == 0, integ["badStage"][:5])
        ck("데이터: 신규 항목 50건 이상", integ["newCount"] >= 50, integ["newCount"])
        ck("데이터: 신규 전 건 period·amount·easyDesc·url·phone·source", len(integ["newMissing"]) == 0, integ["newMissing"][:5])
        ck("데이터: 전 건 period·amount·easyDesc", len(integ["allMissing"]) == 0, integ["allMissing"][:5])
        ck("데이터: 모든 URL https", integ["httpsAll"])
        ck("데이터: 모든 전화번호 숫자·하이픈", integ["telAll"])
        ck("창업: 단계 6종 모두 3건 이상", all(integ["stages"].get(k, 0) >= 3 for k in ["pre", "early", "youth", "senior", "re", "local"]), integ["stages"])
        ck("창업: 창조경제혁신센터 19곳", integ["ccei"] == 19, integ["ccei"])
        ck("창업: 16개 시도 모두 창업 기관 보유", integ["regionsWithStartupOrg"] == 16, integ["regionsWithStartupOrg"])

        # ── 창업 트랙 → 전체 제도 ──
        page.locator('#trackPick [data-track-go="startup"]').click()
        page.wait_for_timeout(450)
        ck("창업 트랙: 전체 화면 진입", page.is_visible("#view-all"))
        ck("창업 트랙: 세그먼트 '🚀 창업' 활성", "on" in (page.locator('#allTrackSeg .seg-btn[data-track="startup"]').get_attribute("class") or ""))
        ck("창업 트랙: 세그먼트 버튼 3개", page.locator("#allTrackSeg .seg-btn").count() == 3)
        ck("창업 트랙: 세그먼트 라벨(전체/사장님/창업)",
           page.locator('#allTrackSeg .seg-btn[data-track=""]').inner_text().strip() == "전체"
           and "사장님" in page.locator('#allTrackSeg .seg-btn[data-track="existing"]').inner_text()
           and "창업" in page.locator('#allTrackSeg .seg-btn[data-track="startup"]').inner_text())
        ck("창업 트랙: 건수 = 창업 트랙 전체", (str(tc["st"]) + "건") in page.inner_text("#allCount"), page.inner_text("#allCount"))
        ck("창업 트랙: 창업 단계 칩 7개(전체+6)", page.locator("#allStageFilters .fchip").count() == 7, page.locator("#allStageFilters .fchip").count())
        stage_txt = page.inner_text("#allStageFilters")
        ck("창업 트랙: 단계 칩 라벨 6종", all(x in stage_txt for x in ["예비창업", "초기 3년↓", "청년", "중장년·시니어", "재창업", "소상공인·로컬"]), stage_txt)
        ck("창업 트랙: 업종 칩 숨김", not page.is_visible("#allIndFilters"))
        ck("창업 트랙: 유형 칩 10개(전체+8+재단·기관)", page.locator("#allTypeFilters .fchip").count() == 10, page.locator("#allTypeFilters .fchip").count())
        first_titles = page.evaluate("() => [...document.querySelectorAll('#allList .result-title')].slice(0,6).map(e=>e.textContent)")
        ck("창업 트랙: 첫 카드가 창업 전용 사업", any(("초기창업패키지" in t) or ("모두의 창업" in t) or ("창업도약" in t) for t in first_titles), first_titles)
        n_cards = page.locator("#allList .result-card").count()
        ck("창업 트랙: 카드 표시", n_cards >= 10, n_cards)
        ck("창업 트랙: 모든 카드에 기간·금액 칩", page.locator("#allList .result-card .ki").count() == n_cards * 2)
        ck("창업 트랙: 모든 카드에 쉬운 한 줄", page.locator("#allList .result-card .result-easy").count() == n_cards)
        ck("창업 트랙: 모든 카드에 공식 신청 버튼", page.locator("#allList .result-card .apply-main").count() == n_cards)
        ck("창업 트랙: 모든 카드에 전화 버튼(tel:)", page.locator("#allList .result-card .apply-tel").count() == n_cards
           and all(h.startswith("tel:") for h in page.evaluate("() => [...document.querySelectorAll('#allList .result-card .apply-tel')].map(a=>a.getAttribute('href'))")))
        o = overflow(page)
        ck("창업 트랙: 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_v121_startup_390.png"))

        # 단계 칩: 예비창업
        page.locator('#allStageFilters .fchip[data-fs="pre"]').click()
        page.wait_for_timeout(350)
        exp_pre = page.evaluate("() => window.JIWON_DATA.programs.filter(p=>p.track!=='existing' && (p.stage||[]).includes('pre')).length")
        ck("창업 단계: 예비창업 필터 건수", (str(exp_pre) + "건") in page.inner_text("#allCount"), (page.inner_text("#allCount"), exp_pre))
        t_pre = page.inner_text("#allList")
        ck("창업 단계: 예비창업에 모두의 창업·청년창업사관학교", ("모두의 창업" in t_pre) and ("청년창업사관학교" in t_pre))
        ck("창업 단계: 예비창업에 초기창업패키지 없음(업력 3년 이내)", "초기창업패키지 — 일반형" not in t_pre)
        page.locator('#allStageFilters .fchip[data-fs=""]').click()
        page.wait_for_timeout(300)

        # 기존 사장님 트랙
        page.locator('#allTrackSeg .seg-btn[data-track="existing"]').click()
        page.wait_for_timeout(400)
        ck("사장님 트랙: 건수 = 기존 트랙 전체", (str(tc["ex"]) + "건") in page.inner_text("#allCount"), page.inner_text("#allCount"))
        ck("사장님 트랙: 단계 칩 숨김", not page.is_visible("#allStageFilters"))
        ck("사장님 트랙: 업종 칩 12개(전체+11) 노출", page.is_visible("#allIndFilters") and page.locator("#allIndFilters .fchip").count() == 12)
        ck("사장님 트랙: 유형 칩 11개(전체+8+🚀창업+재단·기관)", page.locator("#allTypeFilters .fchip").count() == 11, page.locator("#allTypeFilters .fchip").count())
        ck("사장님 트랙: 창업 전용 사업 제외(첫 카드 정책자금)", "정책자금" in page.inner_text("#allList .result-card >> nth=0"))
        page.locator('#allTypeFilters .fchip[data-ft="자금·융자"]').click()
        page.wait_for_timeout(300)
        exp_win = page.evaluate("() => window.JIWON_DATA.programs.filter(p=>p.track!=='startup' && p.type==='자금·융자').length")
        ck("사장님 트랙: 유형 필터 동작", (str(exp_win) + "건") in page.inner_text("#allCount"), (page.inner_text("#allCount"), exp_win))
        page.locator('#allTypeFilters .fchip[data-ft=""]').click()
        page.wait_for_timeout(250)

        # 전체 트랙 + 🚀 창업 유형 칩 → 창업 트랙 전환
        page.locator('#allTrackSeg .seg-btn[data-track=""]').click()
        page.wait_for_timeout(400)
        ck("전체 트랙: 건수 = 전체", (str(tc["total"]) + "건") in page.inner_text("#allCount"), page.inner_text("#allCount"))
        ck("전체 트랙: 유형 칩에 🚀 창업 포함", "🚀 창업" in page.inner_text("#allTypeFilters"), page.inner_text("#allTypeFilters"))
        page.locator('#allTypeFilters .fchip[data-ft="__startup"]').click()
        page.wait_for_timeout(400)
        ck("전체 트랙: 🚀 창업 칩 → 창업 트랙 전환", "on" in (page.locator('#allTrackSeg .seg-btn[data-track="startup"]').get_attribute("class") or "")
           and (str(tc["st"]) + "건") in page.inner_text("#allCount"), page.inner_text("#allCount"))

        # 검색·지역·업력 (전체 트랙)
        page.locator('#allTrackSeg .seg-btn[data-track=""]').click()
        page.wait_for_timeout(300)
        page.fill("#allSearch", "초기창업패키지")
        page.wait_for_timeout(400)
        stxt = page.inner_text("#allList")
        ck("검색: '초기창업패키지' 결과", page.locator("#allList .result-card").count() >= 2 and "초기창업패키지" in stxt)
        page.fill("#allSearch", "창조경제혁신센터")
        page.wait_for_timeout(400)
        ck("검색: 창조경제혁신센터 결과", page.locator("#allList .result-card").count() >= 5, page.locator("#allList .result-card").count())
        page.fill("#allSearch", "")
        page.wait_for_timeout(400)
        page.select_option("#allRegion", "전남광주")
        page.wait_for_timeout(350)
        t = page.inner_text("#allList")
        ck("전체: 전남광주 필터 → 광주신보", "광주신용보증재단" in t)
        ck("전체: 전남광주 필터 → 전남신보", "전남신용보증재단" in t)
        ck("전체: 전남광주 필터 → 청년창업 특례보증", "청년창업 특례보증" in t)
        ck("전체: 다른 지역 제도 제외(서울 다시서기 없음)", "서울형 다시서기" not in t)
        page.select_option("#allRegion", "")
        page.select_option("#allTenure", "closed")
        page.wait_for_timeout(350)
        t2 = page.inner_text("#allList")
        ck("전체: 업력 폐업 필터 → 희망리턴패키지", "희망리턴패키지" in t2)
        page.select_option("#allTenure", "")
        page.wait_for_timeout(250)
        # 업종 필터 (전체 트랙)
        page.locator('#allIndFilters .fchip[data-fi="food"]').click()
        page.wait_for_timeout(350)
        ck("업종 필터: 전용/공통 구분 헤더 2개", page.locator("#allList .group-head").count() == 2, page.locator("#allList .group-head").count())
        ck("업종 필터: 결과 카드 표시", page.locator("#allList .result-card").count() >= 5)
        page.locator('#allIndFilters .fchip[data-fi=""]').click()
        page.wait_for_timeout(300)

        # 상세 시트 (창업 카드)
        page.locator('#allTypeFilters .fchip[data-ft="보조금·바우처"]').click()
        page.wait_for_timeout(300)
        page.locator("#allList .result-card >> nth=0 >> [data-detail]").click()
        page.wait_for_timeout(350)
        ck("상세: 시트 열림", page.is_visible(".sheet"))
        ck("상세: 따라하기 3단계", page.locator(".steps-box .steps li").count() == 3)
        ck("상세: 신청기간·지원금액 칩", page.locator(".sheet .ki").count() == 2)
        ck("상세: 공식 링크 https", page.locator(".sheet-actions a.btn-primary").get_attribute("href").startswith("https://"))
        ck("상세: 출처·확인일 2027-01-02", "확인일: 2027-01-02" in page.inner_text(".sheet-source"))
        ck("상세: 공고 요약 복사 버튼", page.locator("#sheetCopy").count() == 1)
        page.click("#sheetCopy")
        page.wait_for_timeout(300)
        ck("상세: 복사 안내 토스트", "복사" in page.inner_text("#toast"), page.inner_text("#toast"))
        ck("상세: 금지 문구 0건", BAD_WORD not in page.inner_text(".sheet") and OLD_BRAND not in page.inner_text(".sheet"))
        page.click("#sheetClose")
        page.wait_for_timeout(200)
        page.locator('#allTypeFilters .fchip[data-ft=""]').click()
        page.wait_for_timeout(250)

        # ── 1분 진단 마법사: 첫 단계 = 트랙 ──
        page.evaluate("() => localStorage.removeItem('jiwonon_profile_v1')")
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(500)
        page.click('.nav-item[data-nav="diagnose"]')
        page.wait_for_timeout(300)
        ck("진단: 첫 단계 트랙 질문", "어느 쪽이세요" in page.inner_text("#wizCard"), page.inner_text("#wizCard")[:80])
        ck("진단: 트랙 선택지 2개", page.locator("#wizCard .opt").count() == 2, page.locator("#wizCard .opt").count())
        ck("진단: 트랙 라벨(기존 사장님/창업 준비·초기)",
           "기존 사장님" in page.inner_text("#wizCard") and "창업 준비·초기" in page.inner_text("#wizCard"))
        ck("진단: 6단계 표시", "1 / 6" in page.inner_text("#wizLabel"), page.inner_text("#wizLabel"))
        page.locator('#wizCard .opt', has_text="창업 준비·초기").click()
        page.wait_for_timeout(200)
        ck("진단: 창업 트랙 선택 표시", page.locator("#wizCard .opt.sel").count() == 1 and "창업 준비·초기" in page.inner_text("#wizCard .opt.sel"))
        page.click("#wizNext")
        page.wait_for_timeout(200)
        ck("진단(창업): 지역 선택지 17개(전국+16)", page.locator("#wizCard .opt").count() == 17, page.locator("#wizCard .opt").count())
        page.locator('#wizCard .opt', has_text="전남광주통합특별시").click()
        page.click("#wizNext")
        page.wait_for_timeout(200)
        ck("진단(창업): 업력 선택지 4개(예비·1년 미만·1~3년·3~7년)", page.locator("#wizCard .opt").count() == 4, page.locator("#wizCard .opt").count())
        ck("진단(창업): '예비 창업자' 선택지 포함", "예비 창업자" in page.inner_text("#wizCard"))
        page.locator('#wizCard .opt', has_text="예비 창업자").click()
        page.click("#wizNext")
        page.wait_for_timeout(200)
        ck("진단(창업): 고민 선택지 6개", page.locator("#wizCard .opt").count() == 6, page.locator("#wizCard .opt").count())
        page.locator('#wizCard .opt', has_text="성장·판로").click()
        ck("진단: 고민 다중선택", page.locator("#wizCard .opt.sel").count() == 1)
        page.click("#wizNext")
        page.wait_for_timeout(200)
        page.locator('#wizCard .opt', has_text="청년").click()
        page.click("#wizNext")
        page.wait_for_timeout(200)
        page.locator('#wizCard .opt', has_text="외식").click()
        page.click("#wizNext")
        page.wait_for_timeout(450)
        ck("진단(창업)→결과 화면", page.is_visible("#view-results"))
        chips = page.inner_text("#resProfile")
        for lab in ["창업 준비·초기", "전남광주통합특별시", "업력 예비 창업자", "성장·판로", "청년", "외식·카페"]:
            ck("진단(창업): 칩 '" + lab + "'", lab in chips, chips)
        n_startup = int(page.inner_text("#resCount"))
        ck("진단(창업): 결과 3건 이상", n_startup >= 3, n_startup)
        rtxt = page.inner_text("#resList")
        ck("진단(창업): 모두의 창업 또는 창업 사업 포함", ("모두의 창업" in rtxt) or ("청년창업사관학교" in rtxt) or ("예비창업" in rtxt))
        ck("진단(창업): 모든 카드 이유 한 줄", page.locator("#resList .why").count() == page.locator("#resList .result-card").count())
        only_startup = page.evaluate("""() => { const ids=[...document.querySelectorAll('#resList .result-card')].map(c=>c.getAttribute('data-card'));
            const m={}; window.JIWON_DATA.programs.forEach(p=>m[p.id]=p.track); return ids.every(i=>m[i]!=='existing'); }""")
        ck("진단(창업): 기존 전용 제도 제외", only_startup)
        o = overflow(page)
        ck("진단(창업): 결과 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_v121_match_startup_390.png"))

        # 즐겨찾기
        page.locator("#resList .star-btn").first.click()
        page.wait_for_timeout(200)
        fav = page.evaluate("() => JSON.parse(localStorage.getItem('jiwonon_favs_v1')||'[]')")
        ck("즐겨찾기: 저장 1건", len(fav) == 1, fav)
        page.click('.nav-item[data-nav="favs"]')
        page.wait_for_timeout(250)
        ck("즐겨찾기: 목록 1건 표시", page.locator("#favList .result-card").count() == 1)
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(450)
        page.click('.nav-item[data-nav="favs"]')
        page.wait_for_timeout(250)
        ck("즐겨찾기: 새로고침 후 유지", page.locator("#favList .result-card").count() == 1)

        # ── 진단: 기존 사장님 트랙 ──
        page.click('.nav-item[data-nav="diagnose"]')
        page.wait_for_timeout(300)
        page.locator('#wizCard .opt', has_text="기존 사장님").click()
        page.wait_for_timeout(200)
        page.click("#wizNext")
        page.wait_for_timeout(200)
        page.locator('#wizCard .opt', has_text="서울특별시").click()
        page.click("#wizNext")
        page.wait_for_timeout(200)
        ck("진단(사장님): 업력 선택지 5개(예비 없음)", page.locator("#wizCard .opt").count() == 5, page.locator("#wizCard .opt").count())
        ck("진단(사장님): '예비 창업자' 선택지 없음", "예비 창업자" not in page.inner_text("#wizCard"))
        page.locator('#wizCard .opt', has_text="7년 이상").click()
        page.click("#wizNext")
        page.wait_for_timeout(200)
        ck("진단(사장님): 고민 선택지 9개", page.locator("#wizCard .opt").count() == 9, page.locator("#wizCard .opt").count())
        page.locator('#wizCard .opt', has_text="매출 감소").click()
        page.locator('#wizCard .opt', has_text="대출·이자 부담").click()
        page.click("#wizNext")
        page.wait_for_timeout(200)
        page.locator('#wizCard .opt', has_text="중장년").click()
        page.click("#wizNext")
        page.wait_for_timeout(200)
        page.locator('#wizCard .opt', has_text="외식").click()
        page.click("#wizNext")
        page.wait_for_timeout(450)
        chips2 = page.inner_text("#resProfile")
        ck("진단(사장님)→결과: 기존 트랙 칩", "기존 사장님" in chips2, chips2)
        ck("진단(사장님): 업력 7년 이상 칩", "업력 7년 이상" in chips2, chips2)
        ck("진단(사장님): 결과 10건 이상", int(page.inner_text("#resCount")) >= 10, page.inner_text("#resCount"))
        first3 = page.evaluate("() => [...document.querySelectorAll('#resList .result-title')].slice(0,5).map(e=>e.textContent)")
        ck("진단(사장님): 상위 5건에 핵심 자금/보증 제도", any(k in " ".join(first3) for k in ["대환대출", "이차보전", "신용취약", "재도전", "정책자금", "신용보증", "중소기업육성", "위기 소상공인"]), first3)
        only_existing = page.evaluate("""() => { const ids=[...document.querySelectorAll('#resList .result-card')].map(c=>c.getAttribute('data-card'));
            const m={}; window.JIWON_DATA.programs.forEach(p=>m[p.id]=p.track); return ids.every(i=>m[i]!=='startup'); }""")
        ck("진단(사장님): 창업 전용 제도 제외", only_existing)
        page.locator("#resList .result-card >> nth=0 >> [data-detail]").click()
        page.wait_for_timeout(300)
        ck("상세(사장님): 시트 열림·3단계", page.is_visible(".sheet") and page.locator(".steps-box .steps li").count() == 3)
        page.click("#sheetClose")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_match_390.png"))

        # ── 자연어: 기존 사장님 ──
        page.click('.nav-item[data-nav="diagnose"]')
        page.wait_for_timeout(250)
        page.fill("#nlInput", "치킨집 8년째인데 배달수수료랑 대출이자 때문에 폐업 고민이야")
        page.click("#nlBtn")
        page.wait_for_timeout(450)
        chips = page.inner_text("#resProfile")
        ck("자연어(사장님): 결과 화면", page.is_visible("#view-results"))
        ck("자연어(사장님): 외식·카페 인식", "외식·카페" in chips, chips)
        ck("자연어(사장님): 폐업·재기 인식", "폐업" in chips, chips)
        ck("자연어(사장님): 대출·이자 인식", "대출·이자" in chips, chips)
        ck("자연어(사장님): 매출 감소 인식", "매출 감소" in chips, chips)
        res_text = page.inner_text("#resList")
        ck("자연어(사장님): 희망리턴패키지 포함", "희망리턴패키지" in res_text)
        ck("자연어(사장님): 새출발기금 또는 채무조정 포함", ("새출발기금" in res_text) or ("신용회복위원회" in res_text))
        ck("자연어(사장님): 결과 5건 이상", int(page.inner_text("#resCount")) >= 5, page.inner_text("#resCount"))

        # ── 자연어: 창업 준비 ──
        page.click('.nav-item[data-nav="diagnose"]')
        page.wait_for_timeout(250)
        page.fill("#nlInput", "회사 그만두고 빵집 창업 준비 중이야 예비창업자야")
        page.click("#nlBtn")
        page.wait_for_timeout(450)
        chips = page.inner_text("#resProfile")
        ck("자연어(창업): 창업 트랙 인식", "창업 준비·초기" in chips, chips)
        ck("자연어(창업): 업력 예비 창업자 인식", "예비" in chips, chips)
        rt2 = page.inner_text("#resList")
        ck("자연어(창업): 모두의 창업·예비 사업 포함", ("모두의 창업" in rt2) or ("예비" in rt2))

        # ── 빠른칩 ──
        page.click('.nav-item[data-nav="home"]')
        page.wait_for_timeout(300)
        page.locator('#quickChips .quick-chip[data-quick="pre"]').click()
        page.wait_for_timeout(400)
        ck("빠른칩(예비창업): 창업 트랙 결과", "창업 준비·초기" in page.inner_text("#resProfile") and int(page.inner_text("#resCount")) >= 5, page.inner_text("#resProfile"))
        page.click('.nav-item[data-nav="home"]')
        page.wait_for_timeout(300)
        page.locator('#quickChips .quick-chip[data-quick="7plus"]').click()
        page.wait_for_timeout(400)
        ck("빠른칩(업력 7년+): 기존 트랙 결과", "기존 사장님" in page.inner_text("#resProfile") and int(page.inner_text("#resCount")) >= 5)
        page.click('.nav-item[data-nav="home"]')
        page.wait_for_timeout(300)
        page.locator('#quickChips .quick-chip[data-quick="debt"]').click()
        page.wait_for_timeout(400)
        t_debt = page.inner_text("#resList")
        ck("빠른칩(대출·이자): 대환대출·이차보전", ("대환대출" in t_debt) or ("이차보전" in t_debt))
        ck("빠른칩: 모든 카드에 이유 한 줄", page.locator("#resList .why").count() == page.locator("#resList .result-card").count())
        ck("빠른칩: 카드 공식 링크 https", page.evaluate("() => [...document.querySelectorAll('#resList a.btn-primary')].every(a=>a.href.startsWith('https://') && a.target==='_blank')"))

        # ── 홈 카드의 '1분 진단' 즉시 진입 ──
        page.click('.nav-item[data-nav="home"]')
        page.wait_for_timeout(300)
        page.locator('#trackPick [data-track-diag="startup"]').click()
        page.wait_for_timeout(350)
        ck("트랙 카드 진단: 창업 트랙으로 2단계 지역 질문", page.is_visible("#view-diagnose") and "어디에서" in page.inner_text("#wizCard"), page.inner_text("#wizCard")[:60])
        ck("트랙 카드 진단: 진행 힌트 표시", "창업 준비·초기 트랙" in page.inner_text("#diagStepHint"))

        # ── 재단·기관 ──
        page.click('.nav-item[data-nav="orgs"]')
        page.wait_for_timeout(350)
        ck("재단: 화면 표시", page.is_visible("#view-orgs"))
        ck("재단: 재단·기관 55곳 이상(신보 17·경제진흥원·창경센터 19 포함)", page.locator("#orgsList .org-card").count() >= 55, page.locator("#orgsList .org-card").count())
        ck("재단: 지역 칩 17개(전체+16)", page.locator("#orgsChips .fchip").count() == 17)
        page.locator('#orgsChips .fchip[data-or="서울"]').click()
        page.wait_for_timeout(300)
        otxt = page.inner_text("#orgsList")
        ck("재단: 서울 → 서울경제진흥원·서울신보·서울창경센터", ("서울경제진흥원" in otxt) and ("서울신용보증재단" in otxt) and ("서울창조경제혁신센터" in otxt))
        ck("재단: 전국 기관 노출", "소상공인시장진흥공단" in otxt)
        ck("재단: 카드 전화 tel: 링크", all(h.startswith("tel:") for h in page.evaluate("() => [...document.querySelectorAll('#orgsList .apply-tel')].map(a=>a.getAttribute('href'))")))
        ck("재단: 카드 공식 홈페이지 https", all(h.startswith("https://") for h in page.evaluate("() => [...document.querySelectorAll('#orgsList .apply-main')].map(a=>a.getAttribute('href'))")))
        page.locator('#orgsChips .fchip[data-or="전남광주"]').click()
        page.wait_for_timeout(300)
        otxt2 = page.inner_text("#orgsList")
        ck("재단: 전남광주 → 광주·전남·빛가람 창경센터", all(x in otxt2 for x in ["광주창조경제혁신센터", "전남창조경제혁신센터", "빛가람창조경제혁신센터"]))
        o = overflow(page)
        ck("재단: 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_v121_regions_390.png"))
        page.locator("#orgsList .org-card [data-detail]").first.click()
        page.wait_for_timeout(250)
        ck("재단: 상세 시트 3단계", page.locator(".steps-box .steps li").count() == 3)
        page.click("#sheetClose")
        page.wait_for_timeout(200)

        # ── 브로커 가이드 ──
        page.click('.nav-item[data-nav="broker"]')
        page.wait_for_timeout(300)
        btxt = page.inner_text("#view-broker")
        ck("브로커: 화면 표시", page.is_visible("#view-broker"))
        ck("브로커: 성공보수 문구", "성공보수" in btxt)
        ck("브로커: 신고처 1357·1332·110·112", all(x in btxt for x in ["1357", "1332", "110", "112"]))
        ck("브로커: 원터치 전화 10개", page.locator("#view-broker a.tel-btn").count() == 10)
        ck("브로커: 금지 문구 0건", BAD_WORD not in btxt and OLD_BRAND not in btxt)
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_broker_390.png"))
        o = overflow(page)
        ck("브로커: 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)

        # ── PWA 파일 ──
        rooturl = BASE.rsplit("/", 1)[0] + "/"
        for f in ["manifest.json", "sw.js", "privacy.html", "assets/story_broker_smile_10s.mp4", "assets/story_broker_smile_poster.jpg",
                  "icons/icon.svg", "icons/icon-192.png", "icons/icon-512.png", "icons/icon-192-maskable.png",
                  "icons/icon-512-maskable.png", "icons/favicon-32.png", "js/data-startup.js"]:
            r = page.request.get(rooturl + f)
            ck("PWA: " + f + " 200", r.status == 200, r.status)
        man = page.request.get(rooturl + "manifest.json").json()
        ck("PWA: manifest 이름 정책자금백서", BRAND in man.get("name", "") and man.get("short_name") == BRAND, man.get("name"))
        ck("PWA: manifest 아이콘 4개", len(man.get("icons", [])) == 4)
        sw = page.request.get(rooturl + "sw.js").text()
        ck("PWA: 서비스워커 캐시 v1.2.1", "jiwon-on-shell-v1.2.1" in sw and "data-startup.js" in sw)
        ck("PWA: 자산 버전 ?v=1.2.1", page.evaluate("() => [...document.scripts].some(s=>s.src.indexOf('v=1.2.1')!==-1) && [...document.styleSheets].some(s=>(s.href||'').indexOf('v=1.2.1')!==-1)"))

        # ── 개인정보 처리방침 ──
        page.goto(rooturl + "privacy.html", wait_until="networkidle")
        page.wait_for_timeout(250)
        ptxt = page.inner_text("body")
        ck("개인정보: 페이지 표시", "개인정보 처리방침" in ptxt)
        ck("개인정보: 정책자금백서 명시", BRAND in ptxt and BRAND in page.title(), page.title())
        ck("개인정보: 옛 브랜드 0건", OLD_BRAND not in ptxt)
        ck("개인정보: 수집 없음 명시", "수집하지 않" in ptxt or "없습니다" in ptxt)
        ck("개인정보: 금지 문구 0건", BAD_WORD not in ptxt)

        ck("콘솔 에러 0", len(errs) == 0, errs[:3])
        ck("요청 실패 0", len(fails) == 0, fails[:3])
        ck("로컬 4xx/5xx 0", len(bad) == 0, bad[:3])
        ctx.close()

        # ═══════════ 360×740 ═══════════
        ctx2, page2, errs2, fails2, bad2 = new_page(browser, 360, 740)
        page2.goto(BASE, wait_until="networkidle", timeout=60000)
        page2.wait_for_timeout(700)
        o = overflow(page2)
        ck("360: 홈 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        ck("360: 뷰포트 폭", o["iw"] == 360, o)
        ck("360: 2대 트랙 카드 표시", page2.locator("#trackPick .track-card").count() == 2)
        vid2 = page2.evaluate("() => { const v=document.querySelector('.story-video'); return v ? v.videoWidth : 0; }")
        ck("360: 홈 전면 드라마 영상 로드", vid2 == 1280, vid2)
        page2.screenshot(path=os.path.join(SHOTS, "jiwonon_v121_home_360.png"))

        page2.locator('#trackPick [data-track-go="startup"]').click()
        page2.wait_for_timeout(400)
        o = overflow(page2)
        ck("360: 창업 전체 화면 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        page2.screenshot(path=os.path.join(SHOTS, "jiwonon_v121_startup_360.png"))

        # 360: 사장님 트랙 진단 (서울 / 폐업 / 폐업·재기)
        page2.click('.nav-item[data-nav="diagnose"]')
        page2.wait_for_timeout(300)
        o = overflow(page2)
        ck("360: 진단 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        page2.locator('#wizCard .opt', has_text="기존 사장님").click()
        page2.wait_for_timeout(150)
        page2.click("#wizNext")
        page2.wait_for_timeout(200)
        page2.locator('#wizCard .opt', has_text="서울특별시").click()
        page2.click("#wizNext")
        page2.wait_for_timeout(200)
        page2.locator('#wizCard .opt', has_text="폐업").click()
        page2.click("#wizNext")
        page2.wait_for_timeout(200)
        page2.locator('#wizCard .opt', has_text="폐업·재기").click()
        page2.click("#wizNext")
        page2.wait_for_timeout(200)
        page2.click("#wizSkip")  # 연령 건너뛰기
        page2.wait_for_timeout(200)
        page2.click("#wizSkip")  # 업종 건너뛰기 → 결과
        page2.wait_for_timeout(450)
        ck("360: 서울 폐업 조건 결과 표시", page2.is_visible("#view-results"))
        rt = page2.inner_text("#resList")
        ck("360: 서울 폐업 → 서울형 다시서기 또는 희망리턴패키지", ("서울형 다시서기" in rt) or ("희망리턴패키지" in rt))
        ck("360: 서울 폐업 → 희망리턴패키지 포함", "희망리턴패키지" in rt)
        o = overflow(page2)
        ck("360: 결과 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        page2.click('.nav-item[data-nav="all"]')
        page2.wait_for_timeout(300)
        o = overflow(page2)
        ck("360: 전체 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        page2.click('.nav-item[data-nav="broker"]')
        page2.wait_for_timeout(300)
        o = overflow(page2)
        ck("360: 브로커 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        ck("360: 콘솔 에러 0", len(errs2) == 0, errs2[:3])
        ck("360: 요청 실패 0", len(fails2) == 0, fails2[:3])
        ctx2.close()
        browser.close()

    ok = sum(1 for c in checks if c["ok"])
    total = len(checks)
    res = {"app": BRAND, "version": "1.2.1", "total": total, "passed": ok, "failed": total - ok, "checks": checks}
    with open(os.path.join(ROOT, "tools", "test-result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(f"\n=== {BRAND} 로컬 테스트: {ok}/{total} PASS, {total-ok} FAIL ===")
    for c in checks:
        if not c["ok"]:
            print(" FAIL:", c["name"], "|", c["detail"])
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())

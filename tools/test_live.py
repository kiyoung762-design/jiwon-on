#!/usr/bin/env python3
"""「정책자금백서」 v1.2.1 라이브(Pages) 검증 — https://kiyoung762-design.github.io/jiwon-on/
스크린샷: /workspace/downloads/jiwonon_v121_live_home_390.png, jiwonon_v121_live_startup_390.png,
         /workspace/downloads/jiwonon_live_home_390.png, jiwonon_live_match_390.png
결과: tools/live-result.json
"""
import json
import os
import sys

os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/.sysroot/root/usr/lib/x86_64-linux-gnu:/workspace/.sysroot/root/lib/x86_64-linux-gnu",
)
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = os.environ.get("JIWONON_LIVE", "https://kiyoung762-design.github.io/jiwon-on/")
SHOTS = "/workspace/downloads"
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
BRAND = "정책자금백서"
OLD_BRAND = "\uc9c0\uc6d0ON"
BAD_WORD = "\ud53c\ud074"
checks = []


def ck(name, cond, detail=""):
    checks.append({"name": name, "ok": bool(cond), "detail": str(detail)[:200]})
    if not cond:
        print("  ✗ FAIL:", name, "|", str(detail)[:200])
    return bool(cond)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                            is_mobile=True, has_touch=True, user_agent=UA,
                            locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        errs, fails, bad = [], [], []
        page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
        page.on("requestfailed", lambda r: fails.append(r.url))
        page.on("response", lambda r: bad.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        r = page.goto(URL, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(1200)
        ck("라이브: HTTP 200", r.status == 200, r.status)
        ck("라이브: 제목 정책자금백서", BRAND in page.title(), page.title())
        ck("라이브: 옛 브랜드 0건", OLD_BRAND not in page.content())
        n = page.evaluate("window.JIWON_DATA && window.JIWON_DATA.programs.length")
        ck("라이브: 데이터 280건 이상 로드 (v1.2.1)", n >= 280, n)
        ck("라이브: 카운트 표시", page.inner_text("#statCount") == str(n), page.inner_text("#statCount"))
        ck("라이브: 전 건 period/amount/easyDesc", page.evaluate("() => window.JIWON_DATA.programs.every(p=>p.period && p.amount && p.easyDesc)"))
        ck("라이브: 전 건 track 부여", page.evaluate("() => window.JIWON_DATA.programs.every(p=>['existing','startup','both'].includes(p.track))"))
        ck("라이브: 중복 id 0건", page.evaluate("() => { const ids=window.JIWON_DATA.programs.map(p=>p.id); return new Set(ids).size === ids.length; }"))
        ck("라이브: 캐시 버전 v1.2.1", page.evaluate("() => [...document.scripts].some(s=>s.src.indexOf('v=1.2.1')!==-1) && [...document.styleSheets].some(s=>(s.href||'').indexOf('v=1.2.1')!==-1)"))
        body = page.inner_text("body")
        ck("라이브: © DAONSOFT", "© DAONSOFT" in body)
        ck("라이브: 금지 문구 0건", BAD_WORD not in body)
        ck("라이브: 유형 타일 8", page.locator("#typeGrid .type-tile").count() == 8)
        h1 = page.inner_text(".hero h1")
        ck("라이브: 히어로 확정 헤드라인", ("몰라서 못 받던 정책자금" in h1) and ("직접 찾으세요" in h1), h1)
        vid = page.evaluate("""() => { const v=document.querySelector('.story-video'); if(!v) return null;
            return {w:v.videoWidth,h:v.videoHeight,rs:v.readyState,paused:v.paused,muted:v.muted,loop:v.loop,inline:v.hasAttribute('playsinline'),
                    poster:v.getAttribute('poster'), src:(v.querySelector('source')||{}).getAttribute ? v.querySelector('source').getAttribute('src') : ''}; }""")
        ck("라이브: 홈 전면 드라마 영상 1280×720 로드", bool(vid) and vid["w"] == 1280 and vid["h"] == 720 and vid["rs"] >= 2, vid)
        ck("라이브: 영상 muted·loop·playsinline·재생", bool(vid) and vid["muted"] and vid["loop"] and vid["inline"] and vid["paused"] is False, vid)
        ck("라이브: 영상 소스·포스터", bool(vid) and vid["src"] == "assets/story_broker_smile_10s.mp4" and vid["poster"] == "assets/story_broker_smile_poster.jpg", vid)
        ck("라이브: 영상 캡션", page.inner_text(".story-caption").strip() == "브로커 없이, 직접 찾는 순간", page.inner_text(".story-caption"))
        ck("라이브: 옛 히어로 배경 영상 제거", page.locator(".hero-video").count() == 0)
        ck("라이브: 2대 트랙 카드 2개", page.locator("#trackPick .track-card").count() == 2)
        ck("라이브: 트랙 건수 표시", page.inner_text("#trackCountExisting").isdigit() and page.inner_text("#trackCountStartup").isdigit(),
           (page.inner_text("#trackCountExisting"), page.inner_text("#trackCountStartup")))
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_v121_live_home_390.png"))
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_live_home_390.png"))

        # 2대 트랙 카드 → 창업 트랙 전체 제도
        page.locator('#trackPick [data-track-go="startup"]').click()
        page.wait_for_timeout(600)
        ck("라이브: 창업 트랙 전체 화면", page.is_visible("#view-all"))
        ck("라이브: 세그먼트 3버튼", page.locator("#allTrackSeg .seg-btn").count() == 3)
        ck("라이브: 창업 단계 칩 7개", page.locator("#allStageFilters .fchip").count() == 7, page.locator("#allStageFilters .fchip").count())
        st_count = page.inner_text("#allCount")
        ck("라이브: 창업 트랙 건수 표시", "창업 트랙" in st_count and "건" in st_count, st_count)
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_v121_live_startup_390.png"))
        page.locator('#allStageFilters .fchip[data-fs="early"]').click()
        page.wait_for_timeout(500)
        ck("라이브: 창업 단계(초기 3년↓) 필터", "건" in page.inner_text("#allCount") and page.locator("#allList .result-card").count() >= 5,
           (page.inner_text("#allCount"), page.locator("#allList .result-card").count()))
        links = page.evaluate("() => [...document.querySelectorAll('#allList a.btn-primary')].map(a=>a.href)")
        ck("라이브: 공식 링크 https", len(links) > 0 and all(u.startswith("https://") for u in links), len(links))

        # 빠른칩 → 결과 (대출·이자)
        page.click('.nav-item[data-nav="home"]')
        page.wait_for_timeout(400)
        page.locator('#quickChips .quick-chip[data-quick="debt"]').click()
        page.wait_for_timeout(600)
        ck("라이브: 결과 화면", page.is_visible("#view-results"))
        cnt = int(page.inner_text("#resCount"))
        ck("라이브: 대출·이자 결과 5건 이상", cnt >= 5, cnt)
        t = page.inner_text("#resList")
        ck("라이브: 대환대출/이차보전 포함", ("대환대출" in t) or ("이차보전" in t))
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_live_match_390.png"))

        # 상세 시트
        page.locator('#resList [data-detail]').first.click()
        page.wait_for_timeout(450)
        ck("라이브: 상세 시트", page.is_visible(".sheet"))
        ck("라이브: 따라하기 3단계", page.locator(".steps-box .steps li").count() == 3)
        ck("라이브: 확인일 2027-01-02", "확인일: 2027-01-02" in page.inner_text(".sheet-source"))
        page.click("#sheetClose")
        page.wait_for_timeout(250)

        # 진단: 첫 단계 트랙 → 창업
        page.click('.nav-item[data-nav="diagnose"]')
        page.wait_for_timeout(400)
        ck("라이브: 진단 첫 단계 트랙", "어느 쪽이세요" in page.inner_text("#wizCard"), page.inner_text("#wizCard")[:60])
        page.locator('#wizCard .opt', has_text="창업 준비·초기").click()
        page.wait_for_timeout(200)
        page.click("#wizNext")
        page.wait_for_timeout(250)
        ck("라이브: 창업 트랙 지역 질문", "어디에서" in page.inner_text("#wizCard"))
        page.locator('#wizCard .opt', has_text="서울특별시").click()
        page.click("#wizNext")
        page.wait_for_timeout(250)
        ck("라이브: 창업 트랙 업력 4개(예비 포함)", page.locator("#wizCard .opt").count() == 4, page.locator("#wizCard .opt").count())
        page.locator('#wizCard .opt', has_text="예비 창업자").click()
        page.click("#wizNext")
        page.wait_for_timeout(250)
        page.locator('#wizCard .opt', has_text="성장·판로").click()
        page.click("#wizNext")
        page.wait_for_timeout(250)
        page.locator('#wizCard .opt', has_text="청년").click()
        page.click("#wizNext")
        page.wait_for_timeout(250)
        page.locator('#wizCard .opt', has_text="외식").click()
        page.click("#wizNext")
        page.wait_for_timeout(600)
        ck("라이브: 창업 트랙 진단 결과", page.is_visible("#view-results") and int(page.inner_text("#resCount")) >= 3, page.inner_text("#resCount"))
        chips = page.inner_text("#resProfile")
        ck("라이브: 창업 트랙 칩", "창업 준비·초기" in chips and "예비" in chips, chips)

        # 자연어
        page.click('.nav-item[data-nav="diagnose"]')
        page.wait_for_timeout(300)
        page.fill("#nlInput", "광주에서 미용실 5년째인데 대출이자랑 매출 감소로 폐업 고민이야")
        page.click("#nlBtn")
        page.wait_for_timeout(600)
        ck("라이브: 자연어 매칭 결과", page.is_visible("#view-results") and int(page.inner_text("#resCount")) >= 5)

        # 전체 → 사장님 트랙 + 업종 필터
        page.click('.nav-item[data-nav="all"]')
        page.wait_for_timeout(500)
        page.locator('#allTrackSeg .seg-btn[data-track="existing"]').click()
        page.wait_for_timeout(500)
        ck("라이브: 사장님 트랙 업종 칩 12개", page.locator("#allIndFilters .fchip").count() == 12)
        page.locator('#allIndFilters .fchip[data-fi="food"]').click()
        page.wait_for_timeout(500)
        ck("라이브: 업종 필터 전용/공통 구분", page.locator("#allList .group-head").count() == 2)
        ck("라이브: 카드 기간·금액 칩", page.locator("#allList .result-card .ki").count() >= 10)
        page.locator('#allIndFilters .fchip[data-fi=""]').click()
        page.wait_for_timeout(300)
        page.locator('#allTrackSeg .seg-btn[data-track=""]').click()
        page.wait_for_timeout(400)
        page.locator("#allList .result-card >> nth=0 >> [data-detail]").click()
        page.wait_for_timeout(400)
        ck("라이브: 공고 요약 복사 버튼", page.locator("#sheetCopy").count() == 1)
        page.click("#sheetClose")
        page.wait_for_timeout(250)

        # 재단·기관 (창경센터 포함)
        page.click('.nav-item[data-nav="orgs"]')
        page.wait_for_timeout(450)
        oc = page.locator("#orgsList .org-card").count()
        ck("라이브: 재단·기관 화면", page.is_visible("#view-orgs") and oc >= 55, oc)
        ck("라이브: 재단 카드 tel: 링크", all(h.startswith("tel:") for h in page.evaluate("() => [...document.querySelectorAll('#orgsList .apply-tel')].map(a=>a.getAttribute('href'))")))
        page.locator('#orgsChips .fchip[data-or="전남광주"]').click()
        page.wait_for_timeout(350)
        ck("라이브: 전남광주 창경센터 3곳", "빛가람창조경제혁신센터" in page.inner_text("#orgsList"))
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_live_regions_390.png"))

        # 브로커
        page.click('.nav-item[data-nav="broker"]')
        page.wait_for_timeout(350)
        ck("라이브: 브로커 가이드", page.is_visible("#view-broker") and "1357" in page.inner_text("#view-broker"))

        # 정적 자산
        base = URL.rstrip("/") + "/"
        for f in ["index.html", "privacy.html", "css/app.css", "js/data.js", "js/data-startup.js", "js/engine.js", "js/app.js",
                  "manifest.json", "sw.js", "icons/icon.svg", "icons/icon-192.png", "icons/icon-512.png",
                  "assets/story_broker_smile_10s.mp4", "assets/story_broker_smile_poster.jpg"]:
            rr = page.request.get(base + f)
            ck("라이브 자산 200: " + f, rr.status == 200, rr.status)
        man = page.request.get(base + "manifest.json").json()
        ck("라이브: manifest 이름 정책자금백서", man.get("short_name") == BRAND and BRAND in man.get("name", ""), man.get("name"))

        ck("라이브: 콘솔 에러 0", len(errs) == 0, errs[:3])
        ck("라이브: 요청 실패 0", len(fails) == 0, fails[:3])
        ck("라이브: 4xx/5xx 0", len(bad) == 0, bad[:3])
        ctx.close()
        b.close()

    ok = sum(1 for c in checks if c["ok"])
    total = len(checks)
    with open(os.path.join(ROOT, "tools", "live-result.json"), "w", encoding="utf-8") as f:
        json.dump({"app": BRAND, "version": "1.2.1", "url": URL, "total": total, "passed": ok, "failed": total - ok, "checks": checks},
                  f, ensure_ascii=False, indent=2)
    print(f"\n=== {BRAND} v1.2.1 라이브 검증: {ok}/{total} PASS, {total-ok} FAIL ===")
    for c in checks:
        if not c["ok"]:
            print(" FAIL:", c["name"], "|", c["detail"])
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())

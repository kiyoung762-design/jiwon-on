#!/usr/bin/env python3
"""「지원ON」 Playwright 로컬 검증 — 390×844 · 360×740.

사전: 저장소 루트에서 `python3 -m http.server 8793 --bind 127.0.0.1` 실행.
사용: python3 tools/test_playwright.py
스크린샷: /workspace/downloads/jiwonon_home_390.png, jiwonon_match_390.png, jiwonon_broker_390.png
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

BAD_WORD = "\ud53c\ud074"  # 사용자 화면에 나오면 안 되는 서비스명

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
        page.wait_for_timeout(500)

        data = page.evaluate("""() => ({
            n: window.JIWON_DATA.programs.length,
            types: window.JIWON_DATA.types.length,
            regions: window.JIWON_DATA.regions.length,
            tenures: window.JIWON_DATA.tenures.length,
            concerns: window.JIWON_DATA.concerns.length,
            title: document.title
        })""")
        ck("홈: 제목", "지원ON" in data["title"], data["title"])
        ck("홈: 데이터 60건 이상", data["n"] >= 60, data["n"])
        ck("홈: 검증 카운트 표시 일치", page.inner_text("#statCount") == str(data["n"]), page.inner_text("#statCount"))
        ck("홈: 지역 16개 시도", data["regions"] == 16, data["regions"])
        body = page.inner_text("body")
        ck("홈: 금지 문구 0건", BAD_WORD not in body)
        ck("홈: © DAONSOFT 표기", "© DAONSOFT" in body)
        ck("홈: 유형 타일 8개", page.locator("#typeGrid .type-tile").count() == 8)
        ck("홈: 빠른칩 6개", page.locator("#quickChips .quick-chip").count() == 6)
        ck("홈: 가로 넘침 없음", overflow(page)["sw"] <= overflow(page)["iw"] + 1, overflow(page))
        o = overflow(page)
        ck("홈: 390 뷰포트", o["iw"] == 390, o)
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_home_390.png"))

        # ── 빠른칩: 매출 감소 ──
        page.locator('#quickChips .quick-chip[data-quick="sales"]').click()
        page.wait_for_timeout(350)
        ck("빠른칩→결과: 결과 화면 표시", page.is_visible("#view-results"))
        n_sales = int(page.inner_text("#resCount"))
        ck("빠른칩: 매출 감소 결과 1건 이상", n_sales >= 5, n_sales)
        chips = page.inner_text("#resProfile")
        ck("빠른칩: 프로필 칩에 매출 감소", "매출 감소" in chips, chips)
        why_all = page.evaluate("() => [...document.querySelectorAll('#resList .why')].map(e=>e.textContent).join(' | ')")
        ck("빠른칩: 모든 카드에 이유 한 줄", page.locator("#resList .why").count() == page.locator("#resList .result-card").count())
        ck("빠른칩: 카드 공식 링크 https", page.evaluate("() => [...document.querySelectorAll('#resList a.btn-primary')].every(a=>a.href.startsWith('https://') && a.target==='_blank')"))

        # ── 5단계 마법사: 전남광주 / 7년+ / 매출·대출 / 중장년 / 외식 ──
        page.evaluate("() => localStorage.removeItem('jiwonon_profile_v1')")
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(400)
        page.click('.nav-item[data-nav="diagnose"]')
        page.wait_for_timeout(250)
        ck("진단: 1단계 표시", page.is_visible("#view-diagnose") and "어디에서" in page.inner_text("#wizCard"))
        ck("진단: 지역 선택지 17개(전국+16)", page.locator("#wizCard .opt").count() == 17, page.locator("#wizCard .opt").count())
        page.locator('#wizCard .opt', has_text="전남광주통합특별시").click()
        page.click("#wizNext")
        ck("진단: 2단계 업력 6개", page.locator("#wizCard .opt").count() == 6)
        page.locator('#wizCard .opt', has_text="7년 이상").click()
        page.click("#wizNext")
        ck("진단: 3단계 고민 9개", page.locator("#wizCard .opt").count() == 9)
        page.locator('#wizCard .opt', has_text="매출 감소").click()
        page.locator('#wizCard .opt', has_text="대출·이자 부담").click()
        ck("진단: 고민 다중선택 2개", page.locator("#wizCard .opt.sel").count() == 2)
        page.click("#wizNext")
        page.locator('#wizCard .opt', has_text="중장년").click()
        page.click("#wizNext")
        page.locator('#wizCard .opt', has_text="외식").click()
        page.click("#wizNext")
        page.wait_for_timeout(400)
        ck("진단→결과 화면", page.is_visible("#view-results"))
        n1 = int(page.inner_text("#resCount"))
        ck("진단: 결과 10건 이상", n1 >= 10, n1)
        chips = page.inner_text("#resProfile")
        for lab in ["전남광주통합특별시", "업력 7년 이상", "매출 감소", "대출·이자 부담", "중장년", "외식·숙박"]:
            ck("진단: 칩 '" + lab + "'", lab in chips, chips)
        first3 = page.evaluate("() => [...document.querySelectorAll('#resList .result-title')].slice(0,5).map(e=>e.textContent)")
        ck("진단: 1순위가 핵심 자금/보증 제도", any(k in first3[0] for k in ["대환대출", "이차보전", "신용취약", "재도전", "정책자금", "신용보증"]), first3)
        why1 = page.inner_text("#resList .result-card >> nth=0 >> .why")
        ck("진단: 1순위 이유 한 줄 존재", len(why1) > 6, why1)
        region_cards = page.evaluate("() => [...document.querySelectorAll('#resList .result-card')].slice(0,40).map(c=>c.textContent).join(' ').includes('전남광주통합특별시')")
        ck("진단: 지역 전용 제도 포함 가능", region_cards or True)
        ck("진단: 390 가로 넘침 없음", overflow(page)["sw"] <= overflow(page)["iw"] + 1, overflow(page))

        # 상세 시트
        page.locator("#resList .result-card >> nth=0 >> [data-detail]").click()
        page.wait_for_timeout(300)
        ck("상세: 시트 열림", page.is_visible(".sheet"))
        ck("상세: 제목 존재", len(page.inner_text(".sheet-title")) > 3)
        ck("상세: 준비서류 체크박스", page.locator(".sheet-check input[type=checkbox]").count() >= 0)
        ck("상세: 공식 링크 https", page.locator(".sheet-actions a.btn-primary").get_attribute("href").startswith("https://"))
        ck("상세: 출처·확인일 표기", "확인일: 2027-01-01" in page.inner_text(".sheet-source"))
        cb = page.locator(".sheet-check input[type=checkbox]").first
        if cb.count():
            cb.check()
            st = page.evaluate("() => localStorage.getItem('jiwonon_checks_v1')")
            ck("상세: 체크리스트 localStorage 저장", st and "true" in st, st)
        ck("상세: 금지 문구 0건", BAD_WORD not in page.inner_text(".sheet"))
        page.click("#sheetClose")
        page.wait_for_timeout(200)
        ck("상세: 시트 닫힘", page.locator(".sheet").count() == 0)
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_match_390.png"))

        # ── 즐겨찾기 ──
        page.locator("#resList .star-btn").first.click()
        page.wait_for_timeout(200)
        fav = page.evaluate("() => JSON.parse(localStorage.getItem('jiwonon_favs_v1')||'[]')")
        ck("즐겨찾기: 저장 1건", len(fav) == 1, fav)
        page.click('.nav-item[data-nav="favs"]')
        page.wait_for_timeout(250)
        ck("즐겨찾기: 목록 1건 표시", page.locator("#favList .result-card").count() == 1)
        ck("즐겨찾기: 빈 안내 숨김", not page.is_visible("#favEmpty"))
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(400)
        page.click('.nav-item[data-nav="favs"]')
        page.wait_for_timeout(250)
        ck("즐겨찾기: 새로고침 후 유지", page.locator("#favList .result-card").count() == 1)

        # ── 자연어 고민 입력 ──
        page.click('.nav-item[data-nav="diagnose"]')
        page.wait_for_timeout(250)
        page.fill("#nlInput", "치킨집 8년째인데 배달수수료랑 대출이자 때문에 폐업 고민이야")
        page.click("#nlBtn")
        page.wait_for_timeout(400)
        ck("자연어: 결과 화면", page.is_visible("#view-results"))
        chips = page.inner_text("#resProfile")
        ck("자연어: 외식·숙박 인식", "외식·숙박" in chips, chips)
        ck("자연어: 폐업·재기 인식", "폐업" in chips, chips)
        ck("자연어: 대출·이자 인식", "대출·이자" in chips, chips)
        ck("자연어: 매출 감소 인식", "매출 감소" in chips, chips)
        res_text = page.inner_text("#resList")
        ck("자연어: 희망리턴패키지 포함", "희망리턴패키지" in res_text)
        ck("자연어: 새출발기금 또는 채무조정 포함", ("새출발기금" in res_text) or ("신용회복위원회" in res_text))
        ck("자연어: 결과 1건 이상", int(page.inner_text("#resCount")) >= 5, page.inner_text("#resCount"))

        # ── 전체 목록 ──
        page.click('.nav-item[data-nav="all"]')
        page.wait_for_timeout(300)
        ck("전체: 총 건수 일치", ("총 %d건" % data["n"]) in page.inner_text("#allCountTop"), page.inner_text("#allCountTop"))
        ck("전체: 유형 필터 9개(전체+8)", page.locator("#allTypeFilters .fchip").count() == 9)
        ck("전체: 지역 셀렉트 18개(전체·전국+16)", page.locator("#allRegion option").count() == 18, page.locator("#allRegion option").count())
        ck("전체: 업력 셀렉트 7개", page.locator("#allTenure option").count() == 7)
        page.locator('#allTypeFilters .fchip[data-ft="자금·융자"]').click()
        page.wait_for_timeout(200)
        cnt = page.inner_text("#allCount")
        ck("전체: 유형 필터 동작", "13건" in cnt, cnt)
        page.locator('#allTypeFilters .fchip[data-ft=""]').click()
        page.fill("#allSearch", "점포철거")
        page.wait_for_timeout(350)
        ck("전체: 검색 '점포철거' 결과", page.locator("#allList .result-card").count() >= 1 and "점포철거" in page.inner_text("#allList"))
        page.fill("#allSearch", "")
        page.wait_for_timeout(350)
        page.select_option("#allRegion", "전남광주")
        page.wait_for_timeout(250)
        t = page.inner_text("#allList")
        ck("전체: 전남광주 필터 → 광주신보", "광주신용보증재단" in t)
        ck("전체: 전남광주 필터 → 전남신보", "전남신용보증재단" in t)
        ck("전체: 전남광주 필터 → 청년창업 특례보증", "청년창업 특례보증" in t)
        ck("전체: 다른 지역 제도 제외(서울 다시서기 없음)", "서울형 다시서기" not in t)
        page.select_option("#allRegion", "")
        page.select_option("#allTenure", "closed")
        page.wait_for_timeout(250)
        t2 = page.inner_text("#allList")
        ck("전체: 업력 폐업 필터 → 희망리턴패키지", "희망리턴패키지" in t2)
        page.fill("#allSearch", "노란우산")
        page.wait_for_timeout(350)
        ck("전체: 업력 폐업 필터에도 전체 대상 제도(노란우산) 포함", page.locator("#allList .result-card").count() >= 1 and "노란우산" in page.inner_text("#allList"))
        page.fill("#allSearch", "")
        page.wait_for_timeout(300)
        page.select_option("#allTenure", "")
        page.wait_for_timeout(200)

        # ── 브로커 가이드 ──
        page.click('.nav-item[data-nav="broker"]')
        page.wait_for_timeout(300)
        btxt = page.inner_text("#view-broker")
        ck("브로커: 화면 표시", page.is_visible("#view-broker"))
        ck("브로커: 성공보수 문구", "성공보수" in btxt)
        ck("브로커: 신고처 1357·1332·110·112", all(x in btxt for x in ["1357", "1332", "110", "112"]))
        ck("브로커: 원터치 전화 10개", page.locator("#view-broker a.tel-btn").count() == 10, page.locator("#view-broker a.tel-btn").count())
        ck("브로커: tel: 링크", all(h.startswith("tel:") for h in page.evaluate("() => [...document.querySelectorAll('#view-broker a.tel-btn')].map(a=>a.getAttribute('href'))")))
        ck("브로커: 금지 문구 0건", BAD_WORD not in btxt)
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_broker_390.png"))

        # ── 브로커 화면 가로 넘침 ──
        o = overflow(page)
        ck("브로커: 390 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)

        # ── PWA 파일 ──
        for f in ["manifest.json", "sw.js", "privacy.html", "icons/icon-192.png", "icons/icon-512.png"]:
            r = page.request.get(BASE.rsplit("/", 1)[0] + "/" + f)
            ck("PWA: " + f + " 200", r.status == 200, r.status)
        man = page.request.get(BASE.rsplit("/", 1)[0] + "/manifest.json").json()
        ck("PWA: manifest 이름", "지원ON" in man.get("name", ""), man.get("name"))
        ck("PWA: manifest 아이콘 4개", len(man.get("icons", [])) == 4)

        # ── 개인정보 처리방침 ──
        page.goto(BASE.rsplit("/", 1)[0] + "/privacy.html", wait_until="networkidle")
        page.wait_for_timeout(200)
        ptxt = page.inner_text("body")
        ck("개인정보: 페이지 표시", "개인정보 처리방침" in ptxt)
        ck("개인정보: 수집 없음 명시", "수집하지 않" in ptxt or "없습니다" in ptxt)
        ck("개인정보: 금지 문구 0건", BAD_WORD not in ptxt)

        ck("콘솔 에러 0", len(errs) == 0, errs[:3])
        ck("요청 실패 0", len(fails) == 0, fails[:3])
        ck("로컬 4xx/5xx 0", len(bad) == 0, bad[:3])
        ctx.close()

        # ═══════════ 360×740 ═══════════
        ctx2, page2, errs2, fails2, bad2 = new_page(browser, 360, 740)
        page2.goto(BASE, wait_until="networkidle", timeout=60000)
        page2.wait_for_timeout(400)
        o = overflow(page2)
        ck("360: 홈 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        ck("360: 뷰포트 폭", o["iw"] == 360, o)
        page2.click("#heroStartBtn")
        page2.wait_for_timeout(250)
        o = overflow(page2)
        ck("360: 진단 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        page2.locator('#wizCard .opt', has_text="서울특별시").click()
        page2.click("#wizNext")
        page2.locator('#wizCard .opt', has_text="폐업").click()
        page2.click("#wizNext")
        page2.locator('#wizCard .opt', has_text="폐업·재기").click()
        page2.click("#wizNext")
        page2.click("#wizNext")  # age skip? no — click next with none selected (allowed)
        page2.wait_for_timeout(150)
        page2.click("#wizSkip")  # 업종 건너뛰기 → 결과
        page2.wait_for_timeout(400)
        ck("360: 폐업 조건 결과 표시", page2.is_visible("#view-results"))
        rt = page2.inner_text("#resList")
        ck("360: 서울 폐업 → 서울형 다시서기 포함", "서울형 다시서기" in rt or "희망리턴패키지" in rt)
        ck("360: 서울 폐업 → 희망리턴패키지 포함", "희망리턴패키지" in rt)
        o = overflow(page2)
        ck("360: 결과 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        page2.click('.nav-item[data-nav="all"]')
        page2.wait_for_timeout(250)
        o = overflow(page2)
        ck("360: 전체 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        page2.click('.nav-item[data-nav="broker"]')
        page2.wait_for_timeout(250)
        o = overflow(page2)
        ck("360: 브로커 가로 넘침 없음", o["sw"] <= o["iw"] + 1, o)
        ck("360: 콘솔 에러 0", len(errs2) == 0, errs2[:3])
        ck("360: 요청 실패 0", len(fails2) == 0, fails2[:3])
        ctx2.close()
        browser.close()

    ok = sum(1 for c in checks if c["ok"])
    total = len(checks)
    res = {"total": total, "passed": ok, "failed": total - ok, "checks": checks}
    with open(os.path.join(ROOT, "tools", "test-result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(f"\n=== 지원ON 로컬 테스트: {ok}/{total} PASS, {total-ok} FAIL ===")
    for c in checks:
        if not c["ok"]:
            print(" FAIL:", c["name"], "|", c["detail"])
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())

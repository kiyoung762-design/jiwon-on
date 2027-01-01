#!/usr/bin/env python3
"""「지원ON」 라이브(Pages) 검증 — https://kiyoung762-design.github.io/jiwon-on/
스크린샷: /workspace/downloads/jiwonon_live_home_390.png, jiwonon_live_match_390.png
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
        page.wait_for_timeout(700)
        ck("라이브: HTTP 200", r.status == 200, r.status)
        ck("라이브: 제목", "지원ON" in page.title(), page.title())
        n = page.evaluate("window.JIWON_DATA && window.JIWON_DATA.programs.length")
        ck("라이브: 데이터 220건 이상 로드 (v1.1.0)", n >= 220, n)
        ck("라이브: 카운트 표시", page.inner_text("#statCount") == str(n), page.inner_text("#statCount"))
        ck("라이브: 전 건에 period/amount/easyDesc", page.evaluate("() => window.JIWON_DATA.programs.every(p=>p.period && p.amount && p.easyDesc)"))
        ck("라이브: 중복 id 0건", page.evaluate("() => { const ids=window.JIWON_DATA.programs.map(p=>p.id); return new Set(ids).size === ids.length; }"))
        ck("라이브: 캐시 버전 v1.1.0", page.evaluate("() => [...document.scripts].some(s=>s.src.indexOf('v=1.1.0')!==-1)"))
        body = page.inner_text("body")
        ck("라이브: © DAONSOFT", "© DAONSOFT" in body)
        ck("라이브: 금지 문구 0건", "\ud53c\ud074" not in body)
        ck("라이브: 유형 타일 8", page.locator("#typeGrid .type-tile").count() == 8)
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_live_home_390.png"))

        # 빠른칩 → 결과
        page.locator('#quickChips .quick-chip[data-quick="debt"]').click()
        page.wait_for_timeout(500)
        ck("라이브: 결과 화면", page.is_visible("#view-results"))
        cnt = int(page.inner_text("#resCount"))
        ck("라이브: 대출·이자 결과 1건 이상", cnt >= 5, cnt)
        t = page.inner_text("#resList")
        ck("라이브: 대환대출/이차보전 포함", ("대환대출" in t) or ("이차보전" in t))
        links = page.evaluate("() => [...document.querySelectorAll('#resList a.btn-primary')].map(a=>a.href)")
        ck("라이브: 공식 링크 https", len(links) > 0 and all(u.startswith("https://") for u in links), len(links))
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_live_match_390.png"))

        # 상세 시트
        page.locator('#resList [data-detail]').first.click()
        page.wait_for_timeout(400)
        ck("라이브: 상세 시트", page.is_visible(".sheet"))
        page.click("#sheetClose")
        page.wait_for_timeout(250)

        # 자연어
        page.click('.nav-item[data-nav="diagnose"]')
        page.wait_for_timeout(300)
        page.fill("#nlInput", "광주에서 미용실 5년째인데 대출이자랑 매출 감소로 폐업 고민이야")
        page.click("#nlBtn")
        page.wait_for_timeout(500)
        ck("라이브: 자연어 매칭 결과", page.is_visible("#view-results") and int(page.inner_text("#resCount")) >= 5)

        # v1.1.0: 전체 → 업종 필터
        page.click('.nav-item[data-nav="all"]')
        page.wait_for_timeout(400)
        page.locator('#allIndFilters .fchip[data-fi="food"]').click()
        page.wait_for_timeout(400)
        ck("라이브: 업종 필터 전용/공통 구분", page.locator("#allList .group-head").count() == 2)
        ck("라이브: 카드 기간·금액 칩", page.locator("#allList .result-card .ki").count() >= 10)
        page.locator('#allIndFilters .fchip[data-fi=""]').click()
        page.wait_for_timeout(300)
        page.locator("#allList .result-card >> nth=0 >> [data-detail]").click()
        page.wait_for_timeout(400)
        ck("라이브: 따라하기 3단계", page.locator(".steps-box .steps li").count() == 3)
        ck("라이브: 공고 요약 복사 버튼", page.locator("#sheetCopy").count() == 1)
        page.click("#sheetClose")
        page.wait_for_timeout(250)

        # v1.1.0: 재단·기관
        page.click('.nav-item[data-nav="orgs"]')
        page.wait_for_timeout(400)
        ck("라이브: 재단·기관 화면", page.is_visible("#view-orgs") and page.locator("#orgsList .org-card").count() >= 40, page.locator("#orgsList .org-card").count())
        ck("라이브: 재단 카드 tel: 링크", all(h.startswith("tel:") for h in page.evaluate("() => [...document.querySelectorAll('#orgsList .apply-tel')].map(a=>a.getAttribute('href'))")))
        page.screenshot(path=os.path.join(SHOTS, "jiwonon_live_regions_390.png"))

        # 브로커
        page.click('.nav-item[data-nav="broker"]')
        page.wait_for_timeout(300)
        ck("라이브: 브로커 가이드", page.is_visible("#view-broker") and "1357" in page.inner_text("#view-broker"))

        # 정적 자산
        base = URL.rstrip("/") + "/"
        for f in ["index.html", "privacy.html", "css/app.css", "js/data.js", "js/engine.js", "js/app.js",
                  "manifest.json", "sw.js", "icons/icon-192.png", "icons/icon-512.png"]:
            rr = page.request.get(base + f)
            ck("라이브 자산 200: " + f, rr.status == 200, rr.status)

        ck("라이브: 콘솔 에러 0", len(errs) == 0, errs[:3])
        ck("라이브: 요청 실패 0", len(fails) == 0, fails[:3])
        ck("라이브: 4xx/5xx 0", len(bad) == 0, bad[:3])
        ctx.close()
        b.close()

    ok = sum(1 for c in checks if c["ok"])
    total = len(checks)
    with open(os.path.join(ROOT, "tools", "live-result.json"), "w", encoding="utf-8") as f:
        json.dump({"url": URL, "total": total, "passed": ok, "failed": total - ok, "checks": checks},
                  f, ensure_ascii=False, indent=2)
    print(f"\n=== 지원ON 라이브 검증: {ok}/{total} PASS, {total-ok} FAIL ===")
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())

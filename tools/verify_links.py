#!/usr/bin/env python3
"""「정책자금백서」 외부 공식 링크 HTTP 검증.

js/data.js·js/data-startup.js의 모든 공식 URL과 index.html·privacy.html의 외부 링크를 추출해
GET 요청(리다이렉트 추적)으로 상태 코드를 확인하고 tools/link-verification.json에 기록한다.

사용: python3 tools/verify_links.py
"""
import json
import os
import re
import subprocess
import sys
import concurrent.futures
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = timezone(timedelta(hours=9))
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")


def extract_urls():
    urls = set()
    for rel in ("js/data.js", "js/data-startup.js", "index.html", "privacy.html"):
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8").read()
        for m in re.finditer(r"https?://[^\s'\"<>)]+", text):
            u = m.group(0).rstrip(".,;")
            if "kiyoung762-design.github.io" in u:   # 앱 자기 주소(배포 후 확인)는 제외
                continue
            if "www.w3.org" in u:                    # SVG xmlns
                continue
            urls.add(u)
    return sorted(urls)


def check(url):
    """returns dict(status, effective, ok, note)"""
    status, eff, note = "000", url, ""
    for attempt in range(2):
        try:
            r = subprocess.run(
                ["curl", "-sS", "-o", "/dev/null", "-w", "%{http_code} %{url_effective}",
                 "-L", "--max-time", "25", "-A", UA,
                 "-H", "Accept: text/html,application/xhtml+xml,*/*;q=0.8",
                 "-H", "Accept-Language: ko-KR,ko;q=0.9", url],
                capture_output=True, text=True, timeout=35)
            out = (r.stdout or "").strip()
            if out:
                parts = out.split(" ", 1)
                status = parts[0]
                eff = parts[1] if len(parts) > 1 else url
            if status == "200":
                break
            if r.stderr:
                note = r.stderr.strip()[:160]
            # 일부 지자체·출연기관 사이트는 중간 인증서 체인이 오래되어 일반 curl에서 SSL 오류(60)가 난다.
            # 링크 자체가 살아 있는지 확인하기 위해 -k로 한 번 더 확인한다(응답 200이면 통과).
            if "SSL certificate" in note or "60" in status:
                r2 = subprocess.run(
                    ["curl", "-sS", "-k", "-o", "/dev/null", "-w", "%{http_code} %{url_effective}",
                     "-L", "--max-time", "25", "-A", UA, url],
                    capture_output=True, text=True, timeout=35)
                out2 = (r2.stdout or "").strip()
                if out2:
                    parts = out2.split(" ", 1)
                    if parts[0] == "200":
                        status, eff = "200", (parts[1] if len(parts) > 1 else url)
                        note = "ok (체인 만료 사이트: -k 재확인)"
                        break
        except Exception as e:  # noqa
            note = str(e)[:160]
    ok = (status == "200")
    return {"url": url, "status": status, "ok": ok, "effective_url": eff, "note": note}


def main():
    urls = extract_urls()
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        results = list(ex.map(check, urls))
    results.sort(key=lambda x: (not x["ok"], x["url"]))
    now = datetime.now(KST).isoformat(timespec="seconds")
    out = {
        "app": "정책자금백서",
        "checked_at": now,
        "date_kst": now[:10],
        "total": len(results),
        "ok": sum(1 for r in results if r["ok"]),
        "failed": sum(1 for r in results if not r["ok"]),
        "results": results,
    }
    path = os.path.join(ROOT, "tools", "link-verification.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"total={out['total']} ok={out['ok']} failed={out['failed']} -> {path}")
    for r in results:
        if not r["ok"]:
            print("FAIL", r["status"], r["url"], r["note"])
    return 0 if out["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

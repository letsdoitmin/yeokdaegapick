#!/usr/bin/env python3
"""역대가픽 정적 사이트 자체 점검 (GitHub Actions `check-site` 워크플로용).

저장소 루트에서 실행한다:
    python3 scripts/check_site.py

검사 항목
  1) index.html · deals.json · sitemap.xml · robots.txt · manifest.webmanifest 존재·파싱
  2) HTML 안의 로컬 images/* 참조 전수 실재 여부
  3) link.coupang.com/a/ 정적 링크 27건 이상 + 공정위 대가성 고지 문구
  4) deals.json 가격 역전(price <= 0, original_price < price) 이상 탐지
  5) SEO 메타(canonical·description·OG·Twitter·JSON-LD), 계측 훅, index ↔ deals.json 기준 시각 일치
하나라도 어긋나면 종료 코드 1로 실패한다. 표준 라이브러리만 사용한다.
"""
from __future__ import annotations

import json
import math
import re
import struct
import sys
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE_URL = "https://letsdoitmin.github.io/yeokdaegapick/"
MIN_COUPANG_LINKS = 27
REQUIRED_DEAL_KEYS = [
    "id", "title", "category", "price", "original_price", "discount_pct",
    "unit_price", "url", "image", "is_lowest", "status",
]

ok_lines: list[str] = []
fail_lines: list[str] = []


def check(cond: bool, ok_msg: str, fail_msg: str) -> bool:
    if cond:
        ok_lines.append(ok_msg)
    else:
        fail_lines.append(fail_msg)
    return cond


def expected_discount(price: int, original: int, status: str) -> int:
    if status == "ended" or not original or original <= price:
        return 0
    return int(math.floor((original - price) / original * 100 + 0.5))


def png_size(path: Path) -> tuple[int, int] | None:
    try:
        with path.open("rb") as f:
            head = f.read(24)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return struct.unpack(">II", head[16:24])
    except OSError:
        return None


def main() -> int:
    # ---------- 1) 필수 파일 존재 ----------
    required_files = ["index.html", "deals.json", "sitemap.xml", "robots.txt", "manifest.webmanifest"]
    missing = [f for f in required_files if not (ROOT / f).is_file() or (ROOT / f).stat().st_size == 0]
    if missing:
        fail_lines.append("필수 파일 없음/빈 파일: " + ", ".join(missing))
        return report()
    ok_lines.append("필수 파일 5종 존재: " + ", ".join(required_files))

    html = (ROOT / "index.html").read_text(encoding="utf-8")

    # ---------- 5-a) SEO 메타 ----------
    check('<html lang="ko"' in html, "html lang=ko", "html lang=ko 없음")
    m_title = re.search(r"<title>([^<]+)</title>", html)
    check(bool(m_title and m_title.group(1).strip()), f"title: {m_title.group(1) if m_title else '-'}", "title 비어 있음")
    m_desc = re.search(r'<meta name="description" content="([^"]+)"', html)
    check(bool(m_desc and len(m_desc.group(1)) >= 40 and re.search(r"[가-힣]", m_desc.group(1))),
          "meta description(한국어) 있음", "meta description 없음/너무 짧음")
    m_kw = re.search(r'<meta name="keywords" content="([^"]+)"', html)
    check(bool(m_kw and len(m_kw.group(1)) >= 10), "meta keywords 있음", "meta keywords 없음")
    check(f'<link rel="canonical" href="{SITE_URL}" />' in html, f"canonical = {SITE_URL}", "canonical 누락/불일치")

    og = {
        "og:type": r'<meta property="og:type" content="website"',
        "og:locale": r'<meta property="og:locale" content="ko_KR"',
        "og:title": r'<meta property="og:title" content="[^"]+"',
        "og:description": r'<meta property="og:description" content="[^"]+"',
        "og:url": rf'<meta property="og:url" content="{re.escape(SITE_URL)}"',
        "og:image": r'<meta property="og:image" content="https://[^"]+"',
    }
    for name, pat in og.items():
        check(bool(re.search(pat, html)), f"{name} 있음", f"{name} 누락")
    check(bool(re.search(r'<meta name="twitter:card" content="summary_large_image"', html))
          and bool(re.search(r'<meta name="twitter:image" content="https://[^"]+"', html)),
          "Twitter Card summary_large_image 있음", "Twitter Card 누락")

    m_ogimg = re.search(r'<meta property="og:image" content="([^"]+)"', html)
    if m_ogimg:
        og_rel = m_ogimg.group(1).replace(SITE_URL, "")
        og_path = ROOT / og_rel
        size = png_size(og_path) if og_path.is_file() else None
        check(size == (1200, 630), f"og:image 실재 1200x630: {og_rel}", f"og:image 파일 없음/크기 불일치: {og_rel} {size}")

    # JSON-LD
    blocks = re.findall(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', html, re.S)
    jsonld = None
    if check(len(blocks) == 1, "JSON-LD 블록 1개", f"JSON-LD 블록 수 이상: {len(blocks)}"):
        try:
            jsonld = json.loads(blocks[0])
            ok_lines.append("JSON-LD 파싱 성공")
        except json.JSONDecodeError as exc:
            fail_lines.append(f"JSON-LD 파싱 실패: {exc}")

    # ---------- deals.json ----------
    deals = None
    try:
        deals = json.loads((ROOT / "deals.json").read_text(encoding="utf-8"))
        ok_lines.append("deals.json 파싱 성공")
    except json.JSONDecodeError as exc:
        fail_lines.append(f"deals.json 파싱 실패: {exc}")

    items = deals.get("items", []) if isinstance(deals, dict) else []
    updated_at = None
    if isinstance(deals, dict):
        try:
            updated_at = datetime.fromisoformat(deals["updated_at"])
            ok_lines.append(f"deals.json updated_at: {deals['updated_at']}")
        except (KeyError, ValueError) as exc:
            fail_lines.append(f"deals.json updated_at 이상: {exc}")
        check(deals.get("count") == len(items) and len(items) > 0,
              f"deals.json count={deals.get('count')} == items {len(items)}건",
              f"deals.json count 불일치: count={deals.get('count')} items={len(items)}")

    # JSON-LD 내용
    if isinstance(jsonld, dict):
        graph = jsonld.get("@graph", [])
        types = {g.get("@type") for g in graph if isinstance(g, dict)}
        check({"WebSite", "ItemList"} <= types, "JSON-LD WebSite + ItemList 포함", f"JSON-LD 타입 누락: {types}")
        il = next((g for g in graph if isinstance(g, dict) and g.get("@type") == "ItemList"), None)
        if il:
            elems = il.get("itemListElement", [])
            check(il.get("numberOfItems") == len(elems) == len(items),
                  f"JSON-LD ItemList {len(elems)}건 == deals.json {len(items)}건",
                  f"JSON-LD ItemList 불일치: numberOfItems={il.get('numberOfItems')} elems={len(elems)} items={len(items)}")
            bad_ld = [e.get("item", {}).get("name") for e in elems
                      if not e.get("item", {}).get("offers", {}).get("price", 0) > 0]
            check(not bad_ld, "JSON-LD 상품 가격 모두 > 0", f"JSON-LD 가격 이상: {bad_ld[:3]}")
            ws = next((g for g in graph if isinstance(g, dict) and g.get("@type") == "WebSite"), {})
            check(ws.get("url") == SITE_URL, "JSON-LD WebSite url 일치", "JSON-LD WebSite url 불일치")

    # ---------- deals.json 항목 검증 ----------
    if items:
        seen_ids: set[str] = set()
        key_missing: list[str] = []
        id_dupes: list[str] = []
        price_bad: list[str] = []
        orig_inverted: list[str] = []
        disc_bad: list[str] = []
        url_bad: list[str] = []
        image_bad: list[str] = []
        status_bad: list[str] = []

        for it in items:
            missing_keys = [k for k in REQUIRED_DEAL_KEYS if k not in it]
            if missing_keys:
                key_missing.append(f"{it.get('id', '?')}:{','.join(missing_keys)}")
            did = str(it.get("id", ""))
            if did in seen_ids:
                id_dupes.append(did)
            seen_ids.add(did)

            price = it.get("price")
            original = it.get("original_price")
            status = it.get("status", "")
            if not isinstance(price, (int, float)) or price <= 0:
                price_bad.append(f"{did}(price={price})")
            if not isinstance(original, (int, float)) or original < price:
                orig_inverted.append(f"{did}({original} < {price})")
            elif price > 0:
                exp = expected_discount(int(price), int(original), str(status))
                if it.get("discount_pct") != exp or not (0 <= it.get("discount_pct", -1) <= 100):
                    disc_bad.append(f"{did}({it.get('discount_pct')}≠{exp})")
            if not str(it.get("url", "")).startswith(("https://link.coupang.com/a/", "https://coupa.ng/")):
                url_bad.append(did)
            img = str(it.get("image", ""))
            if not img.startswith(SITE_URL) or not (ROOT / img.replace(SITE_URL, "")).is_file():
                image_bad.append(did)
            if status not in ("active", "ended"):
                status_bad.append(f"{did}({status})")

        check(not key_missing, f"deals.json 필수 키 {len(REQUIRED_DEAL_KEYS)}종 모두 존재", f"필수 키 누락: {key_missing[:5]}")
        check(not id_dupes, "deals.json 상품 id 중복 없음", f"상품 id 중복: {id_dupes[:5]}")
        check(not price_bad, "가격 역전 점검: price <= 0 없음", f"price <= 0 이상: {price_bad[:5]}")
        check(not orig_inverted, "가격 역전 점검: original_price < price 없음", f"original_price < price 이상: {orig_inverted[:5]}")
        check(not disc_bad, "discount_pct 계산 일치", f"discount_pct 불일치: {disc_bad[:5]}")
        check(not url_bad, "deals.json 쿠팡 파트너스 링크 형식", f"url 형식 이상: {url_bad[:5]}")
        check(not image_bad, "deals.json 이미지 URL·로컬 파일 실재", f"이미지 이상: {image_bad[:5]}")
        check(not status_bad, "deals.json status 값(active/ended)", f"status 이상: {status_bad[:5]}")

    # ---------- HTML 쪽 점검 ----------
    cards = re.findall(r'<article class="deal-card[^"]*" data-id="([^"]+)"', html)
    check(len(cards) == len(items), f"정적 상품 카드 {len(cards)}장 == deals.json {len(items)}건",
          f"정적 상품 카드({len(cards)})와 deals.json({len(items)}) 개수 불일치")

    img_refs = sorted(set(re.findall(r"images/[A-Za-z0-9_.\-]+", html)))
    missing_imgs = [p for p in img_refs if not (ROOT / p).is_file()]
    check(bool(img_refs) and not missing_imgs,
          f"HTML 로컬 이미지 참조 {len(img_refs)}종 모두 실재",
          f"HTML 로컬 이미지 누락: {missing_imgs[:8]}")

    coupang_links = set(re.findall(r'href="(https://link\.coupang\.com/a/[A-Za-z0-9]+)"', html))
    check(len(coupang_links) >= MIN_COUPANG_LINKS,
          f"link.coupang.com/a/ 정적 링크 {len(coupang_links)}건(고유) ≥ {MIN_COUPANG_LINKS}",
          f"쿠팡 정적 링크 부족: {len(coupang_links)}건")

    check("쿠팡 파트너스 활동의 일환으로" in html and "일정액의 수수료를 제공받습니다" in html,
          "공정위 대가성 고지 문구 존재", "공정위 대가성 고지 문구 누락")

    check("window.YDP_ANALYTICS" in html and "__YDP_CONFIG__" not in html,
          "계측 훅 window.YDP_ANALYTICS 존재(치환 완료)", "계측 훅 누락/미치환")

    # index ↔ deals.json 기준 시각
    m_upd = re.search(r'id="updatedAt">\s*([^<]*?)\s*<', html)
    if m_upd and updated_at is not None and isinstance(deals, dict):
        label = m_upd.group(1)
        expect_label = f"{updated_at.month}.{updated_at.day:02d} {updated_at.hour:02d}:{updated_at.minute:02d}"
        check(label.startswith(expect_label) and deals.get("updated_at_label", "").startswith(expect_label),
              f"index ↔ deals.json 기준 시각 일치: {expect_label}",
              f"기준 시각 불일치: html='{label}' deals.json='{deals.get('updated_at_label')}' updated_at={updated_at.isoformat()}")
    else:
        fail_lines.append("index.html 기준 시각(id=updatedAt)을 찾지 못했습니다")

    # ---------- sitemap.xml ----------
    try:
        tree = ET.parse(ROOT / "sitemap.xml")
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
              "image": "http://www.google.com/schemas/sitemap-image/1.1"}
        locs = [e.text for e in tree.getroot().findall("sm:url/sm:loc", ns)]
        lm = [e.text for e in tree.getroot().findall("sm:url/sm:lastmod", ns)]
        imgs = [e.text for e in tree.getroot().findall(".//image:loc", ns)]
        check(locs == [SITE_URL], f"sitemap.xml 파싱 OK · loc={locs}", f"sitemap.xml loc 이상: {locs}")
        check(bool(lm and lm[0] and updated_at is not None and datetime.fromisoformat(lm[0]) == updated_at),
              f"sitemap.xml lastmod = {lm[0] if lm else '-'}", f"sitemap.xml lastmod 불일치: {lm}")
        missing_sm_img = [u for u in imgs if not (ROOT / str(u).replace(SITE_URL, "")).is_file()]
        check(len(imgs) == len(items) and not missing_sm_img,
              f"sitemap.xml 이미지 {len(imgs)}건 모두 실재", f"sitemap.xml 이미지 이상: {len(imgs)}건 / 누락 {missing_sm_img[:3]}")
    except ET.ParseError as exc:
        fail_lines.append(f"sitemap.xml 파싱 실패: {exc}")

    # ---------- robots.txt ----------
    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    check("User-agent: *" in robots and "Allow: /" in robots and f"Sitemap: {SITE_URL}sitemap.xml" in robots,
          "robots.txt Allow + Sitemap 지정", "robots.txt 내용 이상")

    # ---------- manifest.webmanifest ----------
    try:
        manifest = json.loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))
        icons = manifest.get("icons", [])
        missing_icons = [i.get("src") for i in icons if not (ROOT / str(i.get("src", ""))).is_file()]
        check(bool(manifest.get("name")) and manifest.get("start_url") == "/yeokdaegapick/"
              and manifest.get("display") == "standalone" and bool(icons) and not missing_icons,
              f"manifest.webmanifest 파싱 OK · 아이콘 {len(icons)}개",
              f"manifest.webmanifest 이상 (아이콘 누락 {missing_icons})")
    except json.JSONDecodeError as exc:
        fail_lines.append(f"manifest.webmanifest 파싱 실패: {exc}")

    return report()


def report() -> int:
    for line in ok_lines:
        print("  OK   " + line)
    for line in fail_lines:
        print("  FAIL " + line)
    print(f"\n통과 {len(ok_lines)} · 실패 {len(fail_lines)}")
    return 1 if fail_lines else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""미니앱 원본(miniapps/coupang-deal-site/index.html)을 웹 배포용으로 변환한다.

사용:
    python3 work/yeokdaegapick-web/build_web.py

- 원본 미니앱 파일은 건드리지 않고 work/yeokdaegapick-web/index.html 만 새로 쓴다.
- 여러 번 실행해도 결과가 같다(멱등). 상품·이미지·스크립트는 그대로 복사된다.
- 상품 갱신은 원본을 갱신한 뒤 이 스크립트를 다시 돌리고 commit/push 하면 된다.
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "miniapps/coupang-deal-site/index.html"
SRC_IMAGES = ROOT / "miniapps/coupang-deal-site/images"
OUT_DIR = Path(__file__).resolve().parent
OUT = OUT_DIR / "index.html"

META_BLOCK = '''  <meta name="description" content="역대가픽 · 실시간 최저가 — 쿠팡 골드박스·역대최저가 특가를 한눈에 모아 보여주는 사이트입니다." />
  <meta name="theme-color" content="#F2F4F6" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="역대가픽 · 실시간 최저가" />
  <meta property="og:description" content="오늘 가장 인기 있는 특가부터 — 쿠팡 골드박스·역대최저가 특가 모음" />
  <link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin />
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.min.css" />
'''

WEB_CSS = '''    /* ===== 웹 배포용 보완 (build_web.py가 추가) ===== */
    /* 데스크톱 넓은 화면: 3열 그리드 */
    @media (min-width: 1080px) {
      .app-shell {
        max-width: 1180px;
      }
      .deal-grid {
        grid-template-columns: repeat(3, minmax(0, 1fr));
      }
      .hotdeal-search-wrap,
      .cat-menu-wrap,
      .section-toolbar {
        padding-left: 0;
        padding-right: 0;
      }
    }

    /* 하단 탭이 3개이므로 4칸 그리드를 3칸으로 보정 */
    .bottom-nav-inner {
      grid-template-columns: repeat(3, minmax(0, 1fr));
    }

    /* 외부(쿠팡 파트너스) 링크는 새 탭에서 열기 */
    a[href^="https://link.coupang.com"],
    a[href^="https://coupa.ng"] {
      text-decoration: none;
    }
'''

SECURE_JS = '''    // 새 탭 열기 보정 (동적으로 추가되는 쿠팡 링크 포함)
    function secureExternalLinks() {
      document.querySelectorAll('a[href^="https://link.coupang.com"], a[href^="https://coupa.ng"]').forEach(a => {
        a.target = "_blank";
        a.rel = "noopener noreferrer";
      });
    }
    secureExternalLinks();

    renderAll();
    secureExternalLinks();
  </script>'''

REL = ' target="_blank" rel="noopener noreferrer"'


def add_target(tag: str) -> str:
    if "target=" in tag:
        return tag
    return tag[:-1].rstrip() + REL + ">"


def build() -> str:
    s = SRC.read_text(encoding="utf-8")

    viewport = '  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />\n'
    if "pretendard.min.css" not in s:
        s = s.replace(viewport, viewport + META_BLOCK, 1)

    if "@media (min-width: 1080px)" not in s:
        s = s.replace("  </style>\n</head>", WEB_CSS + "  </style>\n</head>", 1)

    # 정적 <a> 태그의 쿠팡 링크에 새 탭 속성
    s = re.sub(r'<a\b[^>]*href="https://link\.coupang\.com[^"]*"[^>]*>', lambda m: add_target(m.group(0)), s)

    # JS 템플릿이 만드는 링크
    s = s.replace('<a class="buy-btn" href="${d.url}">최저가 보기</a>',
                  '<a class="buy-btn" href="${d.url}"' + REL + '>최저가 보기</a>')
    s = s.replace('<a class="full-cta" href="${d.url}">쿠팡에서 최저가로 구매하기</a>',
                  '<a class="full-cta" href="${d.url}"' + REL + '>쿠팡에서 최저가로 구매하기</a>')

    if "secureExternalLinks" not in s:
        s = s.replace("    renderAll();\n  </script>", SECURE_JS)
    return s


def main() -> None:
    html = build()
    OUT.write_text(html, encoding="utf-8")
    dst_images = OUT_DIR / "images"
    if dst_images.exists():
        shutil.rmtree(dst_images)
    shutil.copytree(SRC_IMAGES, dst_images)
    print(f"wrote {OUT} ({len(html):,} bytes) and {len(list(dst_images.iterdir()))} images")

    # 간단한 자체 점검
    checks = {
        "상품 27개": html.count('<article class="deal-card"') == 27,
        "Pretendard CDN": "pretendard.min.css" in html,
        "데스크톱 3열": "@media (min-width: 1080px)" in html,
        "하단 탭 3칸": "repeat(3, minmax(0, 1fr))" in html,
        "새 탭 링크 56+": html.count('target="_blank" rel="noopener noreferrer"') >= 56,
        "공정위 고지": "쿠팡 파트너스 활동의 일환으로" in html,
    }
    for name, ok in checks.items():
        print(("  OK   " if ok else "  FAIL ") + name)


if __name__ == "__main__":
    main()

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
  <meta property="og:image" content="https://letsdoitmin.github.io/yeokdaegapick/icons/icon-512.png" />
  <link rel="manifest" href="manifest.webmanifest" />
  <link rel="icon" type="image/png" href="icons/favicon.png" />
  <link rel="apple-touch-icon" href="icons/apple-touch-icon.png" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="default" />
  <meta name="apple-mobile-web-app-title" content="역대가픽" />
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
      .top3-section,
      .section-toolbar,
      .install-banner-wrap {
        padding-left: 0;
        padding-right: 0;
      }
    }

    /* 하단 탭 3칸 균등 */
    .bottom-nav-inner {
      grid-template-columns: repeat(3, minmax(0, 1fr));
    }

    /* 외부(쿠팡 파트너스) 링크는 새 탭에서 열기 */
    a[href^="https://link.coupang.com"],
    a[href^="https://coupa.ng"] {
      text-decoration: none;
    }

    /* 상단 헤더 앱 설치 버튼 */
    .install-pill-btn {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 10px 16px;
      border-radius: 999px;
      border: 1px solid rgba(49, 130, 246, 0.35);
      background: rgba(49, 130, 246, 0.12);
      color: #3182F6;
      font-family: inherit;
      font-size: 14px;
      font-weight: 700;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
    }

    /* 히어로 아래 앱 설치 유도 배너 */
    .install-banner-wrap {
      padding: 0 16px 12px;
    }
    .install-banner {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 14px 16px;
      border-radius: 18px;
      background: var(--surface);
      border: 1px solid var(--border);
      box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04);
    }
    .install-banner-left {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }
    .install-banner-icon {
      width: 36px;
      height: 36px;
      border-radius: 10px;
      flex-shrink: 0;
      object-fit: cover;
    }
    .install-banner-title {
      font-size: 13.5px;
      font-weight: 700;
      color: var(--text-primary);
      line-height: 1.3;
    }
    .install-banner-sub {
      font-size: 11.5px;
      color: var(--text-secondary);
      margin-top: 2px;
    }
    .install-banner-actions {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-shrink: 0;
    }
    .install-cta-btn {
      border: none;
      border-radius: 12px;
      background: #3182F6;
      color: #FFFFFF;
      font-family: inherit;
      font-size: 14.5px;
      font-weight: 700;
      padding: 11px 18px;
      cursor: pointer;
      white-space: nowrap;
    }
    .install-close-btn {
      border: none;
      background: transparent;
      color: var(--text-tertiary);
      font-size: 15px;
      line-height: 1;
      padding: 4px;
      cursor: pointer;
    }

    /* 앱 설치 안내 모달 */
    .pwa-modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.48);
      z-index: 120;
      display: none;
      align-items: flex-end;
      justify-content: center;
    }
    .pwa-modal-backdrop.open {
      display: flex;
    }
    .pwa-sheet {
      background: var(--surface);
      width: 100%;
      max-width: 480px;
      border-radius: 24px 24px 0 0;
      padding: 14px 20px calc(24px + env(safe-area-inset-bottom));
      box-sizing: border-box;
    }
    .pwa-sheet-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 14px;
    }
    .pwa-sheet-title {
      font-size: 17px;
      font-weight: 800;
      color: var(--text-primary);
    }
    .pwa-step-list {
      display: flex;
      flex-direction: column;
      gap: 10px;
      margin-bottom: 16px;
    }
    .pwa-step {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 12px;
      border-radius: 14px;
      background: var(--bg);
      font-size: 13.5px;
      font-weight: 600;
      color: var(--text-primary);
      line-height: 1.45;
    }
    .pwa-step-num {
      width: 24px;
      height: 24px;
      border-radius: 999px;
      background: #3182F6;
      color: #FFFFFF;
      font-size: 12px;
      font-weight: 800;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }
    .pwa-confirm-btn {
      width: 100%;
      border: none;
      border-radius: 14px;
      background: #3182F6;
      color: #FFFFFF;
      font-family: inherit;
      font-size: 15px;
      font-weight: 700;
      padding: 13px;
      cursor: pointer;
    }
'''

HEADER_BTN_HTML = '''      <button type="button" id="headerInstallBtn" class="install-pill-btn">📲 앱 설치</button>
    </header>'''

INSTALL_BANNER_HTML = '''      </section>

      <div class="install-banner-wrap" id="installBannerWrap">
        <div class="install-banner">
          <div class="install-banner-left">
            <img class="install-banner-icon" src="icons/icon-192.png" alt="역대가픽 앱 아이콘" />
            <div>
              <div class="install-banner-title">홈 화면에 앱으로 추가하기</div>
              <div class="install-banner-sub">앱스토어 설치 없이 3초 만에 앱처럼 바로 열어요</div>
            </div>
          </div>
          <div class="install-banner-actions">
            <button type="button" id="bannerInstallBtn" class="install-cta-btn">앱 설치</button>
            <button type="button" id="bannerCloseBtn" class="install-close-btn" aria-label="배너 닫기">✕</button>
          </div>
        </div>
      </div>'''

PWA_MODAL_HTML = '''  <!-- 홈 화면 추가 안내 모달 -->
  <div class="pwa-modal-backdrop" id="pwaGuideModal">
    <div class="pwa-sheet">
      <div class="sheet-handle"></div>
      <div class="pwa-sheet-head">
        <div class="pwa-sheet-title">📲 홈 화면에 앱으로 추가하기</div>
        <button type="button" id="pwaModalCloseBtn" class="install-close-btn" aria-label="닫기">✕</button>
      </div>
      <div class="pwa-step-list" id="pwaStepList"></div>
      <button type="button" id="pwaModalOkBtn" class="pwa-confirm-btn">확인</button>
    </div>
  </div>
</body>'''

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

    // PWA 서비스 워커 등록 및 홈 화면 추가(앱 설치) 제어
    if ("serviceWorker" in navigator) {
      window.addEventListener("load", () => {
        navigator.serviceWorker.register("./sw.js").catch(() => {});
      });
    }

    function initPwaInstall() {
      const isStandalone = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
      const headerBtn = document.getElementById("headerInstallBtn");
      const bannerWrap = document.getElementById("installBannerWrap");
      const bannerBtn = document.getElementById("bannerInstallBtn");
      const closeBtn = document.getElementById("bannerCloseBtn");
      const modal = document.getElementById("pwaGuideModal");
      const stepList = document.getElementById("pwaStepList");
      const modalClose = document.getElementById("pwaModalCloseBtn");
      const modalOk = document.getElementById("pwaModalOkBtn");

      if (isStandalone) {
        if (headerBtn) headerBtn.style.display = "none";
        if (bannerWrap) bannerWrap.style.display = "none";
        return;
      }

      if (localStorage.getItem("pwa_banner_dismissed") === "1" && bannerWrap) {
        bannerWrap.style.display = "none";
      }

      let deferredPrompt = null;
      window.addEventListener("beforeinstallprompt", (e) => {
        e.preventDefault();
        deferredPrompt = e;
      });

      window.addEventListener("appinstalled", () => {
        deferredPrompt = null;
        if (headerBtn) headerBtn.style.display = "none";
        if (bannerWrap) bannerWrap.style.display = "none";
      });

      function openGuideModal() {
        const ua = navigator.userAgent || "";
        const isIOS = /iPhone|iPad|iPod/i.test(ua);
        const isAndroid = /Android/i.test(ua);
        if (isIOS) {
          stepList.innerHTML = `
            <div class="pwa-step"><span class="pwa-step-num">1</span><span>브라우저 하단(또는 상단)의 <strong>공유 버튼(⬆️)</strong>을 눌러주세요.</span></div>
            <div class="pwa-step"><span class="pwa-step-num">2</span><span>메뉴를 내려 <strong>'홈 화면에 추가'</strong>를 선택해 주세요.</span></div>
            <div class="pwa-step"><span class="pwa-step-num">3</span><span>오른쪽 위 <strong>'추가'</strong>를 누르면 바탕화면에 앱 아이콘이 생겨요.</span></div>
          `;
        } else if (isAndroid) {
          stepList.innerHTML = `
            <div class="pwa-step"><span class="pwa-step-num">1</span><span>브라우저 오른쪽 위 <strong>메뉴(⋮)</strong> 버튼을 눌러주세요.</span></div>
            <div class="pwa-step"><span class="pwa-step-num">2</span><span><strong>'앱 설치'</strong> 또는 <strong>'홈 화면에 추가'</strong>를 눌러주세요.</span></div>
            <div class="pwa-step"><span class="pwa-step-num">3</span><span><strong>'설치'</strong>를 누르면 일반 앱처럼 바로 실행할 수 있어요.</span></div>
          `;
        } else {
          stepList.innerHTML = `
            <div class="pwa-step"><span class="pwa-step-num">1</span><span>브라우저 주소창 오른쪽의 <strong>앱 설치(⊕)</strong> 아이콘 또는 메뉴(⋮)를 눌러주세요.</span></div>
            <div class="pwa-step"><span class="pwa-step-num">2</span><span><strong>'역대가픽 설치'</strong>를 누르면 PC/모바일 앱처럼 독립 창으로 열려요.</span></div>
          `;
        }
        modal.classList.add("open");
      }

      async function handleInstallClick() {
        if (deferredPrompt) {
          deferredPrompt.prompt();
          const choice = await deferredPrompt.userChoice;
          deferredPrompt = null;
          if (choice && choice.outcome === "accepted" && bannerWrap) {
            bannerWrap.style.display = "none";
          }
          return;
        }
        openGuideModal();
      }

      if (headerBtn) headerBtn.addEventListener("click", handleInstallClick);
      if (bannerBtn) bannerBtn.addEventListener("click", handleInstallClick);
      if (closeBtn) {
        closeBtn.addEventListener("click", () => {
          if (bannerWrap) bannerWrap.style.display = "none";
          localStorage.setItem("pwa_banner_dismissed", "1");
        });
      }
      [modalClose, modalOk].forEach((el) => {
        if (el) el.addEventListener("click", () => modal.classList.remove("open"));
      });
      if (modal) {
        modal.addEventListener("click", (e) => {
          if (e.target === modal) modal.classList.remove("open");
        });
      }
    }
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", initPwaInstall);
    } else {
      initPwaInstall();
    }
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

    if 'id="headerInstallBtn"' not in s:
        s = s.replace("    </header>", HEADER_BTN_HTML, 1)

    if 'id="installBannerWrap"' not in s:
        # 설치 배너는 히어로·Top3 아래, 카테고리 칩 바로 위에 넣는다.
        banner_block = INSTALL_BANNER_HTML.split("\n", 2)[2]
        anchor = '      <div class="cat-menu-wrap">'
        if anchor in s and 'class="top3-section"' in s:
            s = s.replace(anchor, banner_block + '\n\n' + anchor, 1)
        else:
            s = s.replace('      </section>\n\n      <div class="cat-menu-wrap">', INSTALL_BANNER_HTML + '\n\n      <div class="cat-menu-wrap">', 1)

    if 'id="pwaGuideModal"' not in s:
        s = s.replace("</body>", PWA_MODAL_HTML, 1)

    # 정적 <a> 태그의 쿠팡 링크에 새 탭 속성
    s = re.sub(r'<a\b[^>]*href="https://link\.coupang\.com[^"]*"[^>]*>', lambda m: add_target(m.group(0)), s)

    # JS 템플릿이 만드는 링크
    s = s.replace('<a class="buy-btn" href="${d.url}">최저가 보기</a>',
                  '<a class="buy-btn" href="${d.url}"' + REL + '>최저가 보기</a>')
    s = s.replace('<a class="buy-btn" href="${hrefUrl}">최저가 보기</a>',
                  '<a class="buy-btn" href="${hrefUrl}"' + REL + '>최저가 보기</a>')
    s = s.replace('<a class="full-cta" href="${d.url}">쿠팡에서 최저가로 구매하기</a>',
                  '<a class="full-cta" href="${d.url}"' + REL + '>쿠팡에서 최저가로 구매하기</a>')
    s = s.replace('<a class="full-cta" href="${escapeHtml(safeUrl(d.url))}">${d.isCustom ? \'쿠팡에서 현재가 확인하기\' : \'쿠팡에서 최저가로 구매하기\'}</a>',
                  '<a class="full-cta" href="${escapeHtml(safeUrl(d.url))}"' + REL + '>${d.isCustom ? \'쿠팡에서 현재가 확인하기\' : \'쿠팡에서 최저가로 구매하기\'}</a>')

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
        "Top3 카드 3장": html.count('<a class="top3-card"') == 3 and 'href="https://link.coupang.com/a/' in html[html.index('id="top3Section"'):html.index('id="top3Section"') + 4000],
        "Pretendard CDN": "pretendard.min.css" in html,
        "데스크톱 3열": "@media (min-width: 1080px)" in html,
        "하단 탭 3칸": "repeat(3, minmax(0, 1fr))" in html,
        "새 탭 링크 56+": html.count('target="_blank" rel="noopener noreferrer"') >= 56,
        "공정위 고지": "쿠팡 파트너스 활동의 일환으로" in html,
        "PWA 매니페스트": 'rel="manifest"' in html,
        "앱 설치 버튼": 'id="bannerInstallBtn"' in html and 'id="headerInstallBtn"' in html,
        "OG 이미지": 'property="og:image"' in html,
    }
    for name, ok in checks.items():
        print(("  OK   " if ok else "  FAIL ") + name)


if __name__ == "__main__":
    main()

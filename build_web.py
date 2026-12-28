#!/usr/bin/env python3
"""미니앱 원본(miniapps/coupang-deal-site/index.html)을 웹 배포용으로 변환한다.

사용:
    python3 work/yeokdaegapick-web/build_web.py

- 원본 미니앱 파일은 건드리지 않고 work/yeokdaegapick-web/ 아래에 배포본을 새로 쓴다.
  · index.html  — 웹 배포용 페이지(SEO 메타·JSON-LD·계측 훅 포함)
  · deals.json  — 상품 데이터 표준 내보내기 (파트너스 API 승인 뒤 외부 연동용)
  · sitemap.xml / robots.txt — 검색엔진 색인용
- 여러 번 실행해도 결과가 같다(멱등). 상품·이미지·스크립트는 그대로 복사된다.
- 상품 갱신은 원본을 갱신한 뒤 이 스크립트를 다시 돌리고 commit/push 하면 된다.
"""
import json
import math
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "miniapps/coupang-deal-site/index.html"
SRC_IMAGES = ROOT / "miniapps/coupang-deal-site/images"
OUT_DIR = Path(__file__).resolve().parent
OUT = OUT_DIR / "index.html"

SITE_URL = "https://letsdoitmin.github.io/yeokdaegapick/"
SITE_NAME = "역대가픽"
SITE_TITLE = "역대가픽 · 실시간 최저가"
SITE_DESCRIPTION = "역대가픽 — 쿠팡 골드박스·역대최저가 핫딜을 한눈에. 오늘의 특가 Top3와 할인율·가격 추이 그래프로 실시간 최저가 27종을 비교하고 쿠팡으로 바로 이동하세요."
SITE_KEYWORDS = "역대가픽, 쿠팡 특가, 쿠팡 골드박스, 핫딜, 역대최저가, 최저가 비교, 쿠팡 파트너스, 오늘의 특가, 할인 정보"
OG_DESCRIPTION = "오늘 가장 인기 있는 특가부터 — 쿠팡 골드박스·역대최저가 특가 모음"
OG_IMAGE_URL = SITE_URL + "og-image.png"  # 1200x630 공유 카드 (저장소에 함께 커밋)
DISCLOSURE = "이 게시물은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
PRICE_NOTICE = "가격은 수집 시점 기준이며 쿠팡에서 실시간 변동될 수 있습니다."
KST = timezone(timedelta(hours=9))

# ===== 방문·클릭 계측 (선택) =====
# 아래 둘 중 하나만 채우고 이 스크립트를 다시 돌리면 계측이 바로 켜진다.
# 둘 다 비어 있으면 외부 계측 스크립트를 전혀 넣지 않는다(현재 기본 상태).
ANALYTICS = {
    "cloudflare_token": "",   # Cloudflare Web Analytics 사이트 토큰 — 페이지뷰·유입경로·방문자 자동 집계
    "goatcounter_code": "",   # GoatCounter 사이트 코드(예: "yeokdaegapick") — 페이지뷰 + 상품별 쿠팡 클릭 이벤트
}

META_BLOCK = f'''  <meta name="description" content="{SITE_DESCRIPTION}" />
  <meta name="keywords" content="{SITE_KEYWORDS}" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{SITE_URL}" />
  <link rel="sitemap" type="application/xml" href="{SITE_URL}sitemap.xml" />
  <meta name="theme-color" content="#FFFFFF" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="{SITE_NAME}" />
  <meta property="og:locale" content="ko_KR" />
  <meta property="og:title" content="{SITE_TITLE}" />
  <meta property="og:description" content="{OG_DESCRIPTION}" />
  <meta property="og:url" content="{SITE_URL}" />
  <meta property="og:image" content="{OG_IMAGE_URL}" />
  <meta property="og:image:type" content="image/png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="{SITE_NAME} — 쿠팡 골드박스·역대최저가 특가 모음" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{SITE_TITLE}" />
  <meta name="twitter:description" content="{OG_DESCRIPTION}" />
  <meta name="twitter:image" content="{OG_IMAGE_URL}" />
  <meta name="twitter:image:alt" content="{SITE_NAME} — 쿠팡 골드박스·역대최저가 특가 모음" />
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
      .top-header,
      .today-line,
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
      padding: 8px 12px;
      border-radius: 999px;
      border: none;
      background: var(--blue-soft);
      color: #3182F6;
      font-family: inherit;
      font-size: 12.5px;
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
      padding: 12px 14px;
      border-radius: 14px;
      background: var(--surface-alt);
      border: 1px solid var(--line);
    }
    .install-banner-left {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }
    .install-banner-icon {
      width: 32px;
      height: 32px;
      border-radius: 8px;
      flex-shrink: 0;
      object-fit: cover;
    }
    .install-banner-title {
      font-size: 13px;
      font-weight: 700;
      color: var(--text-primary);
      line-height: 1.3;
    }
    .install-banner-sub {
      font-size: 11.5px;
      color: var(--text-tertiary);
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
      border-radius: 10px;
      background: #3182F6;
      color: #FFFFFF;
      font-family: inherit;
      font-size: 13px;
      font-weight: 700;
      padding: 9px 14px;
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
      border-radius: 12px;
      background: var(--surface-alt);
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

HEADER_BTN_HTML = '''      <button type="button" id="headerInstallBtn" class="install-pill-btn">앱 설치</button>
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

ANALYTICS_HTML = r'''  <!-- 역대가픽 방문·클릭 계측 훅 (build_web.py가 생성) — ANALYTICS 설정이 비어 있으면 외부 스크립트를 넣지 않는다 -->
  <script>
    (function () {
      var cfg = __YDP_CONFIG__;
      var providers = [];
      if (cfg.cloudflareToken) providers.push("cloudflare");
      if (cfg.goatcounterCode) providers.push("goatcounter");

      function detectSource() {
        try {
          var qs = new URLSearchParams(window.location.search);
          var q = qs.get("utm_source") || qs.get("src") || qs.get("from") || "";
          if (q) {
            q = q.toLowerCase().replace(/[^a-z0-9_-]+/g, "-").slice(0, 40);
            try { sessionStorage.setItem("ydp_src", q); } catch (_) {}
            return q;
          }
          var saved = "";
          try { saved = sessionStorage.getItem("ydp_src") || ""; } catch (_) {}
          if (saved) return saved;
          var ref = document.referrer || "";
          if (!ref) return "direct";
          var host = "";
          try { host = new URL(ref).hostname.replace(/^www\./, ""); } catch (_) {}
          if (/youtube\.com$|youtu\.be$/.test(host)) return "youtube";
          if (/instagram\.com$/.test(host)) return "instagram";
          if (/(^|\.)google\./.test(host)) return "google";
          if (/(^|\.)naver\.com$/.test(host)) return "naver";
          if (/(^|\.)coupang\.com$/.test(host)) return "coupang";
          if (/github\.io$/.test(host)) return "github-pages";
          return host || "referral";
        } catch (_) {
          return "unknown";
        }
      }

      var pendingGc = [];
      function gcPath(rec) {
        var parts = ["", rec.event];
        if (rec.placement) parts.push(rec.placement);
        if (rec.deal_id) parts.push(rec.deal_id);
        if (rec.source) parts.push(rec.source);
        return parts.join("/");
      }
      function sendGoatCounter(rec) {
        if (providers.indexOf("goatcounter") < 0) return;
        var path = gcPath(rec);
        var g = window.goatcounter;
        if (g && typeof g.count === "function") {
          g.count({ path: path, title: rec.event + " · " + (rec.placement || "-") + " · " + (rec.deal_id || "-"), event: true });
        } else {
          pendingGc.push({ path: path, title: rec.event + " · " + (rec.placement || "-") + " · " + (rec.deal_id || "-") });
        }
      }
      function flushGoatCounter() {
        var g = window.goatcounter;
        if (!g || typeof g.count !== "function") return;
        while (pendingGc.length) {
          var ev = pendingGc.shift();
          g.count({ path: ev.path, title: ev.title, event: true });
        }
      }

      var api = {
        version: 1,
        enabled: providers.length > 0,
        providers: providers,
        source: detectSource(),
        events: [],
        track: function (event, params) {
          var rec = { event: event, source: api.source };
          if (params) {
            for (var k in params) {
              if (Object.prototype.hasOwnProperty.call(params, k)) rec[k] = params[k];
            }
          }
          api.events.push(rec);
          if (api.events.length > 100) api.events.shift();
          sendGoatCounter(rec);
        }
      };
      window.YDP_ANALYTICS = api;

      // 쿠팡 파트너스 링크 클릭 계측 — 어떤 자리(Top3·목록·상세·찜)에서 눌렀는지 기록한다.
      // 카드의 .buy-btn이 stopPropagation을 호출하므로 캡처 단계에서 먼저 받는다.
      document.addEventListener("click", function (e) {
        var el = e.target && e.target.closest ? e.target.closest('a[href^="https://link.coupang.com"], a[href^="https://coupa.ng"]') : null;
        if (!el) return;
        var href = el.getAttribute("href") || "";
        var placement = "other";
        if (el.closest("#top3Section")) placement = "top3";
        else if (el.closest("#detailModal")) placement = "detail";
        else if (el.closest("#favGrid")) placement = "favorites";
        else if (el.closest("#dealGrid")) placement = "list";
        var dealId = el.getAttribute("data-cta-id") || "";
        if (!dealId && el.closest("[data-id]")) dealId = el.closest("[data-id]").getAttribute("data-id") || "";
        if (!dealId && cfg.links && cfg.links[href]) dealId = cfg.links[href];
        api.track("coupang_click", { placement: placement, deal_id: dealId || "unknown", href: href });
      }, true);

      // 계측 켜기: 설정 값이 있을 때만 외부 스크립트를 넣는다 (가짜 ID·꺼진 스크립트 없음)
      if (cfg.cloudflareToken) {
        var cf = document.createElement("script");
        cf.defer = true;
        cf.src = "https://static.cloudflareinsights.com/beacon.min.js";
        cf.setAttribute("data-cf-beacon", JSON.stringify({ token: cfg.cloudflareToken }));
        document.head.appendChild(cf);
      }
      if (cfg.goatcounterCode) {
        var gc = document.createElement("script");
        gc.async = true;
        gc.src = "https://gc.zgo.at/count.js";
        gc.setAttribute("data-goatcounter", "https://" + cfg.goatcounterCode + ".goatcounter.com/count");
        gc.addEventListener("load", flushGoatCounter);
        document.head.appendChild(gc);
      }
    })();
  </script>
'''


def parse_initial_deals(html: str) -> list:
    """INITIAL_DEALS(JS 객체 리터럴 배열)를 파이썬 dict 리스트로 읽는다."""
    m = re.search(r"const INITIAL_DEALS\s*=\s*(\[.*?\n\s*\]);", html, re.S)
    if not m:
        raise SystemExit("INITIAL_DEALS 블록을 찾지 못했습니다.")
    js = re.sub(r'^(\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', m.group(1), flags=re.M)
    js = re.sub(r",(\s*[}\]])", r"\1", js)
    deals = json.loads(js)
    if not isinstance(deals, list) or not deals:
        raise SystemExit("INITIAL_DEALS 파싱 결과가 비어 있습니다.")
    return deals


def parse_updated_text(html: str) -> str:
    m = re.search(r'id="updatedAt">\s*([^<]*?)\s*<', html)
    if not m:
        raise SystemExit("기준 시각(id=updatedAt)을 찾지 못했습니다.")
    return m.group(1)


def parse_updated_at(updated_text: str) -> datetime:
    m = re.search(r"(\d{1,2})\.(\d{1,2})\s+(\d{1,2}):(\d{2})", updated_text)
    if not m:
        raise SystemExit(f"기준 시각 형식을 읽지 못했습니다: {updated_text!r}")
    month, day, hour, minute = map(int, m.groups())
    now = datetime.now(KST)
    year = now.year
    if month - now.month > 6:   # 12월 → 1월을 넘어갈 때
        year -= 1
    return datetime(year, month, day, hour, minute, tzinfo=KST)


def discount_pct(price: int, original: int, status: str = "active") -> int:
    """사이트 JS의 calcDisc와 같은 할인율 계산(반올림)."""
    if status == "ended" or not original or original <= price:
        return 0
    return int(math.floor((original - price) / original * 100 + 0.5))


def build_deals_payload(deals: list, updated_at: datetime, updated_text: str) -> dict:
    items = []
    for d in deals:
        status = d.get("status") or "active"
        price = int(d["price"])
        original = int(d.get("origPrice") or 0)
        image = str(d.get("image") or "").lstrip("./")
        items.append({
            "id": d["id"],
            "title": d["title"],
            "category": d.get("category", ""),
            "price": price,
            "original_price": original,
            "discount_pct": discount_pct(price, original, status),
            "unit_price": d.get("unitText", ""),
            "url": d["url"],
            "image": SITE_URL + image if image else "",
            "is_lowest": bool(d.get("isLowest")),
            "status": status,
            "is_goldbox": bool(d.get("isGoldbox")),
            "rocket": bool(d.get("rocket")),
            "popular": d.get("popular", 0),
        })
    return {
        "site": SITE_TITLE,
        "site_url": SITE_URL,
        "updated_at": updated_at.isoformat(),
        "updated_at_label": updated_text,
        "count": len(items),
        "currency": "KRW",
        "price_notice": PRICE_NOTICE,
        "disclosure": DISCLOSURE,
        "items": items,
    }


def build_jsonld(deals: list, updated_at: datetime, updated_text: str) -> str:
    """WebSite + 대표 ItemList(인기순) JSON-LD. 가격 변동 가능성은 설명에 명시한다."""
    ordered = sorted(deals, key=lambda d: (1 if d.get("status") == "ended" else 0, -(d.get("popular") or 0)))
    stamp = updated_text.replace("기준", "").strip()
    elements = []
    for i, d in enumerate(ordered, 1):
        status = d.get("status") or "active"
        img = str(d.get("image") or "").lstrip("./")
        elements.append({
            "@type": "ListItem",
            "position": i,
            "item": {
                "@type": "Product",
                "name": d["title"],
                "sku": d["id"],
                "category": d.get("category", ""),
                "image": SITE_URL + img,
                "url": d["url"],
                "offers": {
                    "@type": "Offer",
                    "price": int(d["price"]),
                    "priceCurrency": "KRW",
                    "availability": "https://schema.org/OutOfStock" if status == "ended" else "https://schema.org/InStock",
                    "itemCondition": "https://schema.org/NewCondition",
                    "url": d["url"],
                    "seller": {"@type": "Organization", "name": "쿠팡"},
                },
            },
        })
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": SITE_URL + "#website",
                "name": SITE_NAME,
                "alternateName": SITE_TITLE,
                "url": SITE_URL,
                "description": SITE_DESCRIPTION,
                "inLanguage": "ko-KR",
                "dateModified": updated_at.isoformat(),
            },
            {
                "@type": "ItemList",
                "@id": SITE_URL + "#deals",
                "name": f"오늘의 쿠팡 특가 {len(deals)}종",
                "description": f"가격은 {stamp} 수집 기준이며 쿠팡에서 실시간 변동될 수 있습니다. {DISCLOSURE}",
                "numberOfItems": len(elements),
                "itemListElement": elements,
            },
        ],
    }
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return js.replace("</", "<\\/")


def build_sitemap(deals: list, updated_at: datetime) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
        "  <url>",
        f"    <loc>{SITE_URL}</loc>",
        f"    <lastmod>{updated_at.isoformat()}</lastmod>",
        "    <changefreq>daily</changefreq>",
        "    <priority>1.0</priority>",
    ]
    for d in deals:
        img = str(d.get("image") or "").lstrip("./")
        if not img:
            continue
        lines.append("    <image:image>")
        lines.append(f"      <image:loc>{xml_escape(SITE_URL + img)}</image:loc>")
        lines.append(f"      <image:title>{xml_escape(d['title'])}</image:title>")
        lines.append("    </image:image>")
    lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def build_robots() -> str:
    return "User-agent: *\nAllow: /\n\nSitemap: " + SITE_URL + "sitemap.xml\n"


def build_analytics_html(deals: list) -> str:
    cfg = {
        "cloudflareToken": (ANALYTICS.get("cloudflare_token") or "").strip(),
        "goatcounterCode": (ANALYTICS.get("goatcounter_code") or "").strip(),
        "links": {str(d.get("url")): d["id"] for d in deals if d.get("url")},
    }
    return ANALYTICS_HTML.replace("__YDP_CONFIG__", json.dumps(cfg, ensure_ascii=False))


OG_FONT_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
]


def build_og_image(html: str, deals: list) -> bool:
    """1200x630 공유 카드(og-image.png)를 현재 Top3 기준으로 다시 그린다.
    Pillow·한글 폰트가 없으면 기존 파일을 그대로 두고 False를 돌려준다."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return False
    font_path = next((p for p in OG_FONT_CANDIDATES if Path(p).is_file()), None)
    if not font_path:
        return False

    cards = re.findall(
        r'<a class="top3-card".*?<img src="(images/[^"]+)".*?'
        r'<span class="top3-name">([^<]+)</span>.*?'
        r'<span class="top3-disc">(\d+%)</span>.*?'
        r'<span class="top3-price">([^<]+)</span>',
        html, re.S,
    )[:3]
    if len(cards) < 3:
        return False
    shown_discs = [int(x) for x in re.findall(r'<span class="discount-pct">(\d+)%</span>', html)]
    max_disc = max(shown_discs) if shown_discs else max(
        (discount_pct(int(d["price"]), int(d.get("origPrice") or 0)) for d in deals), default=0
    )

    W, H = 1200, 630
    BLUE = (49, 130, 246)
    BLUE_SOFT = (232, 243, 255)
    INK = (25, 31, 40)
    SUB = (78, 89, 104)
    GRAY = (139, 149, 161)
    LINE = (229, 232, 235)
    CARD = (249, 250, 251)
    RED = (240, 68, 82)

    def font(size):
        return ImageFont.truetype(font_path, size)

    def bold_text(draw, xy, text, fnt, fill, stroke=1):
        draw.text(xy, text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=fill)

    img = Image.new("RGB", (W, H), (255, 255, 255))
    blob = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blob)
    bd.ellipse((760, -260, 1460, 440), fill=(232, 243, 255, 255))
    bd.ellipse((-260, 430, 420, 1110), fill=(244, 248, 255, 255))
    img = Image.alpha_composite(img.convert("RGBA"), blob).convert("RGB")
    d = ImageDraw.Draw(img)

    x = 64
    pill_text = "쿠팡 골드박스 · 역대최저가"
    f_pill = font(24)
    tw = d.textlength(pill_text, font=f_pill)
    d.rounded_rectangle((x, 62, x + tw + 40, 108), radius=23, fill=BLUE_SOFT)
    d.text((x + 20, 85), pill_text, font=f_pill, fill=BLUE, anchor="lm")

    bold_text(d, (x - 4, 128), "역대가픽", font(128), INK, stroke=4)
    bold_text(d, (x, 300), "오늘의 특가를 한눈에", font(44), SUB, stroke=1)

    f_badge = font(30)
    by = 396
    d.rounded_rectangle((x, by, x + 262, by + 58), radius=14, fill=(255, 240, 241))
    d.text((x + 131, by + 29), f"최대 {max_disc}% 할인", font=f_badge, fill=RED, anchor="mm")
    d.rounded_rectangle((x + 276, by, x + 276 + 262, by + 58), radius=14, fill=BLUE_SOFT)
    d.text((x + 276 + 131, by + 29), f"오늘의 특가 {len(deals)}종", font=f_badge, fill=BLUE, anchor="mm")
    d.text((x, 546), "letsdoitmin.github.io/yeokdaegapick", font=font(24), fill=GRAY, anchor="lm")

    cx0, cx1 = 690, 1136
    card_h, gap = 168, 14
    top_y = (H - (card_h * 3 + gap * 2)) // 2
    f_rank = font(20)
    f_disc = font(32)
    f_price = font(28)
    f_unit = font(19)
    tsize = 124

    for i, (img_path, name, disc, price) in enumerate(cards):
        y = top_y + i * (card_h + gap)
        d.rounded_rectangle((cx0, y, cx1, y + card_h), radius=22, fill=CARD, outline=LINE, width=2)

        tx, ty = cx0 + 18, y + (card_h - tsize) // 2
        d.rounded_rectangle((tx, ty, tx + tsize, ty + tsize), radius=18, fill=(255, 255, 255), outline=LINE, width=1)
        try:
            im = Image.open(OUT_DIR / img_path).convert("RGBA")
            scale = min((tsize - 12) / im.width, (tsize - 12) / im.height)
            nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
            im = im.resize((nw, nh), Image.LANCZOS)
            img.paste(im, (tx + (tsize - nw) // 2, ty + (tsize - nh) // 2), im)
        except Exception:
            pass
        d.ellipse((tx - 6, ty - 6, tx + 30, ty + 30), fill=BLUE)
        d.text((tx + 12, ty + 12), str(i + 1), font=f_rank, fill=(255, 255, 255), anchor="mm")

        tx2 = tx + tsize + 18
        name_w = cx1 - tx2 - 14
        f_name = font(26)
        for size in (26, 24, 22, 20):
            f_name = font(size)
            if d.textlength(name, font=f_name) <= name_w:
                break
        else:
            while len(name) > 2 and d.textlength(name + "…", font=f_name) > name_w:
                name = name[:-1]
            name += "…"
        d.text((tx2, y + 32), name, font=f_name, fill=INK, anchor="lm")
        disc_w = d.textlength(disc, font=f_disc)
        d.text((tx2, y + 86), disc, font=f_disc, fill=RED, anchor="lm")
        d.text((tx2 + disc_w + 10, y + 86), price, font=f_price, fill=INK, anchor="lm")
        d.text((tx2, y + 130), "쿠팡 특가 바로가기 →", font=f_unit, fill=GRAY, anchor="lm")

    img.save(OUT_DIR / "og-image.png", "PNG", optimize=True)
    return True


REL = ' target="_blank" rel="noopener noreferrer"'


def add_target(tag: str) -> str:
    if "target=" in tag:
        return tag
    return tag[:-1].rstrip() + REL + ">"


def build():
    s = SRC.read_text(encoding="utf-8")
    deals = parse_initial_deals(s)
    updated_text = parse_updated_text(s)
    updated_at = parse_updated_at(updated_text)

    viewport = '  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />\n'
    if "pretendard.min.css" not in s:
        jsonld = (
            '  <script type="application/ld+json">\n'
            f"    {build_jsonld(deals, updated_at, updated_text)}\n"
            "  </script>\n"
        )
        s = s.replace(viewport, viewport + META_BLOCK + jsonld, 1)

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
    s = s.replace('<a class="buy-btn" href="${d.url}">쿠팡 보기 →</a>',
                  '<a class="buy-btn" href="${d.url}"' + REL + '>쿠팡 보기 →</a>')
    s = s.replace('<a class="buy-btn" href="${hrefUrl}">쿠팡 보기 →</a>',
                  '<a class="buy-btn" href="${hrefUrl}"' + REL + '>쿠팡 보기 →</a>')
    s = s.replace('<a class="full-cta" href="${d.url}">쿠팡에서 최저가로 구매하기</a>',
                  '<a class="full-cta" href="${d.url}"' + REL + '>쿠팡에서 최저가로 구매하기</a>')
    s = s.replace('<a class="full-cta" href="${escapeHtml(safeUrl(d.url))}">${d.isCustom ? \'쿠팡에서 현재가 확인하기\' : \'쿠팡에서 최저가로 구매하기\'}</a>',
                  '<a class="full-cta" href="${escapeHtml(safeUrl(d.url))}"' + REL + '>${d.isCustom ? \'쿠팡에서 현재가 확인하기\' : \'쿠팡에서 최저가로 구매하기\'}</a>')

    if "secureExternalLinks" not in s:
        s = s.replace("    renderAll();\n  </script>", SECURE_JS)

    if "YDP_ANALYTICS" not in s:
        s = s.replace("</body>", build_analytics_html(deals) + "</body>", 1)
    return s, deals, updated_at, updated_text


def main() -> None:
    html, deals, updated_at, updated_text = build()
    OUT.write_text(html, encoding="utf-8")
    dst_images = OUT_DIR / "images"
    if dst_images.exists():
        shutil.rmtree(dst_images)
    shutil.copytree(SRC_IMAGES, dst_images)

    payload = build_deals_payload(deals, updated_at, updated_text)
    (OUT_DIR / "deals.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "sitemap.xml").write_text(build_sitemap(deals, updated_at), encoding="utf-8")
    (OUT_DIR / "robots.txt").write_text(build_robots(), encoding="utf-8")
    og_ok = build_og_image(html, deals)
    print(
        f"wrote {OUT} ({len(html):,} bytes), deals.json ({payload['count']} items), "
        f"sitemap.xml, robots.txt, {'og-image.png' if og_ok else 'og-image.png(유지)'} and "
        f"{len(list(dst_images.iterdir()))} images"
    )
    if not (OUT_DIR / "og-image.png").is_file():
        print("  WARN og-image.png 없음 — Pillow·한글 폰트가 있는 환경에서 build_web.py를 다시 실행하세요.")

    static_links = set(re.findall(r'href="(https://link\.coupang\.com/a/[^"]+)"', html))
    img_refs = set(re.findall(r"images/[A-Za-z0-9_.\-]+", html))
    analytics_off = not ((ANALYTICS.get("cloudflare_token") or "").strip() or (ANALYTICS.get("goatcounter_code") or "").strip())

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
        "캐노니컬": f'<link rel="canonical" href="{SITE_URL}" />' in html,
        "OG·트위터 카드": 'property="og:url"' in html and 'property="og:locale" content="ko_KR"' in html and 'name="twitter:card" content="summary_large_image"' in html,
        "JSON-LD WebSite+ItemList": html.count("application/ld+json") == 1 and '"@type":"ItemList"' in html and f'"numberOfItems":{len(deals)}' in html,
        "계측 훅 YDP_ANALYTICS": "window.YDP_ANALYTICS" in html and "__YDP_CONFIG__" not in html,
        "계측 기본 꺼짐": (not analytics_off) or ('"cloudflareToken": ""' in html and '"goatcounterCode": ""' in html),
        "정적 쿠팡 링크 27개 이상": len(static_links) >= 27,
        "로컬 이미지 실재": bool(img_refs) and all((OUT_DIR / p).is_file() for p in img_refs),
        "deals.json 항목 수": payload["count"] == len(payload["items"]) == len(deals),
        "og-image.png 실재": (OUT_DIR / "og-image.png").is_file(),
        "sitemap·robots": "<urlset" in (OUT_DIR / "sitemap.xml").read_text(encoding="utf-8") and f"Sitemap: {SITE_URL}sitemap.xml" in (OUT_DIR / "robots.txt").read_text(encoding="utf-8"),
    }
    for name, ok in checks.items():
        print(("  OK   " if ok else "  FAIL ") + name)
    if not all(checks.values()):
        raise SystemExit("자체 점검 실패")


if __name__ == "__main__":
    main()

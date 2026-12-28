# 역대가픽 · 실시간 최저가

쿠팡 골드박스·역대최저가 특가를 한눈에 모아 보여주는 정적 웹사이트입니다.
GitHub Pages로 서비스됩니다.

- 사이트: https://letsdoitmin.github.io/yeokdaegapick/
- 구성: `index.html` + `images/` (상품 대표사진 27장) + `deals.json` + `sitemap.xml` + `robots.txt` + `manifest.webmanifest` + `sw.js` + `icons/` + `og-image.png`
- 기능: 검색, 카테고리 필터, 정렬, 찜하기(브라우저 localStorage), 상세 가격 그래프 팝업, PWA 홈 화면 추가

## 고지
이 사이트는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.
상품 링크는 쿠팡 파트너스 단축 링크(`link.coupang.com`)이며, 가격은 수집 시점 기준으로 변동될 수 있습니다.

## 갱신 방법 (미니앱 원본 → 웹)
원본은 피클 미니앱 소스 `miniapps/coupang-deal-site/` 이고, 웹 배포본은 그 복사본에
웹 전용 보완을 얹은 것입니다. 원본은 미니앱 규격 유지 때문에 건드리지 않습니다.

```bash
# 원본(miniapps/coupang-deal-site/index.html)이 갱신된 뒤:
python3 work/yeokdaegapick-web/build_web.py     # index.html·deals.json·sitemap·robots·og-image 재생성(멱등)
cd work/yeokdaegapick-web
git add -A && git commit -m "상품 갱신" && git push
```

`build_web.py`가 넣는 웹 전용 보완:
- Pretendard 웹폰트 CDN(jsDelivr)
- 데스크톱 1080px 이상 3열 그리드, 앱 셸 최대폭 1180px
- 하단 3탭 가운데 정렬 보정(원본은 4칸 그리드)
- 쿠팡 파트너스 링크 전부 `target="_blank" rel="noopener noreferrer"`(정적 카드·상세 CTA·JS 동적 생성분 포함)
- 검색·공유용 메타: `canonical`, 한국어 `description`/`keywords`, Open Graph(`og:locale=ko_KR`·`og:url`·`og:image` 1200x630), Twitter Card(`summary_large_image`), `robots`, `sitemap` 링크
- JSON-LD 구조화 데이터 1블록: `WebSite` + 인기순 `ItemList`(27상품 각각 `Product`/`Offer`, 가격 변동 가능성은 설명 문구에 명시)
- `deals.json` · `sitemap.xml`(이미지 27건 포함) · `robots.txt` 자동 생성
- `og-image.png`(1200x630 공유 카드): 현재 Top3 상품·최대 할인율·상품 수로 매 빌드마다 다시 그림(같은 입력이면 같은 파일). Pillow나 한글 폰트가 없는 환경에서는 기존 파일을 유지한다.
- 방문·클릭 계측 훅 `window.YDP_ANALYTICS` (기본은 꺼짐 — 외부 스크립트 없음)

## deals.json (표준 데이터 소스)
`build_web.py`가 미니앱 원본의 `INITIAL_DEALS`를 파싱해 만드는 공개 데이터입니다.
향후 쿠팡 파트너스 API 승인·PC 스크립트·외부 위젯 연동의 기준 형식으로 쓴다.
기존 HTML 정적 `<a href>` 구조는 미니앱 호환·SEO를 위해 그대로 두고, 이 파일은 별도로 배포한다.

```jsonc
{
  "site": "역대가픽 · 실시간 최저가",
  "site_url": "https://letsdoitmin.github.io/yeokdaegapick/",
  "updated_at": "2026-12-28T19:05:00+09:00",   // HTML의 기준 시각(updatedAt)에서 변환
  "updated_at_label": "12.28 19:05 기준",
  "count": 27,
  "currency": "KRW",
  "price_notice": "가격은 수집 시점 기준이며 쿠팡에서 실시간 변동될 수 있습니다.",
  "disclosure": "이 게시물은 쿠팡 파트너스 활동의 일환으로, ...",
  "items": [
    {
      "id": "p1",
      "title": "...",
      "category": "생활·뷰티",
      "price": 16900,
      "original_price": 80000,
      "discount_pct": 79,          // round((original_price - price) / original_price * 100), 종료 상품은 0
      "unit_price": "1매당 423원",  // 카드에 표시되는 단가 문구(문자열)
      "url": "https://link.coupang.com/a/...",
      "image": "https://letsdoitmin.github.io/yeokdaegapick/images/prod_1.jpg",
      "is_lowest": true,
      "status": "active",          // active | ended
      "is_goldbox": true,
      "rocket": true,
      "popular": 98
    }
  ]
}
```

## 방문·클릭 계측 켜기 (선택)
`index.html`에는 계측 훅 `window.YDP_ANALYTICS`가 심겨 있다. 기본 설정(`ANALYTICS`가 빈 값)에서는
외부 스크립트를 전혀 넣지 않으며, 쿠팡 링크 클릭은 메모리(`YDP_ANALYTICS.events`, 최근 100건)에만 기록된다.

켜는 법: `build_web.py` 맨 위 `ANALYTICS` 값 중 하나만 채우고 다시 빌드·커밋·푸시한다.

| provider | 넣는 값 | 얻는 것 |
| --- | --- | --- |
| Cloudflare Web Analytics (무료, 쿠키 없음) | `cloudflare_token` — 대시보드에서 `letsdoitmin.github.io` 호스트 등록 후 받은 토큰 | 페이지뷰, 방문자, 유입 경로(referrer·국가·페이지) |
| GoatCounter (무료 공개 사용 범위) | `goatcounter_code` — 만든 사이트 코드(예: `yeokdaegapick`) | 페이지뷰·유입경로 + **상품별 쿠팡 클릭 이벤트** |

- 훅이 기록하는 클릭 이벤트: `coupang_click` — `placement`(top3·list·detail·favorites·other), `deal_id`(p1~p27), `source`, `href`.
- `source`는 `?utm_source=`(또는 `&src=`·`&from=`) 값을 우선 쓰고 세션에 기억하며, 없으면 `document.referrer`로 판별한다(youtube·instagram·google·naver·coupang·github-pages·direct·그 밖의 호스트).
  예: 유튜브 프로필 링크를 `https://letsdoitmin.github.io/yeokdaegapick/?utm_source=youtube_profile` 로 바꾸면 플랫폼이 referrer를 지워도 출처가 남는다.
- GoatCounter 클릭 이벤트 path는 `/coupang_click/<placement>/<deal_id>/<source>` 형태로 쌓인다(예: `/coupang_click/top3/p10/youtube`).
- 켜져 있는지 콘솔에서 확인: `YDP_ANALYTICS.enabled`, `YDP_ANALYTICS.providers`, `YDP_ANALYTICS.source`. 링크 클릭 뒤 `YDP_ANALYTICS.events`에서 방금 이벤트 확인.

## 자동 품질 점검 (GitHub Actions)
`.github/workflows/check-site.yml`이 `main` push·매일 06:00 KST(`0 21 * * *` UTC)·수동 실행(`workflow_dispatch`)마다
`scripts/check_site.py`를 돌린다(무료 러너, 표준 라이브러리만 사용).

점검 항목: 필수 파일 5종 존재·파싱, HTML의 로컬 `images/*` 참조 전수 실재, `link.coupang.com/a/` 고유 정적 링크 27건 이상,
공정위 대가성 고지 문구, `deals.json` 가격 역전(`price <= 0`, `original_price < price`)·필수 키·할인율 계산,
SEO 메타(canonical·description·OG·Twitter)·JSON-LD·1200x630 `og-image.png`, `index.html` ↔ `deals.json` 기준 시각 일치,
`sitemap.xml`(lastmod·이미지 27건), `robots.txt`, `manifest.webmanifest`. 하나라도 어긋나면 빨간 X로 실패한다.

로컬 실행: `python3 work/yeokdaegapick-web/scripts/check_site.py` (저장소 루트에서는 `python3 scripts/check_site.py`)

## 참고
검증 스크린샷: `work/yeokdaegapick-web/previews/` (git에는 올리지 않음)
푸시 후 1~2분 내 GitHub Pages 빌드가 반영됩니다(`gh api /repos/letsdoitmin/yeokdaegapick/pages --jq .status` → `built`).

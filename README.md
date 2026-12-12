# 역대가픽 · 실시간 최저가

쿠팡 골드박스·역대최저가 특가를 한눈에 모아 보여주는 정적 웹사이트입니다.
GitHub Pages로 서비스됩니다.

- 사이트: https://letsdoitmin.github.io/yeokdaegapick/
- 구성: `index.html` + `images/` (상품 대표사진 27장)
- 기능: 검색, 카테고리 필터, 정렬, 찜하기(브라우저 localStorage), 상세 가격 그래프 팝업

## 고지
이 사이트는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.
상품 링크는 쿠팡 파트너스 단축 링크(`link.coupang.com`)이며, 가격은 수집 시점 기준으로 변동될 수 있습니다.

## 갱신 방법 (미니앱 원본 → 웹)
원본은 피클 미니앱 소스 `miniapps/coupang-deal-site/` 이고, 웹 배포본은 그 복사본에
웹 전용 보완을 얹은 것입니다. 원본은 미니앱 규격 유지 때문에 건드리지 않습니다.

```bash
# 원본(miniapps/coupang-deal-site/index.html)이 갱신된 뒤:
python3 work/yeokdaegapick-web/build_web.py     # index.html + images 재생성(멱등)
cd work/yeokdaegapick-web
git add -A && git commit -m "상품 갱신" && git push
```

`build_web.py`가 넣는 웹 전용 보완:
- Pretendard 웹폰트 CDN(jsDelivr) + 공유용 meta/og 태그
- 데스크톱 1080px 이상 3열 그리드, 앱 셸 최대폭 1180px
- 하단 3탭 가운데 정렬 보정(원본은 4칸 그리드)
- 쿠팡 파트너스 링크 전부 `target="_blank" rel="noopener noreferrer"`(정적 카드·상세 CTA·JS 동적 생성분 포함)

검증 스크린샷: `work/yeokdaegapick-web/previews/` (git에는 올리지 않음)

푸시 후 1~2분 내 GitHub Pages 빌드가 반영됩니다(`gh api /repos/letsdoitmin/yeokdaegapick/pages --jq .status` → `built`).

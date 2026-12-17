# 문제 1 상품 목록 — 원인 분석 (코드는 고치지 않았다)

## 따라간 길

`/products/` → `catalog/urls.py:9` → `catalog/views.py:27 product_list` → `templates/catalog/product_list.html` → `catalog/models.py` `Product`의 속성 세 개

- 뷰는 `Product.objects.filter(is_active=True).order_by(...)` 한 줄뿐이다(`catalog/views.py:29`). 종류 · 재료 · 재고 · 리뷰를 미리 가져오는 코드가 없다(`select_related` · `prefetch_related` 검색 결과 `product_list` 쪽에 0건).
- 템플릿이 상품 한 줄마다 아래를 부른다. 부를 때마다 쿼리가 나간다.

| 템플릿 줄 | 부르는 것 | 나가는 쿼리 | 근거 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | 종류 1번(미리 가져오지 않은 외래키) | `catalog/views.py:29` |
| `product_list.html:23` | `product.ingredient_names` | 재료 1번 | `catalog/models.py:54` `self.ingredients.order_by("name")` |
| `product_list.html:24` | `product.stock_total` | 재고 합 1번 | `catalog/models.py:62` `self.stocks.filter(...).aggregate(...)` |
| `product_list.html:27` (`class` 조건) | `product.rating_summary` | 리뷰 집계 1번 | `catalog/models.py:68` |
| `product_list.html:27` (글자) | `product.rating_summary` | 리뷰 집계 **또 1번** | 같은 줄에서 두 번 부른다 |

## 1. 왜 느린가 — 계산한 쿼리 수와 잰 숫자

상품 한 줄당 5번(종류 1 + 재료 1 + 재고 1 + 별점 2) + 고정(상품 목록 1 + 종류 필터 숫자 `category_nav()` 1) + 종류를 고르면 `get_object_or_404` 1.

| 화면 | 계산 | 잰 숫자(`measure-repro`) | 맞나 |
|---|---|---|---|
| 전체 | 600×5 + 2 = 3,002 | 3,002 | 맞다 |
| 식빵·하드빵 | 120×5 + 2 + 1 = 603 | 603 | 맞다 |
| 케이크 | 20×5 + 2 + 1 = 103 | 103 | 맞다 |

계산이 세 목록에서 모두 맞으므로 원인으로 본다: **상품마다 종류 · 재료 · 재고 · 별점을 따로 물어 보는 N+1 쿼리**(별점은 같은 줄에서 두 번). 시간(2,553ms)은 이 쿼리 수를 따라간다.

## 2. 어떻게 고칠까 — 두 방법 비교

화면에 보이는 값은 R1~R7 그대로, 제약 1(페이지 나누기 금지) · 제약 2(화면 결과 저장 금지)를 지킨다.

| | 방법 A (추천): 뷰에서 미리 가져오고, 속성은 가져온 것을 읽게 한다 | 방법 B: 뷰에서 DB가 합계를 계산해 오게 한다 |
|---|---|---|
| 바꾸는 것 | 뷰에 `select_related("category")` · `prefetch_related("ingredients", "stocks__store", "reviews")`. 모델 속성 세 개는 `.order_by` · `.filter` 대신 `.all()`로 읽고 파이썬에서 거른다 | 뷰에서 `annotate`(서브쿼리로 재고 합 · 리뷰 합 · 리뷰 수) + 재료 prefetch. 템플릿이 속성 대신 계산된 이름을 읽는다. 별점 글자 만들기(반올림 포함)가 템플릿이나 새 필터로 옮겨 간다 |
| 바꾸는 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` · 별점 글자를 만들 곳(`catalog/models.py` 또는 `catalog/templatetags/`) (3개) |
| 쿼리 수 | 상품 수와 무관하게 6개 + (종류 고를 때 1) | 상품 수와 무관하게 약 3개 |
| 화면 값이 바뀔 위험 | 낮다. 재고 · 별점 계산식은 그대로 두고 읽는 곳만 바뀐다. 반올림은 지금의 `ROUND_HALF_UP` 코드를 그대로 쓴다 | 높다. 별점 글자 만들기가 두 곳(상세 · 목록)으로 갈라져 R5(4.25 → 4.3)가 어긋나기 쉽다 |
| 단점 | 리뷰 전체를 메모리로 가져온다(숨김 리뷰 포함). 상품 600개 규모에서는 문제없다 | 서브쿼리 · 조인 중복에 주의해야 한다(재고 × 리뷰를 한 조인에 섞으면 합이 부풀려진다) |

**추천: 방법 A.** 파일이 적고(2개 대 3개), 템플릿을 건드리지 않아 화면 값이 그대로다. 방법 A는 `.order_by` · `.filter`가 미리 가져온 것을 무시하므로 속성 코드를 같이 바꿔야 쿼리가 줄어든다 — 뷰만 고치면 쿼리가 줄지 않는다.

제약 점검: 목록은 여전히 한 화면에 전부 나온다(제약 1). 요청마다 새로 가져온다 — 캐시 없음(제약 2, R7).

## 3. 영향 범위

바꿀 코드 → 쓰는 곳 검색 결과(`ingredient_names` · `stock_total` · `rating_summary` · `product_list`):

| 바꿀 코드 | 쓰는 곳 |
|---|---|
| `catalog/views.py:product_list` | `catalog/urls.py:9` 한 곳. 화면: `/products/` · `/products/?category=<slug>` |
| `catalog/models.py:Product.ingredient_names` | `templates/catalog/product_list.html:23` 한 곳 |
| `catalog/models.py:Product.stock_total` | `templates/catalog/product_list.html:24` 한 곳 |
| `catalog/models.py:Product.rating_summary` | `templates/catalog/product_list.html:27`(두 번) · **`templates/catalog/product_detail.html:21`**(상품 상세 리뷰 머리) |

- 함께 영향받는 화면: **상품 상세**(`catalog/shop_views.py:14 product_detail`) — 같은 `rating_summary`를 쓴다. 미리 가져오지 않은 상태에서도 같은 글자가 나와야 한다.
- 영향 없음(읽기만 했다): `category_nav()`(홈 `catalog/views.py:22`과 공용이라 건드리지 않는다) · `catalog/shop_views.py`의 상세 재고 · 재료 · 리뷰 목록(자체 쿼리) · `reservations/`(위 속성 세 개를 쓰지 않는다 — 검색 결과 0건).
- 건드리지 않을 파일: `templates/catalog/product_list.html` · `catalog/shop_views.py` · `templates/catalog/product_detail.html` · `catalog/templatetags/*` · `catalog/context_processors.py` · `reservations/*` · seed · `bakery/diagnostics.py`
- 같은 화면의 회원가 칸(`member_price` 필터)은 요청 2 대상이라 이번에 건드리지 않는다(`notes/problems.md` 제외 범위).

### 지켜야 할 기능 (영향을 받는 기능)

| 기능 | 지킬 기능 표 번호 |
|---|---|
| 목록에서 재료를 가나다순 3개까지 보이고 「외 N개」로 줄이는 부분 | R3 |
| 목록에서 영업 매장 재고만 더하고 0이면 「품절」로 보이는 부분 | R4 |
| 목록에서 숨김 리뷰를 뺀 별점과 리뷰 수 / 「리뷰 없음」으로 보이는 부분 | R5 |
| 상품 상세에서 리뷰 머리에 보이는 별점 | 새 기능(체크리스트 `notes/keep-1.md`에 없다) |
| 종류 칸(목록에서 상품의 종류 이름) · 나열 순서 · 판매 중지 제외 | R1 · R2 (조회 방식이 바뀌므로 함께 지킨다) |
| 재고 · 리뷰를 바꾼 뒤 다음 요청에 바로 보이는 것 | R7 |
| 쿼리 수가 상품 수와 무관한 것 | G1 |

- **체크리스트에 없는 기능**: 「상품 상세 리뷰 머리의 별점」은 `Product.rating_summary`를 목록과 함께 쓰는데 `notes/keep-1.md`에 없다. 테스트로 지켜야 한다.

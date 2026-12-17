# 기능 · 코드 · 테스트 매핑

기능 ID(F-…) · 코드 · 테스트 ID(T-…)를 잇는다. 파일을 고칠 때 바뀐 파일을 「코드」 칸에서 찾아 그 기능의 테스트만 먼저 돌린다. 수정이 생길 때마다 이 파일을 고쳐 적는다(CLAUDE.md 「공통 규칙」).

## 읽는 법

- 열: 기능 ID | 기능(사람 말) | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호
- 코드 칸의 「(공용)」 = 모든 화면이 실행하는 코드다. 이 파일이 바뀌면 일부만 고르지 않고 전부 돌린다(`manage.py test`).
- 테스트 칸이 비어 있는 행은 아직 테스트가 없는 기능이다.
- 선별 실행: `.\.venv\Scripts\python.exe manage.py test <라벨> -k <패턴>` — 예: `catalog.tests.test_1_features -k test_r3_`
- 문제 1 테스트(`test_1_*.py`)는 baseline-1 뒤로 고치지 않는다. 그래서 테스트 위 주석에 ID가 없어도 된다(ID 검사 테스트가 면제한다).
- 지운 ID는 아래 「지운 ID」 절에 적고 다시 쓰지 않는다.

## 공용 코드

| 코드 | 이유 |
|---|---|
| `templates/base.html` (공용) | 모든 화면의 바탕 |
| `templates/partials/header_extra.html` (공용) | 모든 화면의 머리 |
| `templates/partials/nav_extra.html` (공용) | 모든 화면의 메뉴 |
| `catalog/context_processors.py:member` (공용) | 모든 화면에 회원 정보를 넣는다 |
| `bakery/settings.py` (공용) | 설정 |
| `bakery/urls.py` (공용) | 주소 연결 |
| `bakery/diagnostics.py` (공용) | 모든 요청에서 도는 진단 |
| `catalog/templatetags/bakery_format.py` (공용) | 금액 표시 필터를 여러 화면이 쓴다 |

## 문제 1 — 상품 목록 (`catalog/tests/test_1_features.py` · `catalog/tests/test_1_problem.py`)

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_are_listed<br>T-CATALOG-001-FUNC-002 → test_r1_category_filter_lists_only_active_products_of_that_category | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` · `catalog/models.py:Category` · `templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → test_r2_ordered_by_category_then_name | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순으로 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names` · `catalog/models.py:Product._sorted_ingredients` · `catalog/models.py:ProductQuerySet.with_list_details` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_are_all_shown<br>T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_show_three_and_one_more<br>T-CATALOG-003-FUNC-003 → test_r3_unsorted_input_is_shown_in_hangul_order | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total` · `catalog/models.py:Product._open_stocks` · `catalog/models.py:ProductQuerySet.with_list_details` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_sums_open_stores_only<br>T-CATALOG-004-FUNC-002 → test_r4_soldout_boundary_zero_and_one | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary` · `catalog/models.py:Product._visible_reviews` · `catalog/models.py:ProductQuerySet.with_list_details` · `templates/catalog/product_list.html` | T-CATALOG-005-FUNC-001 → test_r5_hidden_review_excluded_and_rounded_half_up<br>T-CATALOG-005-FUNC-002 → test_r5_no_visible_review_shows_no_review<br>T-CATALOG-005-FUNC-003 → test_r5_single_review_boundary | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `catalog/views.py:product_list` · `catalog/urls.py` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_list.html` | T-CATALOG-006-FUNC-001 → test_r6_product_name_links_to_its_detail_page | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` · `catalog/models.py:Product.ingredient_names` | T-CATALOG-007-FUNC-001 → test_r7_stock_and_review_changes_show_on_next_request | R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | `catalog/models.py:Product.rating_summary` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-008-FUNC-001 → test_r8_detail_rating_matches_list_rating | R8 |
| F-CATALOG-009 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `catalog/models.py:ProductQuerySet.with_list_details` | T-CATALOG-009-REG-001 → test_g1_query_count_does_not_grow_with_product_count | G1 |

## 문제 2 — 골드 회원가 (`catalog/tests/test_2_features.py` · `catalog/tests/test_2_problem.py`)

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `catalog/templatetags/member.py:discount_rate` · `templates/catalog/product_list.html` | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price_everywhere | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/templatetags/member.py:member_price` · `catalog/templatetags/member.py:discount_rate` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `bakery/settings.py`(공용) | T-PRICING-002-FUNC-001 → test_p2_gold_price_cuts_discount_and_drops_under_ten | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `catalog/templatetags/member.py:member_price` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → test_p3_line_is_unit_times_quantity_and_total_is_sum | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html`(공용) · `catalog/context_processors.py:member`(공용) · `catalog/templatetags/member.py:discount_rate`(배너 할인율의 출처) · `bakery/settings.py`(공용) | T-PRICING-004-FUNC-001 → test_p4_banner_rate_matches_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:order_create` | T-PRICING-005-REG-001 → test_c1_cart_unit_equals_detail_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/templatetags/member.py:member_price` · `catalog/templatetags/member.py:discount_rate` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/partials/header_extra.html`(공용) · `bakery/settings.py`(공용) | T-PRICING-006-REG-001 → test_g1_discount_setting_change_reaches_all_five_screens | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/templatetags/member.py:member_price` · `catalog/templatetags/member.py:discount_rate` · `catalog/shop_views.py` · `templates/partials/header_extra.html`(공용) · `bakery/settings.py`(공용) | T-PRICING-007-REG-001 → test_g2_discount_rate_is_read_from_one_setting_only | G2 |
| F-PRICING-008 | 일반 등급일 때 배너가 안 보인다 | `templates/partials/header_extra.html`(공용) · `catalog/context_processors.py:member`(공용) | T-PRICING-008-FUNC-001 → test_p5_basic_tier_has_no_banner | P5 |
| F-PRICING-009 | 헤더의 등급 선택으로 고른 등급이 화면에 유지된다 | `templates/partials/header_extra.html`(공용) · `catalog/context_processors.py:member`(공용) · `catalog/shop_views.py:set_tier` | T-PRICING-009-FUNC-001 → test_p6_header_tier_choice_is_kept | P6 |
| F-PRICING-010 | 헤더의 장바구니 개수는 담은 수량의 합이다 | `catalog/context_processors.py:member`(공용) · `templates/partials/nav_extra.html`(공용) · `catalog/shop_views.py:cart_add` | T-PRICING-010-FUNC-001 → test_p7_header_cart_count_is_total_quantity | P7 |
| F-PRICING-011 | 주문하면 장바구니가 비워진다 | `catalog/shop_views.py:order_create` | T-PRICING-011-FUNC-001 → test_p8_cart_is_emptied_after_order | P8 |

## 문제 3 — 픽업 예약 (`reservations/tests/test_3_features.py` · `reservations/tests/test_3_problem.py`)

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` · `templates/reservations/done.html` | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saves_one_reservation_and_one_notification | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30_minutes_before_closing | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_after_now | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` | T-PICKUP-006-FUNC-001 → test_rp6_same_time_crowd_over_daily_limit_shows_remaining | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → test_prio_first_violated_rule_message_only | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_and_other_days_accepted | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` · `reservations/models.py:Reservation` | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_all_times_of_the_day | C2 |
| F-PICKUP-010 | 「예약 현황」 표는 날짜 · 매장 · 상품별 예약 합계와 하루 한도를 보이고, 합계가 한도를 넘으면 「한도 초과」로 표시한다 | `reservations/status.py:daily_status` · `templates/reservations/_status.html` · `reservations/views.py:reservation_new` | T-PICKUP-010-FUNC-001 → test_st_status_table_shows_daily_totals_and_over_limit | ST |

- F-PICKUP-010의 정답 값은 업무 규칙이 아니라 화면 설명(`status.py` · `_status.html`)에서 계산했다. 업무 문서에는 이 표의 규칙이 없다.

## 지운 ID

없음

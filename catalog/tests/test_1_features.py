"""문제 1 상품 목록 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

정답은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 번호(r1 …)는 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ProductListFeatureTests(TestCase):
    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return read_rows(response.content)

    def detail_rating(self, slug):
        html = self.client.get(f"/products/{slug}/").content.decode("utf-8")
        found = RATING_HEAD.search(html)
        self.assertIsNotNone(found, f"상품 {slug}의 상세 화면에서 리뷰 머리의 별점을 찾지 못했다")
        return " ".join(found.group(1).split())

    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_are_listed(self):
        # 판매 중 5개 + 판매 중지 1개 → 5줄, 판매 중지 상품은 없다
        cake = make_category("케이크", "cake", 1)
        for i in range(5):
            make_product(f"판매 상품 {i}", cake)
        make_product("중지 상품", cake, is_active=False)
        rows = self.rows()
        self.assertEqual(len(rows), 5, f"판매 중 5개 + 중지 1개인데 목록이 {len(rows)}줄")
        self.assertNotIn("중지 상품", names(rows))

    # 판매 중인 상품만 목록에 보인다
    def test_r1_category_filter_lists_only_active_products_of_that_category(self):
        # 케이크 판매 중 2 + 케이크 중지 1 + 식빵 판매 중 1 → ?category=cake는 케이크 2줄
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("녹차 롤", cake)
        make_product("호두 롤", cake)
        make_product("중지 롤", cake, is_active=False)
        make_product("우유 식빵", bread)
        self.assertEqual(names(self.rows("/products/?category=cake")), ["녹차 롤", "호두 롤"])

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_ordered_by_category_then_name(self):
        # 종류는 식빵(2)을 먼저 · 케이크(1)를 나중에 등록, 상품도 이름순과 다르게 등록
        bread = make_category("식빵", "bread", 2)
        cake = make_category("케이크", "cake", 1)
        make_product("호두 롤", cake)
        make_product("우유 식빵", bread)
        make_product("녹차 롤", cake)
        make_product("가나 식빵", bread)  # 이름만 보면 맨 앞이지만 종류가 뒤다
        rows = self.rows()
        self.assertEqual(
            names(rows), ["녹차 롤", "호두 롤", "가나 식빵", "우유 식빵"],
            f"종류 순서(케이크 → 식빵), 같은 종류 안에서 가나다순이어야 하는데 {names(rows)}",
        )
        self.assertEqual([r["category"] for r in rows], ["케이크", "케이크", "식빵", "식빵"])

    # 주요 재료는 가나다순으로 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_are_all_shown(self):
        # 재료 3개(넣은 순서 호두 · 버터 · 밀가루) → 가나다순 3개 모두, 「외」 없음
        cake = make_category("케이크", "cake", 1)
        make_product("재료 셋", cake, ingredients=["호두", "버터", "밀가루"])
        self.assertEqual(self.rows()[0]["ingredients"], "밀가루, 버터, 호두")

    # 주요 재료는 가나다순으로 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_show_three_and_one_more(self):
        # 재료 4개(호두 · 설탕 · 버터 · 밀가루) → 가나다순 앞 3개 + 「외 1개」
        cake = make_category("케이크", "cake", 1)
        make_product("재료 넷", cake, ingredients=["호두", "설탕", "버터", "밀가루"])
        self.assertEqual(self.rows()[0]["ingredients"], "밀가루, 버터, 설탕 외 1개")

    # 주요 재료는 가나다순으로 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_unsorted_input_is_shown_in_hangul_order(self):
        # 재료 5개(호두 · 버터 · 밀가루 · 설탕 · 달걀) → 「달걀, 밀가루, 버터 외 2개」(업무 규칙 R3 예시), 재료 없음 → 빈 칸
        cake = make_category("케이크", "cake", 1)
        make_product("재료 다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        make_product("재료 없음", cake)
        rows = by_name(self.rows())
        self.assertEqual(rows["재료 다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")
        self.assertEqual(rows["재료 없음"]["ingredients"], "")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sums_open_stores_only(self):
        # 영업 3 + 4 + 휴업 10(리뷰 5개가 붙은 상품) → 「7개」 / 휴업에만 5 → 「품절」
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        suwon = make_store("수원점", is_open=False)
        make_product("재고 합산", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 4, 5, 4, (1, True)])
        make_product("휴업만", cake, stocks=[(suwon, 5)])
        rows = by_name(self.rows())
        self.assertEqual(rows["재고 합산"]["stock"], "7개", f"영업 3+4개, 휴업 10개 → 7개여야 하는데 {rows['재고 합산']['stock']}")
        self.assertEqual(rows["휴업만"]["stock"], "품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_soldout_boundary_zero_and_one(self):
        # 영업 매장 재고 0개 → 「품절」 / 1개 → 「1개」 / 재고 행이 없음 → 「품절」
        cake = make_category("케이크", "cake", 1)
        main = make_store("본점")
        make_product("재고 영", cake, stocks=[(main, 0)])
        make_product("재고 하나", cake, stocks=[(main, 1)])
        make_product("재고 행 없음", cake)
        rows = by_name(self.rows())
        self.assertEqual(rows["재고 영"]["stock"], "품절")
        self.assertEqual(rows["재고 하나"]["stock"], "1개")
        self.assertEqual(rows["재고 행 없음"]["stock"], "품절")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_hidden_review_excluded_and_rounded_half_up(self):
        # 보이는 4 · 4 · 5 · 4 + 숨김 1 → 평균 17/4 = 4.25 → 「4.3 (4)」 / 4 · 4 · 4 · 4 · 5 → 21/5 = 4.2 → 「4.2 (5)」
        cake = make_category("케이크", "cake", 1)
        make_product("별점 사점이오", cake, reviews=[4, 4, 5, 4, (1, True)])
        make_product("별점 사점이", cake, reviews=[4, 4, 4, 4, 5])
        rows = by_name(self.rows())
        self.assertEqual(rows["별점 사점이오"]["rating"], "4.3 (4)", "숨김 1점을 빼고 17/4 = 4.25를 올려 4.3, 리뷰 4개여야 한다")
        self.assertEqual(rows["별점 사점이"]["rating"], "4.2 (5)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_visible_review_shows_no_review(self):
        # 리뷰 0개 → 「리뷰 없음」 / 숨김 리뷰만 1개 → 「리뷰 없음」
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰 영", cake)
        make_product("숨김만", cake, reviews=[(2, True)])
        rows = by_name(self.rows())
        self.assertEqual(rows["리뷰 영"]["rating"], "리뷰 없음")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review_boundary(self):
        # 리뷰 1개(5점) → 「5.0 (1)」 — 같은 화면의 다른 상품 값과 섞이지 않는다
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰 하나", cake, reviews=[5])
        make_product("리뷰 둘", cake, reviews=[3, 4])
        rows = by_name(self.rows())
        self.assertEqual(rows["리뷰 하나"]["rating"], "5.0 (1)")
        self.assertEqual(rows["리뷰 둘"]["rating"], "3.5 (2)")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_product_name_links_to_its_detail_page(self):
        # slug가 cake-001 → /products/cake-001/ (다른 상품과 섞이지 않고, 눌러 가면 그 상품 화면이 열린다)
        cake = make_category("케이크", "cake", 1)
        make_product("호두 파운드", cake, slug="cake-001")
        make_product("녹차 롤", cake, slug="cake-002")
        rows = by_name(self.rows())
        self.assertEqual(rows["호두 파운드"]["href"], "/products/cake-001/")
        self.assertEqual(rows["녹차 롤"]["href"], "/products/cake-002/")
        detail = self.client.get(rows["호두 파운드"]["href"])
        self.assertEqual(detail.status_code, 200)
        self.assertIn("호두 파운드", detail.content.decode("utf-8"))

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_and_review_changes_show_on_next_request(self):
        # 본점 재고 3 → 8 (강남점 4) → 「12개」(8 + 4) / 리뷰 4 · 4 → 4 · 4 · 5 추가 → 「4.0 (2)」 → 「4.3 (3)」
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("호두 파운드", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4, 4])
        before = self.rows()[0]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "4.0 (2)"))
        Stock.objects.filter(store=main, product=product).update(quantity=8)
        Review.objects.create(product=product, rating=5)
        after = self.rows()[0]
        self.assertEqual(after["stock"], "12개", f"재고를 바꾼 뒤 새로 고침에 12개여야 하는데 {after['stock']}(예전 화면)")
        self.assertEqual(after["rating"], "4.3 (3)", f"리뷰를 더한 뒤 4.3 (3)이어야 하는데 {after['rating']}(예전 화면)")

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_matches_list_rating(self):
        # 4 · 4 · 5 · 4 + 숨김 1 → 「4.3 (4)」 / 리뷰 없음 / 5점 1개 → 「5.0 (1)」 / 숨김만 → 「리뷰 없음」 — 상세와 목록이 같다
        cake = make_category("케이크", "cake", 1)
        cases = {
            "별점 넷": (make_product("별점 넷", cake, reviews=[4, 4, 5, 4, (1, True)]), "4.3 (4)"),
            "별점 없음": (make_product("별점 없음", cake), "리뷰 없음"),
            "별점 하나": (make_product("별점 하나", cake, reviews=[5]), "5.0 (1)"),
            "숨김만": (make_product("숨김만", cake, reviews=[(2, True)]), "리뷰 없음"),
        }
        listed = by_name(self.rows())
        for name, (product, expected) in cases.items():
            with self.subTest(상품=name):
                self.assertEqual(self.detail_rating(product.slug), expected, f"상세 화면 별점이 {expected}여야 한다")
                self.assertEqual(listed[name]["rating"], expected, f"목록 별점이 {expected}여야 한다")

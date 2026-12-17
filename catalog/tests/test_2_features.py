"""문제 2 골드 회원가 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

번호(p1 …)는 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다. 「테스트 표준」(CLAUDE.md)을 따른다.
금액은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 장바구니 단가의 알려진 버그는 재현 테스트(c1)가 맡으므로
여기서는 장바구니 단가를 규칙값과 견주지 않고, 단가 × 수량 같은 규칙 관계만 본다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices, set_tier


def won(text):
    return int(text.replace(",", "").replace("원", ""))


class MemberPriceFeatureTests(TestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        # (정가, 등급, 수량, 목록 · 상세 · 주문 단가, 장바구니 줄 금액·주문 금액, 배너)
        rows = [
            (4350, "basic", 2, "4,350원", "8,700원", ""),
            (4350, "gold", 2, "3,910원", "7,820원", "골드 회원 10% 할인"),
            (2995, "basic", 3, "2,995원", "8,985원", ""),
        ]
        for price, tier, quantity, unit, total, banner in rows:
            with self.subTest(price=price, tier=tier, quantity=quantity):
                # Given
                product = make_product("호두 깜빠뉴", make_category(), price=price)
                # When
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)
                # Then
                self.assertEqual([seen["list"], seen["detail"], seen["order_unit"]], [unit] * 3)
                self.assertEqual(seen["order_total"], total)
                self.assertEqual(seen["banner"], banner)
                if tier == "basic":  # 일반 등급은 장바구니에서도 정가다
                    self.assertEqual(seen["cart_unit"], unit)
                    self.assertEqual(seen["cart_line"], total)

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_cuts_discount_and_drops_under_ten(self):
        for price, want in [(4350, "3,910원"), (5000, "4,500원")]:  # 정답 데이터셋 한 줄 = 한 행
            with self.subTest(price=price):
                # Given
                product = make_product("호두 깜빠뉴", make_category(), price=price)
                # When
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")
                # Then: 목록 · 상세 · 주문 단가(장바구니 단가는 c1이 본다)
                self.assertEqual([seen["list"], seen["detail"], seen["order_unit"]], [want] * 3)

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_is_unit_times_quantity_and_total_is_sum(self):
        # Given
        walnut = make_product("호두 깜빠뉴", make_category(), price=4350)
        plain = make_product("우유 식빵", make_category(), price=5000)
        # When: 한 상품 2개를 담아 주문 흐름을 따라 한다
        seen = screen_prices(self.client, walnut.slug, quantity=2, tier="gold")
        # Then: 주문 줄 금액 3,910 × 2 = 7,820원, 장바구니 줄 금액은 화면 단가 × 2, 합계는 줄 금액
        self.assertEqual(seen["order_total"], "7,820원")
        self.assertEqual(won(seen["cart_line"]), won(seen["cart_unit"]) * 2)
        self.assertEqual(seen["cart_total"], seen["cart_line"])
        # Given: 3,910원 2개 + 4,500원 1개를 한 주문에 담는다
        self.client.post("/cart/clear/")
        self.client.post(f"/cart/add/{walnut.slug}/", {"quantity": 2})
        self.client.post(f"/cart/add/{plain.slug}/", {"quantity": 1})
        # When
        response = self.client.post("/order/", follow=True)
        # Then: 주문 금액 7,820 + 4,500 = 12,320원
        self.assertContains(response, 'id="order-total">12,320원<')

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        # Given: 할인율 10%(지금 설정)인 골드 등급
        product = make_product("호두 깜빠뉴", make_category(), price=4350)
        # When
        seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")
        # Then: 배너 10% = 실제 적용 10%(4,350원 → 3,910원)
        self.assertEqual(seen["banner"], "골드 회원 10% 할인")
        self.assertEqual(seen["detail"], "3,910원")

    # 기능: 일반 등급일 때 배너가 안 보인다 (P5) · F-PRICING-008 · T-PRICING-008-FUNC-001
    def test_p5_basic_tier_has_no_banner(self):
        for tier, shown in [("basic", False), ("gold", True)]:  # 정답 데이터셋 한 줄 = 한 행
            with self.subTest(tier=tier):
                # Given
                make_product("호두 깜빠뉴", make_category(), price=4350)
                set_tier(self.client, tier)
                # When
                response = self.client.get("/products/")
                # Then
                if shown:
                    self.assertContains(response, "골드 회원 10% 할인")
                else:
                    self.assertNotContains(response, "회원 10% 할인")

    # 기능: 헤더의 등급 선택으로 고른 등급이 화면에 유지된다 (P6) · F-PRICING-009 · T-PRICING-009-FUNC-001
    def test_p6_header_tier_choice_is_kept(self):
        for tier, label in [("gold", "골드"), ("basic", "일반")]:  # 정답 데이터셋 한 줄 = 한 행
            with self.subTest(tier=tier):
                # Given
                make_product("호두 깜빠뉴", make_category(), price=4350)
                # When: 헤더의 등급 선택으로 적용한다
                set_tier(self.client, tier)
                response = self.client.get("/cart/")
                # Then: 고른 등급이 선택되어 있고 장바구니 제목도 그 등급이다
                self.assertRegex(response.content.decode("utf-8"), rf'<option value="{tier}"\s+selected>')
                self.assertContains(response, f"({label} 회원)")

    # 기능: 헤더의 장바구니 개수는 담은 수량의 합이다 (P7) · F-PRICING-010 · T-PRICING-010-FUNC-001
    def test_p7_header_cart_count_is_total_quantity(self):
        for quantities, want in [([2], "장바구니 (2)"), ([2, 1], "장바구니 (3)")]:  # 정답 데이터셋 한 줄 = 한 행
            with self.subTest(quantities=quantities):
                # Given
                self.client.post("/cart/clear/")
                products = [make_product(f"빵 {i}", make_category(), price=4350) for i in range(len(quantities))]
                # When
                for product, quantity in zip(products, quantities):
                    self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
                response = self.client.get("/products/")
                # Then
                self.assertContains(response, want)

    # 기능: 주문하면 장바구니가 비워진다 (P8) · F-PRICING-011 · T-PRICING-011-FUNC-001
    def test_p8_cart_is_emptied_after_order(self):
        for tier in ["gold", "basic"]:  # 정답 데이터셋 한 줄 = 한 행
            with self.subTest(tier=tier):
                # Given
                product = make_product("호두 깜빠뉴", make_category(), price=4350)
                set_tier(self.client, tier)
                self.client.post(f"/cart/add/{product.slug}/", {"quantity": 2})
                # When
                self.client.post("/order/", follow=True)
                cart = self.client.get("/cart/")
                # Then
                self.assertContains(cart, "장바구니가 비어 있습니다")
                self.assertContains(cart, "장바구니 (0)")

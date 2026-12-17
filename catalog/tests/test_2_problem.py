"""문제 2 골드 회원 금액이 화면마다 다르다 — 재현 테스트. 고치기 전에는 실패하는 것이 맞고, 고친 뒤 통과해야 한다.

번호(c1 · g1 · g2)는 harness/CONTRACT-2.md 「재현 테스트」 표의 번호다. 「테스트 표준」(CLAUDE.md)을 따른다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTests(TestCase):
    # 문제: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_price(self):
        # Given: 골드 등급, 호두 깜빠뉴(4,350원) 2개
        product = make_product("호두 깜빠뉴", make_category(), price=4350)
        # When
        seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액
        self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 {seen['cart_unit']} ≠ 상세 회원가 {seen['detail']}")
        self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 {seen['cart_total']} ≠ 주문 금액 {seen['order_total']}")

    # 문제: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_discount_setting_change_reaches_all_five_screens(self):
        # Given: 할인율을 15%로 덮어쓴 설정(테스트 안에서만)
        product = make_product("호두 깜빠뉴", make_category(), price=4350)
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When
            report = follow_report(screen_prices(self.client, product.slug, quantity=2, tier="gold"))
        # Then: 다섯 곳 모두 3,690원 · 「골드 회원 15% 할인」을 따른다(5/5)
        self.assertTrue(all(ok for ok, _ in report.values()), describe_follow(report))

    # 문제: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_discount_rate_is_read_from_one_setting_only(self):
        # Given: 앱 코드(catalog/ · templates/)
        # When
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {len(found['setting_reads'])}곳: {found['setting_reads']}")
        self.assertEqual(found["literals"], [], f"하드코딩 {len(found['literals'])}곳: {found['literals']}")

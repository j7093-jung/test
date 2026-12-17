"""문제 1 상품 목록 — 재현 테스트. 고치기 전에는 실패하는 것이 맞고, 고친 뒤 통과해야 한다.

번호(g1)는 harness/CONTRACT-1.md 「재현 테스트」 표의 번호다.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products

QUERY_LIMIT = 8  # 상품 수와 무관하게 이 개수 이하여야 한다


class ProductListQueryCountTest(TestCase):
    def count_queries(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200)
        return len(captured.captured_queries)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow_with_product_count(self):
        make_products(5)
        self.count_queries()  # 처음 한 번은 버린다(처음 열 때만 나가는 쿼리가 섞이지 않게)
        few = self.count_queries()
        make_products(20)
        many = self.count_queries()
        growth = many - few
        self.assertEqual(
            growth, 0,
            f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({growth}개 증가) — 상품 수와 무관해야 한다(증가 0)",
        )
        self.assertLessEqual(many, QUERY_LIMIT, f"상품 25개 → 쿼리 {many}개 — {QUERY_LIMIT}개 이하여야 한다")

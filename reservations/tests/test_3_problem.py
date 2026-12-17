"""문제 3 픽업 예약 — 재현 테스트. 고치기 전에는 실패하는 것이 맞고, 고친 뒤 통과해야 한다.

정답은 업무 규칙(docs/rules-3.md RP1 · RP6, 결정 테이블 E2 · E3 · E8 · E9)으로 계산한 값이다.
지금 화면에 나오는 결과(월요일 예약 완료 · 한도를 넘긴 예약 완료)를 정답으로 옮기지 않았다.
지금 시각은 2026-12-01(화) 14:00 서울 시각. 날짜는 여기서 며칠 뒤인지로 센다.
"""

from django.test import TestCase

from reservations.tests.flow import frozen_now, reserve, saved_counts
from reservations.tests.test_3_features import (
    DONE, MSG_OVER2, NOW, SLUG, day, given_prior, given_walnut_store, saved_after, seen,
)

MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."


class PickupProblemTests(TestCase):
    # 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_and_other_days_accepted(self):
        store, product = given_walnut_store()  # 본점은 월요일 휴무
        rows = [("월요일(12-07) 휴무라 거절", 6, MSG_CLOSED), ("일요일(12-06) 휴무가 아니라 받음", 5, DONE),
                ("화요일(12-08) 받음", 7, DONE), ("토요일(12-05) 받음", 4, DONE)]  # 정답 데이터셋 한 줄 = 한 행
        for label, days, want in rows:
            with self.subTest(label):
                # Given: 예약 없음
                given_prior(store, product, [])
                # When: 11:00, 2개
                with frozen_now(NOW):
                    result = reserve(self.client, store, SLUG, 2, day(days), "11:00")
                # Then
                self.assertEqual(seen(result), want, f"{label}: 규칙은 「{want}」인데 화면은 「{seen(result)}」")
                self.assertEqual(saved_counts(), saved_after(want, 0))

    # 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_all_times_of_the_day(self):
        store, product = given_walnut_store()  # 호두 깜빠뉴 본점 하루 한도 12개
        # (이름, 먼저 있던 예약 [(며칠 뒤, 시각, 수량)], 이번 예약 (며칠 뒤, 시각, 수량), 정답)
        rows = [("11:00에 10개가 있고 12:00에 3개 — 한 개 넘음", [(1, "11:00", 10)], (1, "12:00", 3), MSG_OVER2),
                ("11:00에 10개가 있고 12:00에 2개 — 한도를 딱 채움", [(1, "11:00", 10)], (1, "12:00", 2), DONE),
                ("다른 날(목) 11:00의 10개는 세지 않는다", [(2, "11:00", 10)], (1, "12:00", 10), DONE),
                ("그날 08:00에 10개가 있고 19:30에 3개 — 한 개 넘음", [(1, "08:00", 10)], (1, "19:30", 3), MSG_OVER2),
                ("다음 날 08:00의 10개는 세지 않는다", [(2, "08:00", 10)], (1, "19:30", 10), DONE),
                ("11:00에 12개가 있고 12:00에 1개 — 남은 수량 0개", [(1, "11:00", 12)], (1, "12:00", 1),
                 "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 0개).")]
        for label, prior, (days, time, quantity), want in rows:
            with self.subTest(label):
                # Given
                given_prior(store, product, prior)
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, store, SLUG, quantity, day(days), time)
                # Then
                self.assertEqual(seen(result), want, f"{label}: 규칙은 「{want}」인데 화면은 「{seen(result)}」")
                self.assertEqual(saved_counts(), saved_after(want, len(prior)))

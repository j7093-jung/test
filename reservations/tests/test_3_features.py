"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

정답은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 번호(rp2 …)는 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.
지금 시각은 2026-12-01(화) 14:00 서울 시각으로 고정하고(flow.frozen_now), 날짜는 모두 여기서 며칠 뒤인지로 센다.
휴무 요일(월요일 · 일요일) 판단은 재현 테스트(test_3_problem.py)가 맡는다 — 여기서는 화~토요일만 쓴다.
"""

import datetime
import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
SLUG = "walnut-campagne"
DONE = "예약 완료"
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QTY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_OVER2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


def day(n):
    """지금(2026-12-01)에서 n일 뒤 날짜 — 1=수 · 2=목 · 3=금 · 4=토 · 7=다음 화(7일째) · 8=그 다음 수(8일째)"""
    return (at(NOW) + datetime.timedelta(days=n)).date().isoformat()


def given_walnut_store():
    """본점(08:00~20:00, 월요일 휴무) + 호두 깜빠뉴(본점 하루 한도 12개)."""
    store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
    product = make_product("호두 깜빠뉴", make_category(), slug=SLUG)
    DailyCapacity.objects.create(store=store, product=product, daily_limit=12)
    return store, product


def given_prior(store, product, prior):
    """행마다 먼저 있던 예약만 남긴다. prior = [(며칠 뒤, "HH:MM", 수량)]"""
    Reservation.objects.all().delete()
    for days, time, quantity in prior:
        Reservation.objects.create(store=store, product=product, quantity=quantity, pickup_at=at(f"{day(days)} {time}"), created_at=at(NOW))


def seen(result):
    """화면 결과: 예약되면 「예약 완료」(확인 번호는 뗀다), 거절이면 안내 문구 그대로."""
    return DONE if result["ok"] else result["message"]


def saved_after(want, prior_count):
    """업무 규칙 제약 2: 예약되면 예약 1건 · 알림 1건이 늘고, 거절하면 아무것도 늘지 않는다."""
    if want == DONE:
        return {"reservations": prior_count + 1, "notifications": 1}
    return {"reservations": prior_count, "notifications": 0}


def status_rows(client):
    """「예약 현황」 표의 줄마다 {date, store, product, total, limit, state} 화면 글자."""
    html = client.get("/reservations/new/").content.decode("utf-8")
    rows = []
    for column, text in re.findall(r'data-col="(\w+)">(.*?)</td>', html, flags=re.S):
        if column == "date":
            rows.append({})
        rows[-1][column] = " ".join(re.sub(r"<[^>]+>", "", text).split())
    return rows


class PickupFeatureTests(TestCase):
    # 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saves_one_reservation_and_one_notification(self):
        # Given: 본점 · 호두 깜빠뉴, 예약이 없다
        store, product = given_walnut_store()
        # When: 수요일 11:00, 2개
        with frozen_now(NOW):
            result = reserve(self.client, store, SLUG, 2, day(1), "11:00")
        # Then: 예약 완료 문구 · 예약 1건 · 알림 1건
        self.assertRegex(result["message"], r"^예약 완료: 확인 번호 P\d{5}$")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30_minutes_before_closing(self):
        store, product = given_walnut_store()
        rows = [("19:30 받음", "19:30", DONE), ("19:31 한 칸 넘음", "19:31", MSG_HOURS),
                ("08:00 받음", "08:00", DONE), ("07:59 한 칸 넘음", "07:59", MSG_HOURS)]  # 정답 데이터셋 한 줄 = 한 행
        for label, time, want in rows:
            with self.subTest(label):
                # Given: 수요일, 예약 없음
                given_prior(store, product, [])
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, store, SLUG, 2, day(1), time)
                # Then
                self.assertEqual(seen(result), want, f"{label}: 규칙은 「{want}」인데 화면은 「{seen(result)}」")
                self.assertEqual(saved_counts(), saved_after(want, 0))

    # 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_after_now(self):
        store, product = given_walnut_store()
        rows = [("16:00 정확히 2시간 뒤", "16:00", DONE), ("15:59 한 칸 넘음", "15:59", MSG_LEAD)]
        for label, time, want in rows:
            with self.subTest(label):
                # Given: 오늘(지금 14:00), 예약 없음
                given_prior(store, product, [])
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, store, SLUG, 2, day(0), time)
                # Then
                self.assertEqual(seen(result), want, f"{label}: 규칙은 「{want}」인데 화면은 「{seen(result)}」")
                self.assertEqual(saved_counts(), saved_after(want, 0))

    # 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        store, product = given_walnut_store()
        rows = [("7일째(다음 화) 받음", 7, DONE), ("8일째 한 칸 넘음", 8, MSG_DAYS)]
        for label, days, want in rows:
            with self.subTest(label):
                # Given
                given_prior(store, product, [])
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, store, SLUG, 2, day(days), "11:00")
                # Then
                self.assertEqual(seen(result), want, f"{label}: 규칙은 「{want}」인데 화면은 「{seen(result)}」")
                self.assertEqual(saved_counts(), saved_after(want, 0))

    # 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        store, product = given_walnut_store()
        rows = [("10개 받음", 10, DONE), ("11개 한 칸 넘음", 11, MSG_QTY), ("1개 받음", 1, DONE), ("0개 한 칸 넘음", 0, MSG_QTY)]
        for label, quantity, want in rows:
            with self.subTest(label):
                # Given
                given_prior(store, product, [])
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, store, SLUG, quantity, day(1), "11:00")
                # Then
                self.assertEqual(seen(result), want, f"{label}: 규칙은 「{want}」인데 화면은 「{seen(result)}」")
                self.assertEqual(saved_counts(), saved_after(want, 0))

    # 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_crowd_over_daily_limit_shows_remaining(self):
        store, product = given_walnut_store()
        rows = [("11:00에 10개가 있고 11:00에 2개 — 한도를 딱 채움", 2, DONE),
                ("11:00에 10개가 있고 11:00에 3개 — 한 개 넘음", 3, MSG_OVER2)]
        for label, quantity, want in rows:
            with self.subTest(label):
                # Given: 수요일 11:00에 10개가 이미 있다(한도 12)
                given_prior(store, product, [(1, "11:00", 10)])
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, store, SLUG, quantity, day(1), "11:00")
                # Then
                self.assertEqual(seen(result), want, f"{label}: 규칙은 「{want}」인데 화면은 「{seen(result)}」")
                self.assertEqual(saved_counts(), saved_after(want, 1))

    # 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_first_violated_rule_message_only(self):
        store, product = given_walnut_store()
        # (이름, 날짜, 시각, 수량, 먼저 있던 예약, 처음 걸린 규칙의 안내) — 수량 → 날짜 → (휴무) → 영업시간 → 2시간 → 한도
        rows = [("수량+날짜: 11개 · 8일째", 8, "11:00", 11, [], MSG_QTY),
                ("날짜+영업시간: 8일째 07:00", 8, "07:00", 2, [], MSG_DAYS),
                ("영업시간+2시간: 오늘 07:00", 0, "07:00", 2, [], MSG_HOURS),
                ("2시간+한도: 오늘 15:00에 12개가 있고 3개", 0, "15:00", 3, [(0, "15:00", 12)], MSG_LEAD),
                ("수량+한도: 11:00에 12개가 있고 11개", 1, "11:00", 11, [(1, "11:00", 12)], MSG_QTY)]
        for label, days, time, quantity, prior, want in rows:
            with self.subTest(label):
                # Given
                given_prior(store, product, prior)
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, store, SLUG, quantity, day(days), time)
                # Then
                self.assertEqual(seen(result), want, f"{label}: 규칙은 「{want}」인데 화면은 「{seen(result)}」")
                self.assertEqual(saved_counts(), saved_after(want, len(prior)))

    # 「예약 현황」 표는 날짜 · 매장 · 상품별 예약 합계와 하루 한도를 보이고, 합계가 한도를 넘으면 「한도 초과」로 표시한다 (ST) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_st_status_table_shows_daily_totals_and_over_limit(self):
        store, product = given_walnut_store()
        rows = [("11:00 10개 + 12:00 2개 = 12개(한도와 같음)", [(1, "11:00", 10), (1, "12:00", 2)], [("12-02(수)", "12개", "12개", "정상")]),
                ("11:00 10개 + 12:00 3개 = 13개(한도 넘음)", [(1, "11:00", 10), (1, "12:00", 3)], [("12-02(수)", "13개", "12개", "한도 초과")]),
                ("08:00 2개 + 19:30 2개는 한 날로 묶는다", [(1, "08:00", 2), (1, "19:30", 2)], [("12-02(수)", "4개", "12개", "정상")]),
                ("날짜가 다르면 줄이 나뉜다", [(1, "11:00", 10), (2, "11:00", 10)], [("12-02(수)", "10개", "12개", "정상"), ("12-03(목)", "10개", "12개", "정상")])]
        for label, prior, want in rows:
            with self.subTest(label):
                # Given
                given_prior(store, product, prior)
                # When
                with frozen_now(NOW):
                    shown = status_rows(self.client)
                # Then: 표의 날짜 · 예약 합계 · 하루 한도 · 상태
                self.assertEqual([(r["date"], r["total"], r["limit"], r["state"]) for r in shown], want, label)

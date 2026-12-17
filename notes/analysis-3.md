# 문제 3 원인 분석 — 받으면 안 되는 픽업 예약이 들어온다

코드는 고치지 않았다. 근거는 직접 연 코드와 `harness/results/3/measure-repro.json`이다. 핵심 줄(`reservations/views.py:51` · `:65-68`)은 메인이 다시 열어 확인했다.

## 1. 결론 — 원인은 서로 다른 둘이다

둘 다 `reservations/views.py:reservation_new` 안에 있지만 코드 · 데이터가 겹치지 않는다.

**원인 A — 휴무 요일 (RP1)** — `reservations/views.py:51`

`int(pickup_date.strftime("%w")) == setting.closed_weekday`

- `%w`는 일요일=0 · 월요일=1 … 토요일=6이다.
- `closed_weekday`는 월요일=0 … 일요일=6이다(`reservations/models.py:14`, `reservations/seeding.py:11-13`, 본점=0).
- 번호 체계가 달라 하루씩 어긋난다. 같은 함수의 `WEEKDAYS[...]`(15 · 52줄)와 `status.py:30`의 `weekday()`는 월요일=0 체계다.
- 월요일(`%w`=1 ≠ 0)은 통과하고, 일요일(`%w`=0 == 0)은 52줄 문구에 `WEEKDAYS[0]`을 넣어 「월요일 휴무」로 거절한다.

**원인 B — 하루 한도 (RP6)** — `reservations/views.py:65-68`

`Reservation.objects.filter(store=store, product=product, pickup_at=pickup_at)`

- `pickup_at`은 날짜+시각이 합쳐진 값(42줄)이고, 이 값과 정확히 같은 시각의 예약만 더한다.
- 같은 날 다른 시각의 예약은 빠져 `already`가 0이 된다. 규칙은 「시각이 달라도 같은 날이면 더한다」이다.

## 2. 한 원인인가 — 아니다

- 코드와 데이터가 다르다: A는 `closed_weekday`와 요일 번호 체계, B는 `Reservation.pickup_at`과 `DailyCapacity`.
- 한쪽만 고쳐도 다른 쪽이 남는다. 51줄만 고치면 합계(66줄)는 여전히 같은 시각만 센다. 반대도 같다.
- 공통점은 같은 함수라는 것뿐이다.

## 3. 따라간 길

`bakery/urls.py:5` → `reservations/urls.py:8` → `reservations/views.py:reservation_new`

- GET(23-27): 기본값 내일 11:00, `daily_status()`(`status.py:15`)로 「예약 현황」 표, 템플릿 `templates/reservations/new.html`
- POST 해석(30-42): `pickup_date` · `pickup_time` → `make_aware(combine(...))`. `TIME_ZONE="Asia/Seoul"`, `USE_TZ=True`(`bakery/settings.py:59-61`)
- 규칙 판단 순서(47-70, 제약 1의 우선순위와 같다): RP5 수량(47) → RP4 날짜(49) → **RP1 휴무(51)** → RP2 영업시간(54-59) → RP3 2시간(60) → **RP6 한도(63-70)**
- 한도 값: 63-64줄(`DailyCapacity`, 없으면 `RESERVATION_DEFAULT_DAILY_LIMIT=20`, `settings.py:76`). 본점 호두 깜빠뉴 12(`seeding.py:23`)
- 저장 · 알림 78-83, 완료 화면 84(`templates/reservations/done.html`)
- 「예약 현황」 표: `status.py:21-40`. 서울 날짜로 묶는 날짜 단위 합계라 뷰만 어긋나 있다.

## 4. 계산 대 측정 (2026-12-01(화) 14:00 기준, 본점 휴무=0, 호두 깜빠뉴 한도 12)

| 경우 | 코드대로 계산 | 측정 | 일치 |
|---|---|---|---|
| 월요일 12-07 11:00, 2개 | `%w`=1 ≠ 0 → 통과, 합계 0+2 ≤ 12 | 「예약 완료: 확인 번호 P00001」 | O |
| 일요일 12-06 11:00, 2개 | `%w`=0 == 0 → 「선택한 날(월요일)은 본점 휴무일입니다.」 | 같은 문구 | O |
| 12-02 11:00에 10개 있을 때 12:00에 3개 | `pickup_at`이 다르므로 already=0 → 0+3 ≤ 12 → 받음(규칙은 10+3>12라 거절) | 「예약 완료: 확인 번호 P00002」 | O |
| 12-02 11:00에 10개, 12:00에 10개(20개) | 두 번 다 already=0 → 둘 다 받음 → 합계 20>12 | request-3 · problems.md의 설명과 같음(이번에 재측정하지 않음) | O |

세 증상이 두 줄로 모두 설명된다.

## 5. 고칠 방법 두 가지 (제약 1 · 2 · 3: 우선순위 · 문구 · 숫자 · 저장 · 알림은 그대로)

| | 방법 1: `views.py`만 고친다 | 방법 2: 규칙 판단을 모델 쪽으로 옮긴다 |
|---|---|---|
| 내용 | 51줄을 `pickup_date.weekday()`로 비교. 65-68줄은 서울 시각 기준 그날 `[00:00, 다음날 00:00)` 범위로 합계 | `PickupSetting`에 휴무 판단, `Reservation`에 날짜 합계 메서드를 두고 뷰가 호출 |
| 바꿀 파일 | 1개 | 2개(`views.py` · `models.py`) |
| 화면 값 위험 | 낮음. 범위를 UTC로 잡으면 08:00 서울 예약이 전날로 묶일 수 있어 서울 시각으로 만든다 | 낮지만 리팩터링 범위가 넓다 |
| 단점 | 판단 로직이 뷰에 남는다 | 파일이 늘고 모델 변경이 앱 전체 로딩에 닿는다 |

**추천: 방법 1.** 원인 두 줄만 고치고 파일이 1개로 가장 적다. `status.py`는 이미 날짜 합계라 고치지 않고, 고친 뒤 뷰의 판단과 현황 표가 같은 기준이 된다. 선택은 사람이 한다.

## 6. 영향 범위

바꿀 코드마다 쓰는 곳은 `harness/CONTRACT-3.md` 「영향 범위」 표에 있다. `keep-3.md`에 없는 영향 기능(F-PICKUP-002만 있다):

- 규칙을 모두 지킨 예약은 받고 예약 1건 · 알림 1건을 저장한다 (OK)
- 픽업은 지금부터 2시간 뒤부터 받는다 (RP3)
- 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4)
- 한 번에 1~10개만 받는다 (RP5)
- 같은 시각에 몰린 예약이 하루 한도를 넘으면 안내하고 거절한다 (RP6)
- 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO)
- 「예약 현황」 표의 날짜별 합계 · 한도 초과 표시 (새 기능)

## 7. 추측 · 확인하지 못한 것

- `templates/reservations/_status.html`은 열어 읽지 않았다. 「한도 초과」 표시는 `status.py:39`로 짐작했다.
- 다른 매장의 요일 어긋남(강남점 휴무 6 → 토요일이 걸림, 판교점 휴무 1 → 월요일이 걸림)은 코드로 계산했을 뿐 실행하지 않았다.
- 서울 시각 범위 조건이 SQLite · UTC 저장에서 08:00 예약을 올바른 날로 묶는지는 코드를 고치지 않아 실행해 보지 않았다.

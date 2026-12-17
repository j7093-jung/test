# 문제 3 코드 리뷰 (review-diff)

기준점 `fixed-2` · 수정 파일 1개: `reservations/views.py` (명세: `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md` · `notes/analysis-3.md`)

## 결론

필수 수정 없음. 바뀐 줄은 원인 두 곳에 직접 닿고 요청의 완료 조건을 채웠다.

## 확인한 결과

| 확인 | 결과 | 근거 |
|---|---|---|
| 바뀐 파일 | 통과 | `git diff fixed-2 --stat`: `reservations/views.py` 1개(+7 −2) |
| 약속한 범위 | 통과 | `[범위] 통과 ? fixed-2 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 휴무 요일 (RP1) | 통과 | `views.py:51`이 `pickup_date.weekday()`와 `closed_weekday`(월=0, `models.py:14`)를 견준다 |
| 하루 한도 (RP6) | 통과 | `views.py:66-69`가 서울 시각 기준 그날 0시 이상 다음날 0시 미만으로 합계를 낸다(`TIME_ZONE="Asia/Seoul"`, `USE_TZ=True`) |
| 안내 문구 · 우선순위 · 저장 · 알림 | 통과 | `if/elif` 순서와 문구, 저장과 알림은 바뀌지 않았다 |
| 회귀 테스트 | 통과 | `[회귀 테스트] 8개 중 8개 통과` |
| 재현 테스트 | 통과 | `[재현 테스트] 2개 중 2개 통과` |
| 그 밖의 테스트 | 통과 | `test_3_ids.py ? 3개 중 3개 통과` |
| before → after | 통과 | 규칙과 같은 경우 2 → 5 |
| 일반적인 코드인가 | 통과 | 테스트 데이터에 맞춘 상수나 분기가 없다 |

## 지적

필수 수정: 없음

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 참고 | `reservations/views.py:66-67` | 하루 경계를 `make_aware`가 기본 시간대로 처리한다. 서울은 일광절약시간이 없어 지금은 문제가 없다 | 조치 필요 없음 |
| 참고 | `reservations/views.py:51` | `closed_weekday`가 월요일=0이라는 전제는 `models.py:14` 주석에 의존한다. 휴무 요일을 바꾼 매장은 테스트가 다루지 않는다(추측: C1은 본점 월요일만 쓴다) | 조치 필요 없음. 다음 테스트 보강 때 다른 휴무 요일 행을 더한다 |
| 참고 | 측정 출력 | `--label after` 측정이 커밋 전 상태(`fixed-2-dirty`)에서 돌았다. 비교는 유효하다 | 커밋한 뒤 after만 다시 측정하면 기록이 깔끔하다 |

## 추측 · 미확인

- 리뷰어는 `check.py all`을 돌리지 않았다. 메인 대화에서 돌려 문제 1 · 2 · 3이 모두 통과했다.
- 측정 출력 일부 글자가 깨져 요약 줄과 `[비교]` 표로 판단했다.

---

# 두 번째 리뷰 (code-review: Standards · Spec)

범위 `fixed-2`(a019fca)..HEAD(c4cb953) · 커밋 `c4cb953 문제 3 수정` 하나 · 명세 `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md` · 서브에이전트가 코드만 읽고 리뷰함(테스트는 돌리지 않음)

**결론: 필수 수정 0건.** 문제 3 수정은 명세(RP1 · RP6)를 충족한다. 참고 3건(Standards 2, Spec 1).

## Standards

필수 수정: 없음. 앱 코드는 확정한 수정 파일 `reservations/views.py` 한 개(+7/-2)뿐이고, 테스트 · harness · seed · docs · `bakery/diagnostics.py`는 diff에 없다. 테스트 값에 맞춘 분기나 상수가 없다.

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 참고 | `reservations/views.py:65-73` | 「서울 날짜 → 그날 범위」 계산이 `reservations/status.py:25-33`의 날짜 그룹핑과 개념상 중복일 수 있다(possible Duplicated Code, 추측 수준). `status.py`는 수정 파일 밖이다 | 지금은 그대로 둔다. 다음에 손댈 때 공용 헬퍼를 고려한다 |
| 참고 | `reservations/views.py:66-67` | 한 줄이 길고 `combine(…, time.min)`이 두 번 반복된다. 동작에는 문제가 없다 | `day_end = day_start + timedelta(days=1)`로 줄일 수 있다. 서울은 DST가 없어 결과가 같다 |

## Spec

필수 수정: 없음.

- RP1: `views.py:51`이 `pickup_date.weekday()`(월=0)와 `closed_weekday`를 견준다. 월요일 거절 · 일요일 허용이 된다. 문구는 그대로다.
- RP6: `views.py:66-73`이 서울 시각 기준 그날 0시 이상 다음날 0시 미만의 합계를 낸다. 10+3>12 거절(남은 수량 2개) · 10+2=12 허용이 성립한다.
- RP2~RP5 · 안내 문구 · 우선순위 · 저장 · 알림은 diff에 없다. 「예약 현황」 표(`status.py`)는 이미 서울 날짜 합계라 같은 기준이 된다. 추가된 동작(scope creep)은 없다.

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 참고 | `reservations/views.py:49` (이번 diff 밖) | 날짜 범위 판단(`now.date()`, 서울)과 한도 합계(`pickup_date`, 서울)가 기준이 같아 문제는 없다. 개선 요청서의 세 경우가 규칙대로 나올 것으로 읽힌다(직접 실행하지 않은 추측) | 조치 불필요 |

## 요약

- Standards: 필수 0 · 참고 2. 가장 큰 문제는 날짜 → 범위 계산이 `status.py`와 개념상 중복일 수 있다는 점이다(수정 파일 밖이라 조치 불필요).
- Spec: 필수 0 · 참고 1. 가장 큰 문제는 없다.

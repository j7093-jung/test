# 문제 2 코드 리뷰 (review-diff)

기준점 `baseline-2` · 수정 파일 4개: `catalog/templatetags/member.py` · `catalog/shop_views.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`

## 결론

필수 수정 없음. 요청서의 완료 조건 둘(모든 화면의 금액이 같다 · 설정 한 곳만 바꾸면 다섯 화면이 따라간다)을 채웠고 범위도 지켰다.

## 확인한 결과

| 확인 | 결과 | 근거 |
|---|---|---|
| 바뀐 파일 | 약속한 4개만 | `git diff baseline-2 --stat` 4개 파일 +17/-19 |
| 범위 | 통과 | `[범위] 통과 ? baseline-2 뒤 수정 파일 4개 중 4개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 제약 3 (`bakery/settings.py`) | 그대로 | 수정 목록에 없음 |
| 회귀 테스트 | 통과 | `[회귀 테스트] 8개 중 8개 통과` |
| 재현 테스트 | 통과 | `[재현 테스트] 3개 중 3개 통과` |
| 완료 조건 1 | 충족 | 상세 · 장바구니 · 주문이 `pricing.member_price`를 쓴다(`catalog/shop_views.py:17,63,82`). 목록은 같은 함수를 필터로 쓴다 |
| 완료 조건 2 | 충족 | 설정을 읽는 곳은 `catalog/templatetags/member.py:15` 하나. 배너는 `{{ member_discount_rate }}` |
| 제약 2 | 지킴 | 뷰의 `0.9` · `ROUND_HALF_UP` 계산이 사라지고, 버림은 `member.py`에만 있다 |
| 제약 4 | 그대로 | 배너 한 줄만 바뀌었고 설정이 10%일 때 문구는 이전과 같다 |

## 지적

필수 수정: 없음

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/templatetags/member.py:21-22` | 할인율이 0이면 정가를 그대로 돌려준다. 분기가 등급이 아니라 할인율 값으로 갈린다. 지금 설정(일반 0%)에서는 P1과 맞다. 골드를 0%로 두거나 일반에 할인을 주면 0일 때만 10원 미만을 버리지 않아 P2와 어긋난다 | 지금은 고치지 않아도 된다. 필요해지면 기준을 등급으로 바꾸고 할인율 0인 등급의 테스트를 더한다 |
| 참고 | `catalog/shop_views.py:7` | 뷰가 `templatetags` 모듈을 import한다. 원인 분석 추천안이 단점으로 적어 둔 구조다 | 나중에 `catalog/pricing.py`로 옮길 수 있다. 이번 수정 파일 범위 밖이라 지금은 둔다 |

추측: 검사 출력의 측정 부분은 한글이 깨져 직접 읽지 못했다. 수치는 `[비교]` 표와 대조해 같음을 확인했다.

---

# 두 번째 리뷰 (code-review: Standards · Spec)

범위 `baseline-2`(061420a)..`fixed-2`(a019fca) · 커밋 `a019fca 문제 2 수정` 하나 · 명세 `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md` · 서브에이전트가 코드만 읽고 리뷰함(테스트는 돌리지 않음)

**결론: 필수 수정 0건.** 명세(P1~P4 · 제약 1~4 · 완료 조건)를 코드로 충족한다. 참고 4건(Standards 3, Spec 1).

## Standards

필수 수정: 없음. 수정은 확정한 수정 파일 4개 안에서만 이뤄졌고, 테스트 값에 맞춘 분기나 상수가 없다.

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/shop_views.py:6` · `catalog/context_processors.py:3` | 뷰와 컨텍스트 프로세서가 `templatetags` 모듈을 import한다. 필터 모듈이 가격 계산 모듈 역할을 한다(possible Divergent Change, 추측 수준). 분석 단계에서 이미 알려진 단점이다 | 다음에 손댈 때 `catalog/pricing.py`로 옮기고 필터는 그것을 부르게 한다 |
| 참고 | `catalog/templatetags/member.py:13-15` | `discount_rate`는 설정 한 줄을 읽어 넘기기만 한다(possible Middle Man). 설정 접근을 한 곳으로 모으는 의도라 정당하고 G2에도 맞는다 | 조치 불필요 |
| 참고 | `catalog/shop_views.py:18` · `catalog/context_processors.py:14` | `show_member_price: tier != "basic"` 계산이 두 곳에 중복이다. 이번 diff가 만든 중복이 아니라 기존 코드다(possible Duplicated Code) | 이번 범위 밖. 나중에 한 곳으로 모은다 |

## Spec

필수 수정: 없음. 상세 · 장바구니 · 주문이 모두 `pricing.member_price`를 쓰고(`shop_views.py:17,63,82`), 설정은 `member.py:15` 한 곳에서만 읽고, 배너는 `{{ member_discount_rate }}%`(`header_extra.html:11`)다. 설정값(`bakery/settings.py:69`)과 표시 형식은 그대로다. G1 · G2 통과는 코드로 본 추측이고 이 리뷰에서 실행하지 않았다.

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/templatetags/member.py:22-23` | `rate == 0` 분기가 「일반 등급」을 암묵적으로 표현하고 근거가 코드에 적혀 있지 않다. 골드 할인율을 0으로 두면 정가가 나와 P2의 버림과 어긋날 수 있다 | 조치 불필요. 필요하면 주석에 「할인율 0%는 정가 표시(P1)」라고 적는다 |

## 요약

- Standards: 필수 0 · 참고 3. 가장 큰 문제는 뷰가 `templatetags`를 import하는 구조다(수정 파일 4개 제한 안의 선택이라 위반은 아니다).
- Spec: 필수 0 · 참고 1. 가장 큰 문제는 `rate == 0` 분기의 근거가 코드에 없다는 점이다.

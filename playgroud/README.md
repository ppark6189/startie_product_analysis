# README

# Startie 분석 노트북 상세 정리

이 문서는 업로드된 3개 노트북 파일에서 **실제로 어떤 분석을 수행했는지**를 빠짐없이 상세하게 정리한 문서입니다.  
의도적으로 짧게 요약하지 않았고, 각 노트북이 어떤 데이터셋을 불러왔는지, 어떤 코호트를 정의했는지, 어떤 파생변수를 만들었는지, 어떤 질문을 검증했는지, 어떤 기준으로 지표를 계산했는지까지 단계별로 정리했습니다.

분석 대상 노트북은 아래 3개입니다.

1. `z_mission2_2_activation_funnel_analysis.ipynb`
2. `z_mission3_1_funnel_cohort_problem_definition.ipynb`
3. `z_playground.ipynb`

---

# 1. 전체 노트북 공통 분석 맥락

세 노트북은 모두 Startie 서비스의 **초기 사용자 행동, Activation, Quiz 제출, 전환, 리텐션, 과금 구간**을 중심으로 서로 연결된 문제를 다룹니다.

공통적으로 반복되는 분석 기준은 다음과 같습니다.

## 1-1. 코호트 기준
- 기준 가입일: `2025-01-06` 이후 가입자
- 초기 행동 관측 구간: 가입 후 `8일 이내`
- 일부 전환 KPI 관측 구간: 가입 후 `14일 이내`

즉, 신규 가입자 코호트를 기준으로,
- 초반 8일 안에 어떤 행동을 했는지
- 퀴즈 제출까지 갔는지
- 그 이후 리텐션과 매출이 어떻게 갈리는지
- 서비스 이용권 구조와 실제 학습 행동이 논리적으로 맞는지

를 단계별로 확인하는 구조입니다.

## 1-2. 자주 사용된 원본/전처리 데이터
노트북들에서 반복적으로 불러오는 데이터는 아래와 같습니다.

### `users_clean.csv`
주요 컬럼:
- `user_id`
- `signup_date`
- `activation_date`
- `plan_start_date`
- `churn_date`
- `last_active_date`
- `acquisition_source`
- `signup_method`
- `device_type`
- `gender`
- `age_group`
- `job_category`
- `state`

### `event_logs_clean.csv`
주요 컬럼:
- `user_id`
- `session_id`
- `event_name`
- `event_timestamp`
- `event_sequence`
- `device_type`
- `page_name`
- `course_id`
- `lesson_id`

### `event_logs_2_clean.csv`
세션 단위 요약 로그로 사용됨.
주요 컬럼:
- `user_id`
- `session_id`
- `session_start`
- `session_end`
- `ordered_events`

### `lessons.csv`
주요 컬럼:
- `lesson_id`
- `duration_min`

### `plan_history.csv`
주요 컬럼:
- `user_id`
- `action`
- `action_date`

### `payment_transactions.csv`
주요 컬럼:
- `user_id`
- `transaction_date`
- `status`
- `amount`

### `payment_total.csv`
유저 단위 결제/이용권 요약 테이블로 사용됨.
주요 컬럼(코드상 사용 기준):
- `user_id`
- `first_plan_action_date`
- `last_plan_action_date`
- `latest_plan_name`
- `cancel_count`
- `is_subscriber`
- `has_completed_payment`

## 1-3. 공통 처리 방식
여러 노트북에서 CSV 인코딩 문제를 방지하기 위해 다음 순서로 읽는 유틸 함수를 사용했습니다.
- `utf-8`
- `utf-8-sig`
- `cp949`
- 경우에 따라 `euc-kr`, `latin1`

또한 날짜 컬럼은 `parse_dates` 또는 `pd.to_datetime`으로 일관되게 변환했습니다.

---

# 2. `z_mission2_2_activation_funnel_analysis.ipynb` 상세 정리

이 노트북은 **Activation Funnel 자체를 세부 행동 기준으로 쪼개서 보는 분석**입니다.  
핵심은 단순히 `lesson_started -> lesson_completed -> quiz_submitted`만 보는 것이 아니라, 그 사이에 끼는 행동들이 퀴즈 전환에 어떤 영향을 주는지를 확인하는 것입니다.

---

## 2-1. 노트북의 명시적 목표
노트북 첫 셀에서 정의한 목표는 다음과 같습니다.

- 기본 activation 퍼널을 `lesson_started -> lesson_completed -> quiz_submitted`로 고정
- 퍼널 사이에 끼는 행동을 기준으로 행동 기반 서브 퍼널 분석
- 어떤 행동이 퀴즈 전환을 돕고, 어떤 행동이 방해하는지 확인

즉, 이 노트북은 “활성화 퍼널이 어디서 끊기느냐”보다 한 단계 더 들어가서,  
**퍼널 각 구간의 전환율 차이를 설명해 줄 행동 신호**를 찾는 데 집중합니다.

---

## 2-2. 코호트와 데이터 로드
### 코호트 정의
- `signup_date >= 2025-01-06`
- 가입 후 `8일 이내` 행동만 사용

### 불러온 데이터
- `users_clean.csv`
- `event_logs_clean.csv`
- `lessons.csv`

### 생성한 코호트 테이블
`cohort`에는 다음 컬럼이 들어갑니다.
- `user_id`
- `signup_date`
- `device_type`
- `early_window_end = signup_date + 8일`

이 코호트의 크기는 `14,050명`입니다.

---

## 2-3. 초기 이벤트 필터링
`early_events`를 만들 때 수행한 작업은 다음과 같습니다.

1. `cohort`와 `events`를 `user_id` 기준으로 merge
2. 아래 조건으로 초기 행동만 필터링
   - `event_timestamp >= signup_date`
   - `event_timestamp < early_window_end`
3. 시간 순서 분석을 위해 정렬
   - `user_id`
   - `event_timestamp`
   - `event_sequence`
4. `event_date = event_timestamp`의 날짜 floor 처리

즉, 한 유저가 가입 후 8일 안에 어떤 이벤트를 어떤 순서로 했는지를 안정적으로 보려는 전처리입니다.

---

## 2-4. 기본 Activation Funnel 정의
이 노트북의 baseline funnel은 아래 3단계입니다.

1. `Lesson Started`
2. `Lesson Completed`
3. `Quiz Submitted`

이를 만들기 위해 유저별로 두 종류의 집계를 수행했습니다.

### A. 유저별 첫 이벤트 시점
`first_event`
- `signup_completed` 최초 시점
- `lesson_started` 최초 시점
- `lesson_completed` 최초 시점
- `quiz_submitted` 최초 시점
- `onboarding_completed` 최초 시점
- `pricing_page_viewed` 최초 시점
- `plan_selected` 최초 시점
- `course_searched` 최초 시점
- `course_detail_viewed` 최초 시점
- `course_wishlisted` 최초 시점

이후 컬럼명을 `first_..._at` 형식으로 바꿨습니다.

### B. 유저별 이벤트 발생 횟수
`event_counts`
- 이벤트별 발생 횟수를 `*_cnt` 컬럼으로 생성

예:
- `signup_completed_cnt`
- `lesson_started_cnt`
- `lesson_completed_cnt`
- `quiz_submitted_cnt`
- `onboarding_completed_cnt`
- `pricing_page_viewed_cnt`
- `plan_selected_cnt`
- `course_searched_cnt`
- `course_detail_viewed_cnt`
- `course_wishlisted_cnt`

### C. 통합 분석 테이블
`funnel_users = cohort + first_event + event_counts`

여기서 이벤트가 한 번도 없어서 컬럼이 누락되는 상황까지 대비해,
필요한 `*_cnt`, `first_*_at` 컬럼은 없으면 0 또는 datetime 변환 처리까지 해둡니다.

---

## 2-5. 퍼널 진입 여부 플래그 생성
이 노트북에서 실제 퍼널 판정은 단순 카운트가 아니라 **시간 순서를 고려**합니다.

### `has_lesson_started`
- `first_lesson_started_at`가 존재하면 True

### `has_lesson_completed`
아래 조건을 모두 만족해야 True
- `first_lesson_completed_at` 존재
- `first_lesson_started_at` 존재
- `first_lesson_completed_at >= first_lesson_started_at`

즉, 레슨 시작 없이 완료가 먼저 찍힌 비정상 케이스를 막는 의도입니다.

### `has_quiz_submitted`
아래 조건을 만족해야 True
- `first_quiz_submitted_at` 존재
- `first_lesson_completed_at` 존재
- `first_quiz_submitted_at >= first_lesson_completed_at`

즉, 퀴즈 제출도 레슨 완료 이후의 정상 흐름으로만 인정합니다.

### baseline funnel 결과
기본 퍼널 집계 결과는 아래와 같습니다.
- Cohort: `14,050`
- Lesson Started: `10,653`
- Lesson Completed: `9,881`
- Quiz Submitted: `2,350`

즉, 가입 후 8일 기준으로 레슨 진입과 레슨 완료는 상당히 일어나지만,  
퀴즈 제출 단계에서 크게 줄어드는 구조를 이 노트북의 baseline으로 삼고 있습니다.

---

## 2-6. 서브 퍼널 분석을 위한 파생 변수 생성
이 노트북의 핵심은 바로 여기입니다.  
퀴즈 전환에 영향을 줄 수 있는 행동/환경 변수를 만들기 위해 여러 프록시 변수를 생성합니다.

### 2-6-1. 온보딩 여부
`has_onboarding`
- `onboarding_completed_cnt > 0` 이면 1, 아니면 0

### 2-6-2. 탐색 행동 여부
`has_exploration`
아래 중 하나라도 있으면 1
- `course_searched_cnt > 0`
- `course_detail_viewed_cnt > 0`
- `course_wishlisted_cnt > 0`

즉, 유저가 레슨 진입 전후로 강의 탐색 성격의 행동을 했는지 묶어서 보는 변수입니다.

### 2-6-3. 가격 탐색 여부
`has_pricing`
아래 중 하나라도 있으면 1
- `pricing_page_viewed_cnt > 0`
- `plan_selected_cnt > 0`

즉, 가격을 보거나 플랜을 고른 흔적이 있는지를 보는 변수입니다.

### 2-6-4. 총 학습 시간 프록시
실제 watch_time 로그가 없기 때문에 다음 방식으로 근사합니다.

1. `early_events`에서 `lesson_completed` 이벤트만 추출
2. `lesson_id` 기준으로 `lessons.csv`와 merge
3. 유저별로 `duration_min` 합산
4. 컬럼명: `total_completed_duration_8d`

즉, “가입 후 8일 안에 완료한 레슨 길이의 합”을 총 학습 시간 프록시로 사용합니다.

### 2-6-5. 학습 시간 구간화
`duration_bucket`
구간은 다음과 같습니다.
- `0`
- `1-10 min`
- `11-30 min`
- `31-60 min`
- `60+ min`

### 2-6-6. 재시청 / 반복 행동 프록시
전용 `lesson_rewatched` 로그가 없기 때문에 다음 방식으로 근사합니다.

1. `lesson_started` 이벤트만 추출
2. `user_id`, `lesson_id` 기준으로 시작 횟수 계산
3. 어떤 `lesson_id`든 동일 레슨 시작 횟수가 2회 이상이면 반복 진입으로 판단
4. 유저별 반복 레슨 개수를 `rewatch_lessons`로 집계
5. `rewatch_lessons >= 1`이면 `has_rewatch_proxy = 1`

즉, 한 유저가 같은 레슨에 두 번 이상 들어갔으면 재시청/반복 행동이 있다고 본 것입니다.

### 2-6-7. 레슨 시작 속도
`days_to_lesson_start = first_lesson_started_at - signup_date`
이를 다시 `start_speed`로 구간화합니다.
- `Day 0`
- `Day 1-2`
- `Day 3-7`

이 변수는 만들어졌지만, 본 노트북 후반 셀에서는 직접 그래프/지표로 사용하지는 않았습니다.  
즉, 이후 추가 분석용으로 준비된 파생 변수입니다.

---

## 2-7. 온보딩 완료 여부 분석
### 분석 질문
- 온보딩 완료 유저와 미완료 유저는 `lesson_completed` 전환율이 다른가?

### 분석 퍼널
`onboarding_completed -> lesson_started -> lesson_completed`

### 계산 방식
그룹별로 아래를 집계합니다.
- 전체 유저 수
- `lesson_started_users`
- `lesson_completed_users`

그리고 아래 비율을 계산합니다.
- `lesson_complete_rate = lesson_completed_users / lesson_started_users`

### 결과
- Onboarding Incomplete
  - users: `6,138`
  - lesson_started_users: `3,688`
  - lesson_completed_users: `3,687`
  - lesson_complete_rate: `1.00`
- Onboarding Complete
  - users: `7,912`
  - lesson_started_users: `6,965`
  - lesson_completed_users: `6,194`
  - lesson_complete_rate: `0.89`

### 실제로 이 셀에서 본 것
이 셀은 **온보딩을 완료한 집단과 미완료 집단이 레슨 시작/완료 흐름에서 어떻게 다른지**를 비교합니다.  
다만 수치상으로는 `Onboarding Incomplete` 집단의 lesson_complete_rate가 100%로 나오는데, 이는 이 비율이 `lesson_started_users`를 분모로 잡기 때문에 발생한 결과입니다. 즉, 이 노트북에서는 “온보딩이 시작 자체를 늘리느냐”와 “시작 후 완료까지 끌고 가느냐”가 분리되어 있어 해석 시 주의가 필요합니다.

### 시각화
각 그룹별로 별도 funnel chart를 그립니다.
- `Onboarding Incomplete Funnel`
- `Onboarding Complete Funnel`

---

## 2-8. 강의 탐색 행동 분석
### 분석 질문
- 강의 상세/검색/찜을 한 유저와 안 한 유저는 `lesson_completed` 전환율이 다른가?

### 분석 퍼널
`lesson_started -> exploration 여부 -> lesson_completed`

### 계산 방식
`has_lesson_started == True` 유저만 대상으로 그룹화 후,
- 유저 수
- `lesson_completed_users`

를 집계하고,
- `lesson_complete_rate = lesson_completed_users / users`

를 계산합니다.

### 결과
- No Exploration
  - users: `2,258`
  - lesson_completed_users: `1,909`
  - lesson_complete_rate: `0.85`
- Exploration Done
  - users: `8,395`
  - lesson_completed_users: `7,972`
  - lesson_complete_rate: `0.95`

### 실제로 본 내용
이 분석은 강의 탐색 행동을 한 유저가 레슨 완료까지 더 잘 가는지 보는 것입니다.  
즉, 유저가 강의를 검색하고 상세를 보고 찜하는 과정이 단순 주변 행동이 아니라,  
**레슨 완료 가능성이 높은 준비 행동인지**를 확인하는 성격입니다.

### 시각화
두 그룹 각각에 대해 funnel chart를 생성합니다.
- `No Exploration Funnel`
- `Exploration Done Funnel`

---

## 2-9. 가격 탐색 행동 분석
### 분석 질문
- 가격을 본 유저가 오히려 퀴즈를 안 하는가?
- 구매 고민이 검증 행동을 방해하는가?

### 분석 퍼널
`lesson_completed -> pricing 여부 -> quiz_submitted`

### 계산 방식
`has_lesson_completed == True` 유저만 대상으로,
- 유저 수
- `quiz_users`

를 집계하고
- `quiz_conversion_rate = quiz_users / users`

를 계산합니다.

### 결과
- No Pricing Check
  - users: `3,421`
  - quiz_users: `676`
  - quiz_conversion_rate: `0.20`
- Pricing Checked
  - users: `6,460`
  - quiz_users: `1,674`
  - quiz_conversion_rate: `0.26`

### 실제로 본 내용
이 셀은 가격 페이지 방문이나 플랜 선택 행동이 “결제 고민 때문에 퀴즈를 회피하게 만드는 방해 행동”인지,  
반대로 “의사결정이 진전된 유저 신호”인지를 확인합니다.

### 시각화
- `No Pricing Check Funnel`
- `Pricing Checked Funnel`

으로 별도 퍼널을 생성합니다.

---

## 2-10. 재시청 / 반복 행동 프록시 분석
### 분석 질문
- 동일 lesson 재진입이 있는 유저는 퀴즈 전환율이 낮은가?
- 이해 부족 신호가 quiz 회피와 연결되는가?

### 분석 퍼널
`lesson_completed -> rewatch proxy 여부 -> quiz_submitted`

### 계산 방식
`has_lesson_completed == True` 유저만 대상으로
- 유저 수
- `quiz_users`

집계 후,
- `quiz_conversion_rate = quiz_users / users`

계산

### 결과
- No Rewatch Proxy
  - users: `6,088`
  - quiz_users: `1,437`
  - quiz_conversion_rate: `0.24`
- Rewatch Proxy
  - users: `3,793`
  - quiz_users: `913`
  - quiz_conversion_rate: `0.24`

### 실제로 본 내용
이 분석은 반복 진입이 이해 부족, 망설임, 난이도 문제 같은 신호인지 확인하려는 것입니다.  
하지만 이 노트북 내 결과상으로는 재시청 프록시 여부에 따른 퀴즈 전환율 차이가 거의 없습니다.

### 시각화
- `No Rewatch Proxy Funnel`
- `Rewatch Proxy Funnel`

---

## 2-11. 학습 시간 분석
### 분석 질문
- 오래 학습한 유저가 퀴즈를 더 많이 하는가?
- 오래 봤는데도 퀴즈를 안 하면 확신 부족 문제인가?

### 분석 퍼널
`lesson_completed/학습 구간 -> quiz_submitted`

실제 계산에서는 `has_lesson_started == True` 유저를 기준으로 `duration_bucket`별 비교를 수행합니다.

### 계산 방식
학습 시간 버킷별로
- 유저 수
- `quiz_users`

를 집계하고,
- `quiz_conversion_rate = quiz_users / users`

계산

### 결과
- `0`
  - users: `772`
  - quiz_users: `0`
  - quiz_conversion_rate: `0.00`
- `1-10 min`
  - users: `1,907`
  - quiz_users: `478`
  - quiz_conversion_rate: `0.25`
- `11-30 min`
  - users: `4,044`
  - quiz_users: `567`
  - quiz_conversion_rate: `0.14`
- `31-60 min`
  - users: `2,988`
  - quiz_users: `925`
  - quiz_conversion_rate: `0.31`
- `60+ min`
  - users: `942`
  - quiz_users: `380`
  - quiz_conversion_rate: `0.40`

### 실제로 본 내용
이 셀은 레슨 소비량이 많을수록 퀴즈 제출 가능성이 높아지는지 보는 것입니다.  
다만 단순 선형 관계가 아니라 일부 중간 구간(`11-30 min`)에서 낮고, 고시간 구간에서 다시 높아지는 형태까지 확인하고 있습니다.

### 시각화
- `Quiz Conversion by Total Learning Time` bar chart
- x축: `duration_bucket`
- y축: `quiz_conversion_rate`
- 텍스트: 각 버킷의 유저 수

---

## 2-12. 디바이스 / 환경 분석
### 분석 질문
- 모바일과 웹에서 `quiz_submitted` 비율이 다른가?
- 특정 디바이스에서 숨은 UX 병목이 있는가?

### 계산 방식
`has_lesson_started == True` 유저를 대상으로,
- device_type별 유저 수
- `quiz_users`

를 집계하고,
- `quiz_conversion_rate = quiz_users / users`

계산

### 결과
- android
  - users: `2,530`
  - quiz_users: `434`
  - quiz_conversion_rate: `0.17`
- ios
  - users: `3,200`
  - quiz_users: `693`
  - quiz_conversion_rate: `0.22`
- web
  - users: `4,923`
  - quiz_users: `1,223`
  - quiz_conversion_rate: `0.25`

### 실제로 본 내용
이 분석은 Quiz 제출 단계의 병목이 콘텐츠 자체 문제가 아니라 **디바이스별 UX 차이**일 수 있는지를 보는 목적입니다.

### 시각화
- `Quiz Conversion by Device Type` bar chart

---

## 2-13. 노트북 말미의 해석 가이드
마지막 markdown 셀에서는 이 노트북을 어떻게 해석해야 하는지를 직접 적어두었습니다.

핵심 해석 포인트는 다음과 같습니다.
- 온보딩 미완료에서 lesson_completed 전환이 낮으면 초기 이해도 문제
- 탐색 부족에서 lesson_completed 전환이 낮으면 콘텐츠 선택 확신 문제
- 가격 탐색 후 quiz 미전환이 크면 구매 고민이 검증 행동을 방해
- rewatch proxy가 높은데 quiz 전환이 낮으면 콘텐츠 난이도 문제 가능성
- 총 학습 시간이 충분한데 quiz 전환이 낮으면 확신 부족 문제 가능성
- device 차이가 크면 퀴즈 UX 또는 인터페이스 문제 가능성

즉, 이 노트북은 “병목 구간이 어디냐”를 넘어서  
**병목이 왜 생기는지 설명 가능한 행동 신호를 찾는 진단용 노트북**입니다.

---

# 3. `z_mission3_1_funnel_cohort_problem_definition.ipynb` 상세 정리

이 노트북은 Mission 2보다 한 단계 위에서,  
**신규 유저 코호트를 어떤 문제 그룹으로 나눌 것인지 정의하는 문제정의 노트북**입니다.

즉, 단순히 행동 차이를 보는 것이 아니라  
“지금 해결해야 할 핵심 문제 유저는 누구인가?”를 데이터로 규정하는 것이 목표입니다.

---

## 3-1. 노트북의 명시적 목표
첫 셀에서 정의한 목표는 아래와 같습니다.

- `2025-01-06` 이후 가입한 신규 유저 코호트를 기준으로 초기 퍼널 병목 정의
- 유저 그룹별 행동 차이와 `전환 유저 vs 이탈 유저`의 초기 행동 차이 비교
- 최종적으로 `누가 문제 유저인지`를 데이터 기반으로 규정

### 분석 가설
- 현재 가장 큰 병목은 `Acquisition -> Activation`
- Activation 내부 병목은 `lesson_completed -> quiz_submitted`
- 따라서 핵심 문제 그룹은 `레슨은 완료했지만 퀴즈 제출까지 가지 못한 유저`일 가능성이 높음

즉, 이 노트북은 처음부터 `Quiz Drop` 그룹을 핵심 가설로 두고,  
그 가설이 데이터상 맞는지 확인하는 흐름입니다.

---

## 3-2. 데이터 로드와 코호트 생성
### 불러온 데이터
- `users_clean.csv`
- `event_logs_clean.csv`
- `plan_history.csv`
- `payment_transactions.csv`

### 코호트 생성
`cohort`에는 다음 컬럼이 포함됩니다.
- `user_id`
- `signup_date`
- `acquisition_source`
- `signup_method`
- `device_type`
- `gender`
- `age_group`
- `job_category`
- `state`
- `churn_date`
- `last_active_date`
- `early_window_end = signup_date + 8일`
- `conversion_window_end = signup_date + 14일`

코호트 크기:
- `14,050명`

---

## 3-3. 초기 8일 퍼널 정의
### 퍼널 단계
이 노트북의 초기 퍼널은 5단계입니다.

1. `Acquisition-Signup Completed`
2. `Activation-Lesson Started`
3. `Activation-Lesson Completed`
4. `Activation-Quiz Submitted`
5. `Activation-Aha Moment`

여기서 `Aha Moment`는 아래처럼 정의합니다.
- `lesson_completed >= 1` AND `quiz_submitted >= 1`

즉, 이 노트북에서는 Aha Moment를 “핵심 학습 + 검증 행동까지 완료한 상태”로 둡니다.

---

## 3-4. 초기 8일 이벤트 플래그 생성
### 처리 방식
1. `cohort`와 `events`를 merge
2. 가입 후 8일 이내 이벤트만 필터링
3. `event_name`을 pivot table로 변환하여 유저별 이벤트 플래그 생성
4. `funnel` 테이블 생성

### `funnel`에 포함된 주요 컬럼
- `user_id`
- `acquisition_source`
- `signup_method`
- `device_type`
- `state`
- `churn_date`
- 이벤트별 0/1 플래그

특히 아래 4개 이벤트는 없는 경우에도 컬럼을 0으로 강제 생성합니다.
- `signup_completed`
- `lesson_started`
- `lesson_completed`
- `quiz_submitted`

### 추가 파생 변수
- `aha_moment = (lesson_completed >= 1 and quiz_submitted >= 1)`

---

## 3-5. 초기 퍼널 단계별 집계
### 계산 방식
`funnel_summary`
- 전체 유저 수
- 각 단계별 유저 수
- 각 단계 비율(`users / total_users`)

### 결과
- Acquisition-Signup Completed: `14,050` (`100%`)
- Activation-Lesson Started: `10,653` (`75.82%`)
- Activation-Lesson Completed: `9,881` (`70.33%`)
- Activation-Quiz Submitted: `2,350` (`16.73%`)
- Activation-Aha Moment: `2,350` (`16.73%`)

### 실제로 본 내용
이 노트북에서는 `quiz_submitted`와 `aha_moment`가 같은 숫자로 나오므로,
초기 8일 기준 Aha를 사실상 **Quiz 제출까지 간 유저**로 보고 있습니다.

### 시각화
- `MISSION 3 Funnel: Acquisition to Activation` funnel chart

---

## 3-6. 문제 유저 그룹 정의
이 노트북에서 가장 중요한 부분입니다.

### 그룹 정의 규칙
기본값:
- `group = 'Aha Group'`

이후 조건에 따라 덮어씁니다.
- `lesson_completed == 0` 이면 `Low Engagement`
- `lesson_completed >= 1` 이고 `quiz_submitted == 0` 이면 `Quiz Drop`

즉, 최종 3개 그룹은 다음과 같습니다.

### `Low Engagement`
- 레슨 완료가 없는 유저
- 학습 진입 또는 학습 지속 자체가 약한 그룹

### `Quiz Drop`
- 레슨 완료는 했지만 퀴즈 제출은 없는 유저
- 학습 의지는 보였으나 핵심 검증 행동 직전에서 멈춘 그룹

### `Aha Group`
- 레슨 완료 + 퀴즈 제출까지 한 유저
- 핵심 경험을 완료한 그룹

### 그룹 규모 결과
- Quiz Drop: `7,531명` (`53.60%`)
- Low Engagement: `4,169명` (`29.67%`)
- Aha Group: `2,350명` (`16.73%`)

### 실제로 본 내용
이 노트북은 수치적으로도 `Quiz Drop`이 가장 큰 집단이라는 점을 보여주며,  
따라서 핵심 병목 해결 대상도 이 그룹이라고 규정합니다.

### 시각화
- `User Group Split in the First 8 Days` bar chart

---

## 3-7. 문제 그룹 프로필 비교
### 분석 목적
`Quiz Drop`과 `Aha Group`을 비교하여,
- 어떤 유입 채널에서 차이가 큰지
- 어떤 가입 방식에서 차이가 큰지
- 어떤 디바이스에서 차이가 큰지

를 확인합니다.

### 비교 대상 컬럼
- `acquisition_source`
- `signup_method`
- `device_type`

### 처리 방식
각 차원별로
- 그룹별 유저 수 집계
- 그룹 총 유저 수 대비 share 계산

즉, 절대 수만 보는 것이 아니라,  
각 그룹 안에서 채널/가입방식/디바이스 구성이 어떻게 다른지 비중으로 봅니다.

### 생성 결과물
`profile_summary`
주요 컬럼:
- `group`
- `value`
- `users`
- `dimension`
- `group_total`
- `share`

### 시각화
1. `Quiz Drop vs Aha Group by Acquisition Source`
2. `Quiz Drop vs Aha Group by Signup Method`
3. `Quiz Drop vs Aha Group by Device Type`

### 실제로 본 내용
이 분석은 “문제 그룹이 특정 채널/유입구/환경에 편중되어 있는가?”를 보는 것입니다.  
즉, 이후 액션을 퍼널 UX 개선으로 갈지, 유입 품질 개선으로 갈지 판단하기 위한 분해입니다.

---

## 3-8. 전환 유저 vs 이탈 유저 비교를 위한 outcome 변수 생성
이 노트북은 단순 행동 그룹만 보지 않고,  
그 그룹이 실제로 **전환과 이탈 결과에서 얼마나 다른지**도 봅니다.

### 전환 변수 정의
`Converted 14d`
- 가입 후 14일 이내 첫 구독 또는 완료 결제가 있었는가

이를 위해 두 가지 테이블을 만듭니다.

#### A. `first_subscribe`
- `plan_history`에서 `action == 'subscribe'`
- 유저별 가장 이른 구독일

#### B. `first_payment`
- `payment_transactions`에서 `status == 'completed'`
- 유저별 가장 이른 결제일

### outcome 테이블
포함 컬럼:
- `user_id`
- `signup_date`
- `conversion_window_end`
- `state`
- `churn_date`
- `first_subscribe_date`
- `first_payment_date`

### `converted_14d`
아래 둘 중 하나라도 만족하면 True
- `first_subscribe_date`가 가입일부터 14일 이내
- `first_payment_date`가 가입일부터 14일 이내

### `churned_user`
아래 둘 중 하나라도 만족하면 True
- `state == 'churned'`
- `churn_date`가 존재

이후 `funnel` 테이블에
- `converted_14d`
- `churned_user`

를 merge합니다.

---

## 3-9. 그룹별 전환율과 이탈률 계산
### 집계 방식
`group_outcome`
- `users`
- `converted_users`
- `churned_users`
- `conversion_rate_14d = converted_users / users`
- `churn_rate = churned_users / users`

### 결과
- Aha Group
  - users: `2,350`
  - converted_users: `962`
  - churned_users: `856`
  - conversion_rate_14d: `0.41`
  - churn_rate: `0.36`

- Low Engagement
  - users: `4,169`
  - converted_users: `271`
  - churned_users: `2,743`
  - conversion_rate_14d: `0.07`
  - churn_rate: `0.66`

- Quiz Drop
  - users: `7,531`
  - converted_users: `1,973`
  - churned_users: `3,534`
  - conversion_rate_14d: `0.26`
  - churn_rate: `0.47`

### 실제로 본 내용
이 분석은 단순히 `Quiz Drop` 규모가 크다는 사실을 넘어서,
- Aha Group보다 전환율이 명확히 낮고
- Low Engagement보다는 전환 가능성이 남아 있으며
- 규모도 가장 크다

는 점을 보여줍니다.  
즉, 개선 우선순위 측면에서 **가장 실무적으로 손대야 할 그룹**임을 뒷받침합니다.

### 시각화
- `Conversion and Churn by User Group` grouped bar chart

---

## 3-10. 전환 유저 vs 이탈 유저 초기 행동 강도 비교
### 분석 목적
문제 그룹 정의와 별개로,
실제로 전환된 유저와 이탈한 유저는 초기 행동 프로파일이 어떻게 다른지 비교합니다.

### 사용 지표
- `signup_completed`
- `lesson_started`
- `lesson_completed`
- `quiz_submitted`
- `aha_moment`

### 계산 방식
- `converted_14d == True` 인 유저 집합
- `churned_user == True` 인 유저 집합

각 집합에서 위 5개 지표의 평균을 계산  
(즉, 각 행동을 한 유저 비율과 같은 의미)

### 시각화
- `Early Funnel Profile: Converted vs Churned` radar chart

### 실제로 본 내용
이 차트는 전환 유저가 초기 퍼널 각 단계에 얼마나 강하게 도달하는지,
반대로 이탈 유저는 어느 단계에서 약한지 한눈에 비교하려는 목적입니다.  
특히 quiz_submitted와 aha_moment 차이가 큰지 보는 데 적합한 구조입니다.

---

## 3-11. 노트북 최종 문제정의
마지막 markdown 셀에서 이 노트북은 스스로 다음 질문에 답하도록 구성돼 있습니다.

1. 전체 신규 유저 중 `lesson_completed -> quiz_submitted`에서 얼마나 크게 이탈하는가?
2. `Quiz Drop`은 어떤 채널, 가입 방식, 디바이스에서 더 많이 발생하는가?
3. `Quiz Drop`의 14일 전환율과 이탈률은 `Aha Group` 대비 얼마나 불리한가?
4. 그렇다면 현재 해결해야 할 핵심 문제 유저는 누구인가?

### 최종 정의
- `Low Engagement`: 학습 진입 자체가 안 된 유저
- `Quiz Drop`: 학습 의지는 있지만 핵심 가치 경험 직전에서 멈춘 유저
- `Aha Group`: 이미 핵심 경험을 맛본 유저

그리고 결론적으로 Mission 3의 우선 문제 유저는 `Quiz Drop`이라고 명시합니다.

즉, 이 노트북은 **Activation 문제를 추상적으로 말하지 않고, 해결 대상 유저 세그먼트를 명확히 정의하는 역할**을 합니다.

---

# 4. `z_playground.ipynb` 상세 정리

이 노트북은 이름은 playground이지만, 실제로는 매우 많은 실험적/검증적 분석이 들어 있습니다.  
크게 보면 아래 4개 블록으로 구성됩니다.

1. `가입 후 8일 내 quiz_submitted 여부`에 따른 리텐션/매출 비교
2. 결과 해석용 숫자 표 정리
3. 유효 이용권 기간 외 강의 수강 여부 검증
4. `lesson_completed` 이후 후속 행동 시퀀스 분석
5. 학습 유저 디바이스 구성 확인

즉, 앞선 노트북들이 퍼널과 문제 유저 정의에 집중했다면,  
이 노트북은 **그 가설이 리텐션/매출로 이어지는지, 데이터 품질상 이상 행동은 없는지, 후속 행동 패턴은 무엇인지**를 더 깊게 파고드는 용도입니다.

---

## 4-1. 노트북의 명시적 목표
첫 markdown 셀에서 명시한 분석 목적은 아래와 같습니다.

이 노트북은
- 가입 후 8일 이내 `quiz_submitted` 여부에 따라 유저를 두 그룹으로 나누고,
- Retention과 Revenue KPI를 비교한다.

### 분석 기준
- 비교 코호트: `signup_date >= 2025-01-06`
- 그룹 구분: 가입 후 8일 이내 `quiz_submitted` 여부

### Retention KPI
- Week2 Learning Retention: 가입 후 8~14일 `lesson_started`
- Week4 Learning Retention: 가입 후 22~28일 `lesson_started`
- Habit Retention: Learning Stickiness (`L-DAU / L-MAU`)

### Revenue KPI
- 14일 내 유료 전환율
- 14일 내 매출액
- 14일 ARPU
- 14일 ARPPU

---

## 4-2. 데이터 로드와 기준 변수 설정
### 로드 데이터
- `users_clean.csv`
- `event_logs_clean.csv`
- `plan_history.csv`
- `payment_transactions.csv`

### 기준 상수
- `SIGNUP_CUTOFF = 2025-01-06`
- `EARLY_WINDOW_DAYS = 8`
- `CONVERSION_WINDOW_DAYS = 14`
- `WEEK2_RANGE = (8, 14)`
- `WEEK4_RANGE = (22, 28)`

### 코호트 생성
`cohort`
- `user_id`
- `signup_date`
- `early_window_end`
- `conversion_window_end`

비교 코호트 규모:
- `14,050명`

---

## 4-3. 퀴즈 제출 여부 기준 그룹 분리
### 처리 방식
1. `cohort`와 `events` merge
2. 가입 후 8일 이내 로그만 남김
3. `event_name == 'quiz_submitted'` 유저만 추출
4. `analysis_base` 생성

### `analysis_base` 주요 컬럼
- `user_id`
- `signup_date`
- `conversion_window_end`
- `quiz_submitted_8d`
- `quiz_group`

### 그룹 규칙
- `quiz_submitted_8d == True` → `Quiz Submitted (8d)`
- 그렇지 않으면 → `No Quiz Submitted (8d)`

### 그룹 규모
- No Quiz Submitted (8d): `11,700명`
- Quiz Submitted (8d): `2,350명`

이 시점에서 이미 Mission 3의 Aha Group 규모와 동일한 2,350명이 등장합니다.  
즉, 이 노트북은 사실상 **초기 퀴즈 제출 그룹 vs 비제출 그룹**의 장기 성과 비교 노트북입니다.

---

## 4-4. Week2 / Week4 Learning Retention 분석
### 정의
- Week2 Retention: 가입 후 8~14일 사이 `lesson_started`가 있었는가
- Week4 Retention: 가입 후 22~28일 사이 `lesson_started`가 있었는가

### 처리 방식
1. `events`에서 `lesson_started`만 추출
2. `analysis_base`와 merge
3. `days_since_signup = event_timestamp - signup_date`
4. `between(*WEEK2_RANGE)` / `between(*WEEK4_RANGE)`로 유저 플래그 생성
5. `analysis_base`에 `retained_week2`, `retained_week4` merge

### 요약 테이블
`retention_summary`
- `group_users`
- `week2_retained_users`
- `week4_retained_users`
- `week2_retention_rate_pct`
- `week4_retention_rate_pct`
- `week2_summary`
- `week4_summary`

### 결과
- No Quiz Submitted (8d)
  - group_users: `11,700`
  - week2_retained_users: `2,054`
  - week4_retained_users: `1,510`
  - week2_retention_rate_pct: `17.56%`
  - week4_retention_rate_pct: `12.91%`

- Quiz Submitted (8d)
  - group_users: `2,350`
  - week2_retained_users: `889`
  - week4_retained_users: `713`
  - week2_retention_rate_pct: `37.83%`
  - week4_retention_rate_pct: `30.34%`

### 실제로 본 내용
이 셀은 초기 퀴즈 제출이 이후 학습 리텐션과 얼마나 강하게 연결되는지를 보는 것입니다.  
Week2, Week4 모두 퀴즈 제출 그룹이 훨씬 높게 유지되는지 확인합니다.

---

## 4-5. Habit Retention / Learning Stickiness 분석
### 목적
단순 특정 주차 재방문 여부가 아니라,  
학습을 얼마나 습관처럼 반복하는지 보기 위한 지표입니다.

### 계산 방식
1. `lesson_started` 로그를 사용
2. `event_date` 단위로 중복 제거
3. 전체 학습 로그의 가장 마지막 날짜를 `latest_learning_date`로 설정
4. 최근 30일 구간을 `window_start = latest_learning_date - 29일`로 정의
5. 그룹별
   - `L-DAU`: 기준일 당일 학습 유저 수
   - `L-MAU 30d`: 최근 30일 학습 유저 수
6. `learning_stickiness = l_dau / l_mau_30d`

### 결과
기준일:
- `2025-05-20`

그룹별 결과:
- No Quiz Submitted (8d)
  - `l_dau = 646`
  - `l_mau_30d = 5,162`
  - `learning_stickiness_pct = 12.51%`

- Quiz Submitted (8d)
  - `l_dau = 284`
  - `l_mau_30d = 1,607`
  - `learning_stickiness_pct = 17.67%`

### 실제로 본 내용
초기 퀴즈 제출 그룹이 단순히 특정 주차 리텐션만 높은 게 아니라,  
학습 빈도 측면의 습관화 지표도 더 높은지를 확인합니다.

---

## 4-6. Revenue KPI 분석
### 목적
퀴즈 제출이 단순 행동지표인지, 아니면 실제 매출과도 연결되는지를 확인합니다.

### 전환 정의
14일 내 유료 전환:
- `plan_history`에서 가장 빠른 `subscribe`
- 가입일~가입 후 14일 사이 발생 여부

### 매출 정의
14일 내 완료 결제 금액:
- `payment_transactions`
- `status == 'completed'`
- 가입일~가입 후 14일 사이 발생한 거래만 포함

### 생성 테이블
#### `first_subscribe`
- 유저별 첫 구독일

#### `completed_payments`
- 완료 결제 건만 추출한 결제 테이블

#### `payments_14d`
- 14일 내 결제 건만 남긴 상세 결제 테이블

#### `paid_users_14d`
- 14일 내 구독 여부를 가진 유저 테이블

#### `revenue_summary`
주요 컬럼:
- `group_users`
- `paid_users_14d`
- `revenue_14d`
- `paid_conversion_14d_pct`
- `arpu_14d`
- `arppu_14d`
- `paid_conversion_summary`

### 결과
- No Quiz Submitted (8d)
  - group_users: `11,700`
  - paid_users_14d: `2,241`
  - revenue_14d: `130,421,100`
  - paid_conversion_14d_pct: `19.15%`
  - arpu_14d: `11,147.10`
  - arppu_14d: `58,197.72`

- Quiz Submitted (8d)
  - group_users: `2,350`
  - paid_users_14d: `960`
  - revenue_14d: `55,548,500`
  - paid_conversion_14d_pct: `40.85%`
  - arpu_14d: `23,637.66`
  - arppu_14d: `57,863.02`

### 실제로 본 내용
이 분석은 초기 퀴즈 제출 유저가
- 더 잘 남는지
- 더 잘 결제하는지
- 1인당 매출 기여가 더 높은지

를 동시에 확인합니다.  
특히 ARPPU는 비슷하지만 ARPU와 전환율은 크게 차이 나는 구조인지까지 볼 수 있게 되어 있습니다.

---

## 4-7. 해석용 최종 숫자 표 구성
노트북 중간에는 비율만이 아니라 **실제 숫자+비율 문장**이 같이 보이도록 정리한 셀이 있습니다.

### 출력한 표
1. `retention_summary[['quiz_group', 'group_users', 'week2_summary', 'week4_summary']]`
2. `stickiness_summary[['quiz_group', 'group_users', 'stickiness_summary']]`
3. `revenue_summary[['quiz_group', 'group_users', 'paid_conversion_summary', 'revenue_14d', 'arpu_14d', 'arppu_14d']]`

### 출력된 해석 문장
코드에서 직접 아래 문장을 print합니다.

#### Learning Retention 해석
- Quiz Submitted 그룹 Week2 Retention
- No Quiz Submitted 그룹 Week2 Retention
- Quiz Submitted 그룹 Week4 Retention
- No Quiz Submitted 그룹 Week4 Retention

#### Habit Retention 해석
- Quiz Submitted 그룹 Learning Stickiness
- No Quiz Submitted 그룹 Learning Stickiness

#### Revenue 해석
- Quiz Submitted 그룹 14일 내 유료 전환
- No Quiz Submitted 그룹 14일 내 유료 전환
- Quiz Submitted 그룹 14일 ARPU
- No Quiz Submitted 그룹 14일 ARPU

즉, 이 노트북은 단순 분석용뿐 아니라, 바로 문장으로 옮겨 발표/보고에 쓸 수 있는 숫자 형태까지 준비해 둔 상태입니다.

---

## 4-8. 유효 이용권 기간 외 강의 수강 검증: 1차 룰 기반 점검
노트북 후반부에서는 갑자기 결제/이용권 검증 로직이 들어갑니다.  
이 부분은 데이터 품질 점검 또는 과금/접근 정책 점검 성격이 강합니다.

markdown 셀 제목은 일부 인코딩이 깨져 있지만, 코드 내용상 분석 주제는 명확합니다.

### 목적
유저가 **유효 이용권 기간 밖에서 강의를 수강한 흔적이 있는지** 확인

### 룰
- `U-05001 이상`
  - 무료 7일 체험 이후부터는 구독 없이 강의 수강하면 이상
- `U-05000 이하`
  - 무료기간 없이, 구독 없이 강의 수강하면 이상

### 처리 방식
1. `plan_history`에서 첫 구독일 생성
2. `events`에서 `lesson_started`, `lesson_completed`만 추출
3. `cohort`와 merge
4. `user_id`의 숫자 부분을 잘라 `user_num` 생성
5. `free_trial_end = signup_date + 7일`
6. `first_subscribe_date <= event_timestamp` 인지 확인
7. 규칙에 따라 `is_invalid_learning` 판정

### 1차 결과
- 유효 이용권 기간 외 강의 수강 유저 수: `3,141명`
- 모두 `U-05001 이상`
- invalid learning events: `16,443건`

### 실제로 본 내용
이 셀은 “가입 후 7일 무료체험이 있는 구간 유저들이, 무료기간 종료 후에도 구독 없이 학습하고 있지 않은가”를 먼저 단순 룰로 점검합니다.

---

## 4-9. 유효 이용권 기간 외 강의 수강 검증: 구간별 재집계
다음 셀에서는 같은 로직을 `U-05000 이하` / `U-05001 이상`으로 다시 쪼개서 집계합니다.

### 결과
- 유효 이용권 기간 외 강의 수강 유저 수(전체): `3,141명`
- U-05001 이상 유저 수: `3,141명`
- U-05000 이하 유저 수: `0명`

### 실제로 본 내용
1차 룰 기반 판단에서는 이상 수강이 모두 무료체험 도입 이후 유저에게서만 관측된다는 점을 보여줍니다.

---

## 4-10. `payment_total` 기준 유효 이용권 기간 검증 (이벤트 단위)
이후 더 정교한 검증을 위해 `payment_total.csv`를 사용합니다.

### 목적
`U-05000 이하` 유저 중, 결제/구독 유효기간 밖에서 강의를 들은 유저를 계산

### 핵심 아이디어
`payment_total`은 유저 단위 요약이므로, 유효 이용권 기간을 아래처럼 근사합니다.

- 시작일: `first_plan_action_date`
- 종료일: `last_plan_action_date + entitlement_days`

여기서 `entitlement_days`는 플랜명으로부터 유추합니다.
- annual 포함 → `365일`
- monthly 포함 → `30일`

그리고 `cancel_count > 0`이면 종료일을 마지막 플랜 액션 시점까지만 인정합니다.

### 판정 방식
`learning_check`
- 이벤트 시각이 `estimated_valid_start ~ estimated_valid_end` 사이인지 확인
- 구독/결제 정보가 없거나 유효기간 밖이면 invalid

### 결과
`U-05000 이하` 유저 중
- invalid_learning_events: `50,608`
- invalid_learning_users: `2,322`

이벤트 유형 분해:
- `lesson_started`: `25,305건`
- `lesson_completed`: `25,303건`

### 실제로 본 내용
처음의 단순 룰과 달리, `payment_total` 기준으로 보면  
무료체험 이전 유저 구간(`U-05000 이하`)에서도 상당한 비정상 학습 이력이 보인다는 점을 확인합니다.

---

## 4-11. `event_logs_2_clean` + `payment_total` 기준 검증 (세션 단위)
다음 셀은 같은 검증을 세션 단위로 옮깁니다.

### 목적
`U-05000 이하` 유저 중 유효 이용권 기간 외 강의 수강 내역을 session 기준으로 계산

### 처리 방식
1. `event_logs_2_clean` 로드
2. `ordered_events` 안에
   - `lesson_started`
   - `lesson_completed`
   가 포함되면 학습 세션으로 간주
3. `payment_total`로 유효 이용권 구간 계산
4. 세션 시작/종료가 유효기간 내인지 판정

### 결과
- invalid_learning_sessions: `25,299`
- invalid_learning_users: `2,322`

세션 타입 분해:
- `lesson_started 포함 session`: `25,071`
- `lesson_completed 포함 session`: `25,106`

### 실제로 본 내용
이벤트 단위가 아니라 세션 단위로 보더라도 이상 수강 유저 규모는 거의 동일하다는 점을 확인합니다.

---

## 4-12. 전 구간(`U-05000 이하`, `U-05001 이상`) 세션 단위 비교
다음 셀에서는 세션 단위 이상 수강 현황을 두 유저 구간 모두에 대해 계산합니다.

### 결과
- U-05000 이하
  - invalid_learning_sessions: `25,299`
  - invalid_learning_users: `2,322`
  - lesson_started_sessions: `25,071`
  - lesson_completed_sessions: `25,106`

- U-05001 이상
  - invalid_learning_sessions: `9,447`
  - invalid_learning_users: `3,332`
  - lesson_started_sessions: `9,369`
  - lesson_completed_sessions: `9,380`

### 실제로 본 내용
이 시점에서는 무료체험 이후/이전 유저 모두에서 이상 수강 이력이 보이며,  
특히 이전 셀보다 `U-05001 이상` 집계도 같이 드러납니다.

---

## 4-13. 종료일 당일 포함 기준으로 재계산
그 다음 셀에서는 날짜 단위 비교로 조건을 완화합니다.

### 변경점
- `session_date`, `valid_start_date`, `valid_end_date`, `free_trial_end_date`를 모두 날짜 floor 처리
- **유효기간 종료일 당일에 발생한 이벤트도 유효기간 내로 인정**

### 구간별 invalid 룰
- `U-05000 이하`: paid window 밖이면 invalid
- `U-05001 이상`: 무료체험 종료 “다음날부터” paid window 밖이면 invalid
  - 무료체험 종료 당일은 정상으로 봄

### 결과
- U-05000 이하
  - invalid_learning_sessions: `25,172`
  - invalid_learning_users: `2,317`
  - lesson_started_sessions: `24,945`
  - lesson_completed_sessions: `24,979`

- U-05001 이상
  - invalid_learning_sessions: `7,821`
  - invalid_learning_users: `2,244`
  - lesson_started_sessions: `7,752`
  - lesson_completed_sessions: `7,763`

### 실제로 본 내용
엄격한 timestamp 기준이 아니라 날짜 기준으로 완화해도 여전히 이상 수강 규모가 크다는 것을 확인합니다.

---

## 4-14. 이상 수강 유저 아이디 추출
이후 셀에서는 실제 invalid user ID 리스트를 뽑습니다.

### 생성 결과
`invalid_user_ids`
- `user_group`
- `user_id`

### 그룹별 리스트도 생성
`invalid_user_ids_by_group`
- `user_group`
- `user_id_list`

### 최종 유저 수
- U-05000 이하: `2,317명`
- U-05001 이상: `2,244명`

총합:
- `4,561명`

### 실제로 본 내용
이 셀은 단순 집계에서 끝나는 것이 아니라,  
이상 수강 유저를 후속 QA, 필터링, 제외 처리 등에 바로 쓸 수 있도록 실사용 가능한 리스트 형태로 뽑아둔 단계입니다.

---

## 4-15. `lesson_completed` 직후 첫 행동 분포 분석
이후부터는 전혀 다른 분석 블록으로 넘어갑니다.  
이번에는 `event_logs_2_clean`의 `ordered_events`를 사용해 `lesson_completed` 이후 행동 흐름을 봅니다.

### 목적
레슨을 완료한 뒤 유저가 바로 무엇을 하는지 확인

### 처리 방식
1. `ordered_events`를 `'>'` 기준으로 분해해 `event_list` 생성
2. `lesson_completed`가 포함된 세션만 추출
3. `lesson_completed` 이후 이벤트들만 잘라냄
4. 첫 번째 후속 이벤트를 `next_action`으로 저장

### 집계
`next_action_summary`
- `next_action`
- `sessions`
- `users`
- `session_share_pct`

### 전체 결과(상위)
- `session_ended`: `56,544 sessions`, `57.18%`
- `page_viewed`: `19,275 sessions`, `19.49%`
- `quiz_submitted`: `12,088 sessions`, `12.22%`
- `pricing_page_viewed`: `6,506 sessions`, `6.58%`
- `referral_sent`: `1,971 sessions`, `1.99%`
- `chat_started`: `1,515 sessions`, `1.53%`
- `review_submitted`: `507 sessions`, `0.51%`
- `후속 행동 없음`: `451 sessions`, `0.46%`
- `plan_selected`: `23 sessions`, `0.02%`

### 실제로 본 내용
레슨 완료 직후 바로 퀴즈로 가는 세션보다,
세션 종료나 일반 페이지 탐색으로 빠지는 세션이 훨씬 많다는 것을 확인하는 분석입니다.

---

## 4-16. `lesson_completed` 이후 전체 후속 시퀀스 분석
같은 블록에서 첫 행동뿐 아니라 전체 후속 시퀀스를 문자열로 만들고 분포를 봅니다.

### 방식
`post_sequence = ' > '.join(events_after_lesson_completed)`

즉,
- `quiz_submitted > session_ended`
- `pricing_page_viewed > session_ended`
- `page_viewed > session_ended`
같은 식으로 전체 순서를 문자열화합니다.

이 결과는 이후 U-05001 이상 필터링 및 탐색형 묶기 분석의 기반이 됩니다.

---

## 4-17. `U-05001 이상` 유저만 따로 본 후속 행동 분석
다음 셀에서는 동일한 `lesson_completed 이후 행동 분석`을  
`user_num >= 5001` 유저만 대상으로 다시 수행합니다.

### 목적
무료 7일 체험 구조 이후 유저들에게서 레슨 완료 이후 행동 패턴이 어떻게 나타나는지 별도 확인

### 결과(상위)
- `session_ended`: `34,108 sessions`, `55.72%`
- `page_viewed`: `11,181 sessions`, `18.27%`
- `quiz_submitted`: `7,476 sessions`, `12.21%`
- `pricing_page_viewed`: `6,038 sessions`, `9.86%`
- `referral_sent`: `1,044 sessions`, `1.71%`
- `chat_started`: `860 sessions`, `1.40%`
- `후속 행동 없음`: `277 sessions`, `0.45%`
- `review_submitted`: `204 sessions`, `0.33%`
- `plan_selected`: `22 sessions`, `0.04%`

### 실제로 본 내용
전체 유저 분석과 비슷하되,  
무료체험 이후 코호트에서 가격 확인 행동(`pricing_page_viewed`) 비중이 상대적으로 더 부각되는지 확인할 수 있습니다.

---

## 4-18. `page_viewed`를 '탐색형'으로 묶는 후속 행동 분석
다음 셀에서는 `page_viewed`가 여러 번 이어지는 구간을 하나의 행동 범주로 묶습니다.

### 왜 이렇게 했는가
`page_viewed`는 너무 일반적인 이벤트라, 그대로 두면 탐색 패턴이 분산됩니다.  
그래서 연속된 `page_viewed`를 모두 `'탐색형'`으로 collapse합니다.

### 함수
`collapse_exploration_events(event_list)`
- 연속된 `page_viewed` 구간을 한 번의 `'탐색형'`으로 치환

### `U-05001 이상` 기준 첫 행동 결과
- `session_ended`: `34,108 sessions`, `55.72%`
- `탐색형`: `11,181 sessions`, `18.27%`
- `quiz_submitted`: `7,476 sessions`, `12.21%`
- `pricing_page_viewed`: `6,038 sessions`, `9.86%`
- `referral_sent`: `1,044 sessions`, `1.71%`
- `chat_started`: `860 sessions`, `1.40%`
- `후속 행동 없음`: `277 sessions`, `0.45%`
- `review_submitted`: `204 sessions`, `0.33%`
- `plan_selected`: `22 sessions`, `0.04%`

### 실제로 본 내용
이 셀은 “레슨 완료 후 퀴즈로 안 가는 유저들이 무엇을 하는가”를  
보다 해석 가능한 카테고리인 `탐색형`, `가격 확인`, `세션 종료`로 정리하려는 단계입니다.

---

## 4-19. `lesson_completed` 이후 post-sequence Top 5 + 기타 정리
다음 셀에서는 후속 전체 시퀀스를 너무 세분화하지 않고, 상위 5개 패턴과 기타로 묶어 보여줍니다.

### 결과
- `session_ended`: `34,108 sessions`, `55.72%`
- `탐색형 > session_ended`: `10,256 sessions`, `16.76%`
- `기타`: `8,425 sessions`, `13.76%`
- `quiz_submitted > session_ended`: `4,887 sessions`, `7.98%`
- `pricing_page_viewed > session_ended`: `2,148 sessions`, `3.51%`
- `quiz_submitted > 탐색형 > session_ended`: `1,386 sessions`, `2.26%`

### 실제로 본 내용
레슨 완료 이후의 전형적인 후속 경로가 무엇인지 구조적으로 보여주는 분석입니다.  
특히:
- 즉시 종료
- 탐색 후 종료
- 퀴즈 제출 후 종료
- 가격 확인 후 종료

같은 대표 플로우를 정리하려는 목적이 뚜렷합니다.

---

## 4-20. 학습 유저 디바이스 구성 확인
마지막 셀에서는 학습 유저의 디바이스 분포를 확인합니다.

### 처리 방식
1. `events`에서 `lesson_started`, `lesson_completed`를 한 번이라도 한 유저 추출
2. `users[['user_id', 'device_type']]`와 merge
3. 디바이스별 유저 수와 비중 계산

### 결과
- web: `6,324명` (`46.37%`)
- ios: `4,080명` (`29.92%`)
- android: `3,233명` (`23.71%`)

### 실제로 본 내용
이 셀은 앞선 device별 quiz conversion 결과와 연결해서,
학습 유저 모수가 어떤 디바이스에 많이 분포하는지 확인하려는 보조 분석입니다.

---

# 5. 세 노트북을 합쳐서 보면 실제로 분석한 것

아래는 “노트북마다 무엇을 했다”를 연결해서 풀어쓴 내용입니다.

## 5-1. 신규 유저 초기 퍼널을 정의했다
- 가입 후 8일 이내를 초기 관측 구간으로 설정
- `lesson_started -> lesson_completed -> quiz_submitted`를 기본 Activation 퍼널로 둠
- `quiz_submitted`를 사실상 초기 Aha Moment의 핵심 행동으로 사용

## 5-2. 퍼널 중간에 끼는 행동 신호를 세부적으로 쪼갰다
- 온보딩 완료 여부
- 강의 탐색 여부
- 가격 탐색 여부
- 재시청 프록시
- 총 학습 시간
- 디바이스 환경

즉, 단순 병목 위치 확인이 아니라 병목을 설명하는 행동 요인을 찾으려 했다.

## 5-3. 신규 유저를 문제 그룹으로 명시적으로 분류했다
- Low Engagement
- Quiz Drop
- Aha Group

특히 `Quiz Drop`을 핵심 문제 유저로 정의했다.

## 5-4. 이 문제 유저가 실제 사업 지표에서 얼마나 중요한지 검증했다
- 14일 내 전환율
- churn rate
- Week2 / Week4 learning retention
- learning stickiness
- 14일 매출
- ARPU / ARPPU

즉, 초기 퀴즈 제출 여부와 이후 성과가 강하게 연결되는지 보았다.

## 5-5. 서비스 정책/로그 품질 검증도 수행했다
- 유효 이용권 기간 밖 학습 이력 탐지
- 무료체험 이후 무결제 학습 여부 확인
- payment_total을 이용한 유효기간 추정
- session 단위 / event 단위 비교
- invalid user ID 리스트 추출

즉, 퍼널 분석을 하기 전에 데이터 자체가 정상 사용 로그인지도 점검했다.

## 5-6. 레슨 완료 직후 행동 시퀀스까지 분석했다
- 바로 종료하는지
- 탐색형으로 빠지는지
- 가격을 먼저 보는지
- 퀴즈로 바로 가는지
- 후속 경로 top sequence가 무엇인지

즉, `lesson_completed -> quiz_submitted` 병목이 실제 세션 흐름에서 어떻게 나타나는지를 이벤트 순서 수준에서 확인했다.

---

# 6. 파일별 성격 한 줄 정리

## `z_mission2_2_activation_funnel_analysis.ipynb`
초기 Activation 퍼널을 행동 변수별로 분해해서  
**어떤 행동이 lesson 완료와 quiz 제출 전환에 연결되는지 보는 진단 노트북**

## `z_mission3_1_funnel_cohort_problem_definition.ipynb`
신규 유저를 Low Engagement / Quiz Drop / Aha Group으로 나누고  
**지금 해결해야 할 핵심 문제 유저를 데이터로 규정하는 문제정의 노트북**

## `z_playground.ipynb`
초기 quiz 제출 여부에 따른 리텐션/매출 차이를 검증하고,  
추가로 유효 이용권 밖 학습, 레슨 완료 후 행동 시퀀스, 디바이스 구성까지 확인한  
**확장 검증 + QA + 후속 행동 패턴 분석 노트북**

---

# 7. 참고: 노트북에서 실제로 산출한 핵심 수치들

## 초기 8일 코호트
- 전체 코호트: `14,050명`

## Activation Funnel
- Lesson Started: `10,653`
- Lesson Completed: `9,881`
- Quiz Submitted: `2,350`

## 문제 그룹
- Low Engagement: `4,169`
- Quiz Drop: `7,531`
- Aha Group: `2,350`

## 그룹별 전환율 / 이탈률
- Aha Group: 전환율 `41%`, 이탈률 `36%`
- Quiz Drop: 전환율 `26%`, 이탈률 `47%`
- Low Engagement: 전환율 `7%`, 이탈률 `66%`

## Quiz 제출 여부별 Retention
- No Quiz Submitted: Week2 `17.56%`, Week4 `12.91%`
- Quiz Submitted: Week2 `37.83%`, Week4 `30.34%`

## Quiz 제출 여부별 Stickiness
- No Quiz Submitted: `12.51%`
- Quiz Submitted: `17.67%`

## Quiz 제출 여부별 Revenue
- No Quiz Submitted: 14일 전환율 `19.15%`, ARPU `11,147.10`
- Quiz Submitted: 14일 전환율 `40.85%`, ARPU `23,637.66`

## lesson_completed 직후 첫 행동(전체)
- session_ended: `57.18%`
- page_viewed: `19.49%`
- quiz_submitted: `12.22%`
- pricing_page_viewed: `6.58%`

## lesson_completed 직후 첫 행동(U-05001 이상)
- session_ended: `55.72%`
- 탐색형/page_viewed: `18.27%`
- quiz_submitted: `12.21%`
- pricing_page_viewed: `9.86%`

---

이 README는 업로드된 노트북 파일 내용을 기준으로 작성했으며,  
각 노트북에서 **실제로 수행한 분석 흐름과 계산 기준**을 중심으로 정리했습니다.

# 0. 함께 사용된 기준 문서

## `mission0_Startie_service_specification.md`

이 문서는 분석의 비즈니스 기준점 역할을 한다. Startie의 핵심 가치가 단순 강의 소비가 아니라 **강의 → 실무형 퀴즈 → 인증서**로 이어지는 구조이며, 특히 퀴즈가 **Aha Moment가 발생하는 핵심 구간**으로 정의되어 있다. 또한 7일 무료체험 모델의 의도 자체가 “7일 내 퀴즈 성공 경험 유도”라는 점이 명시되어 있어, 이후 모든 노트북에서 왜 `quiz_submitted`가 핵심 지표로 반복적으로 다뤄지는지의 기준이 된다. 

---

# 1. `acquisition_analysis.ipynb`

이 노트북은 Startie의 **유입 구조**를 보는 노트북이다. 분석 대상은 `users_clean.csv`이며, 핵심 컬럼은 `signup_date`, `acquisition_source`, `device_type`, `campaign_id`, `signup_method`다.

## 분석한 항목

### 1) 전체 유저 규모와 분석 구간 분리

* 전체 유저를 `2025-01-06 이전`과 `이후`로 나눠서 봤다.
* 전체 19,050명 중

  * `before_2025-01-06`: 5,000명
  * `on_after_2025-01-06`: 14,050명
* 비중으로는

  * 이전 26.25%
  * 이후 73.75%

즉, 이후 미션에서 쓰는 핵심 분석 모집단은 **이벤트 관측 가능 신규 가입자 14,050명**이다.

### 2) 전체 acquisition_source 분포

유입 채널별 전체 가입자 수와 비중을 집계했다.

* google_ads: 3,816명, 20.03%
* organic: 3,801명, 19.95%
* youtube: 3,378명, 17.73%
* content_marketing: 2,746명, 14.41%
* meta_ads: 2,320명, 12.18%
* referral: 1,517명, 7.96%
* instagram_influencer: 1,472명, 7.73%

즉, 절대 규모 기준으로는 `google_ads`와 `organic`이 거의 비슷한 수준의 최상위 채널이다.

### 3) 기준일 전후 acquisition_source 비교

`2025-01-06` 이전과 이후에 채널 구성이 크게 변했는지 확인했다.

#### 이전(5,000명 기준)

* organic 1,030명, 20.60%
* google_ads 969명, 19.38%
* youtube 887명, 17.74%
* content_marketing 747명, 14.94%
* meta_ads 569명, 11.38%
* instagram_influencer 405명, 8.10%
* referral 393명, 7.86%

#### 이후(14,050명 기준)

* google_ads 2,847명, 20.26%
* organic 2,771명, 19.72%
* youtube 2,491명, 17.73%
* content_marketing 1,999명, 14.23%
* meta_ads 1,751명, 12.46%
* referral 1,124명, 8.00%
* instagram_influencer 1,067명, 7.59%

즉, 유입 채널 믹스는 크게 뒤집히지 않았고, 이후 구간에서도 광고·오가닉·유튜브 중심 구조가 유지된다.

### 4) signup_method 분포

가입 방식의 전체 분포도 집계했다.

* kakao: 6,643명, 34.87%
* email: 4,829명, 25.35%
* google: 4,794명, 25.17%
* naver: 2,784명, 14.61%

즉, 가입 방식은 `kakao`가 가장 크고, email과 google이 비슷한 2군이다.

### 5) 기준일 전후 signup_method 비교

#### 이전

* kakao 1,720명, 34.40%
* email 1,285명, 25.70%
* google 1,272명, 25.44%
* naver 723명, 14.46%

#### 이후

* kakao 4,923명, 35.04%
* email 3,544명, 25.22%
* google 3,522명, 25.07%
* naver 2,061명, 14.67%

즉, signup_method도 시기 전후에 구조가 거의 유지된다.

### 6) acquisition_source × signup_method 조합 분석

채널과 가입 방식의 조합을 교차집계했다. 상위 조합은 다음과 같다.

* google_ads × kakao: 1,336
* organic × kakao: 1,322
* youtube × kakao: 1,167
* content_marketing × kakao: 1,000
* google_ads × google: 998
* organic × email: 973
* organic × google: 968
* google_ads × email: 937
* youtube × google: 860
* youtube × email: 822
* meta_ads × kakao: 822

즉, Startie는 특정 채널이 특정 가입 방식 하나에 과도하게 종속된 구조라기보다, `kakao`가 전반적으로 강한 기본 축으로 깔려 있다.

---

# 2. `mission1_core_service_analysis.ipynb`

이 노트북은 Startie의 **핵심 서비스 사용 구조와 Aha Moment 후보 정의**를 위한 노트북이다.
핵심 목적은 다음 2가지다.

1. 고객 행동 데이터만으로 Aha Moment를 정의
2. Activation / Retention / Conversion KPI 정의

## 분석한 항목

### 1) 신규 유저 코호트 정의

* 분석 모집단은 `2025-01-06 이후 가입한 신규 유저 14,050명`
* 각 유저에 대해

  * `signup_date`
  * `acquisition_source`
  * `device_type`
  * `signup_method`
  * `current_plan`
  * `initial_window_end`
  * `conversion_window_end`
    를 붙였다.

즉, 가입 후 **초기 행동 윈도우(8일)**와 **전환 윈도우(14일)**를 따로 정의해 KPI를 계산하는 구조다.

### 2) 초기 8일 내 행동 후보 생성

가입 후 8일 내 로그를 기준으로 유저별 행동 횟수를 집계했다.
주요 후보 행동:

* onboarding_completed
* onboarding_step_completed
* lesson_completed
* quiz_submitted

그리고 다음과 같은 Aha 후보 플래그를 만들었다.

* `aha_onboarding_completed`
* `aha_onboarding_step3`
* `aha_lesson_only`
* `aha_quiz_only`
* `aha_lesson_quiz`
* `aha_course_completed`
* `aha_certificate`

### 3) 전환/리텐션용 KPI 베이스 생성

각 유저에 대해 다음을 붙였다.

* `first_subscribe_date`
* `first_payment_date`
* `conversion_14d`
* `week2`
* `week4`

즉,

* Conversion은 가입 후 14일 내 첫 구독/결제 발생 여부
* Week2는 가입 후 8~14일 사이 재방문
* Week4는 가입 후 22~28일 사이 재방문
  으로 잡았다.

### 4) Aha 후보별 성과 비교

각 후보 행동이 전환과 리텐션 uplift를 얼마나 만드는지 비교했다.

#### 후보별 결과

* Quiz Submitted ≥ 1

  * 유저 수 2,350
  * 전체 대비 16.73%
  * 14일 전환율 40.94%
  * Week2 리텐션 47.02%
  * Week4 리텐션 36.51%

* Lesson Completed ≥ 1 AND Quiz Submitted ≥ 1

  * 유저 수 2,350
  * 전체 대비 16.73%
  * 14일 전환율 40.94%
  * Week2 리텐션 47.02%
  * Week4 리텐션 36.51%

* Lesson Completed ≥ 1

  * 유저 수 9,881
  * 전체 대비 70.33%
  * 14일 전환율 29.70%
  * Week2 리텐션 37.15%
  * Week4 리텐션 28.20%

* Onboarding Completed ≥ 1

  * 유저 수 7,912
  * 전체 대비 56.31%
  * 14일 전환율 26.66%
  * Week2 리텐션 32.00%
  * Week4 리텐션 24.37%

* Onboarding Step Completed ≥ 3

  * 유저 수 7,913
  * 전체 대비 56.32%
  * 14일 전환율 26.65%
  * Week2 리텐션 32.00%
  * Week4 리텐션 24.36%

* Course Completed ≥ 1

  * 유저 수 0

* Certificate Downloaded ≥ 1

  * 유저 수 0

### 5) Aha Moment 최종 정의

비교 결과, `Lesson Completed + Quiz Submitted`가 가장 강한 전환/리텐션 예측력을 보여 최종 Aha Moment로 채택됐다.

### 6) 최종 KPI 요약

* new_users: 14,050
* aha_users: 2,350
* activation_rate_pct: 16.73
* conversion_14d_pct_among_aha_users: 40.94
* retention_week2_pct_among_aha_users: 47.02
* retention_week4_pct_among_aha_users: 36.51

### 7) KPI 정의 테이블 정리

이 노트북에서 운영용 정의도 확정했다.

* Activation: 가입 후 8일 이내 `lesson_completed >= 1 AND quiz_submitted >= 1`
* Retention (Week2): Aha 경험 유저가 8~14일 사이 `session_started`
* Retention (Week4): Aha 경험 유저가 22~28일 사이 `session_started`
* Conversion: 가입 후 14일 내 첫 subscribe 또는 completed payment

---

# 3. `mission2_aarrr_framework.ipynb`

이 노트북은 Startie의 **AARRR KPI 전체 프레임워크**를 계산하는 노트북이다.

## 분석한 항목

### 1) 분석 모집단 구분

* 전체 가입자: 19,050
* 이벤트 로그 관측 가능 가입자: 14,050

즉, Acquisition/Revenue와 Event-based KPI의 분모가 다를 수 있다는 점을 분리해서 관리했다.

### 2) Acquisition 지표

산출한 지표:

* signup_users_all = 19,050
* observable_signup_users = 14,050
* early_engagement_rate = 0.758221
* aha_reach_rate = 0.167260

즉,

* Early Engagement Rate = 75.82%
* Aha Reach Rate = 16.73%

### 3) 월별 가입 성장률

월별 가입자 수와 전월 대비 성장률을 계산했다.

* 2024-03: 203
* 2024-04: 252, +24.14%
* 2024-05: 316, +25.40%
* 2024-06: 335, +6.01%
* 2024-07: 434, +29.55%
* 2024-08: 471, +8.53%
* 2024-09: 533, +13.16%
* 2024-10: 674, +26.45%
* 2024-11: 765, +13.50%
* 2024-12: 855, +11.76%
* 2025-01: 1,687, +97.31%
* 2025-02: 2,214, +31.24%
* 2025-03: 3,124, +41.10%
* 2025-04: 3,647, +16.74%
* 2025-05: 3,540, -2.93%

즉, 2025년 초부터 성장세가 크게 붙었고, 3월이 특히 강한 확장 구간이다.

### 4) Activation Funnel

* Observable Cohort: 14,050 (100%)
* Lesson Started: 10,653 (75.82%)
* Lesson Completed: 9,881 (70.33%)
* Quiz Submitted: 2,350 (16.73%)
* Aha Moment: 2,350 (16.73%)

직전 단계 전환율:

* Signup → Lesson Started: 75.82%
* Lesson Started → Lesson Completed: 92.75%
* Lesson Completed → Quiz Submitted: 23.78%
* Quiz Submitted → Aha: 100%

즉, 퍼널 병목은 매우 명확하게 `Lesson Completed → Quiz Submitted`다.

### 5) Retention 지표

* latest_learning_date: 2025-05-20
* l_dau: 930
* l_mau: 6,769
* learning_stickiness: 0.137391
* week2_active_users: 2,943
* week4_active_users: 2,223

즉,

* Learning Stickiness = 13.74%
* Week2 active users = 2,943
* Week4 active users = 2,223

### 6) 월별 Learning Stickiness

* 2025-01: 28.53%
* 2025-02: 12.27%
* 2025-03: 12.49%
* 2025-04: 13.51%
* 2025-05: 13.68%

1월은 표본이 작아 높게 나오고, 실질적으로는 2월 이후 12~14%대에서 정체된 구조다.

### 7) Revenue 지표

* paid_users: 5,519
* paid_users_from_aha: 1,039
* overall_conversion_rate: 0.289711
* activated_to_paid_conversion_rate: 0.442128

즉,

* 전체 전환율 28.97%
* Aha 유저 중 유료 전환율 44.21%

### 8) Referral 지표

* referrer_users: 1,025
* paid_referrer_users: 1,024
* referrer_rate: 0.053806
* paid_user_referral_rate: 0.185541

즉,

* 전체 추천율 5.38%
* 유료 유저 추천율 18.55%

### 9) 최종 KPI 테이블 정리

AARRR 단계별 KPI를 한 표로 재정리했다.
포함된 항목:

* Acquisition: Signup Users, Signup Growth Rate, Early Engagement Rate, Aha Reach Rate
* Activation: Activation Rate, Lesson Completion Rate, Quiz Reach Rate
* Retention: Learning Stickiness, Week2 Learning Retention, Week4 Learning Retention
* Revenue: Overall Conversion Rate, Activated to Paid Conversion Rate
* Referral: Referrer Rate, Paid User Referral Rate

---

# 4. `mission3_1_1_activation_funnel_time_analysis.ipynb`

이 노트북은 **시간 관점에서 Activation 병목**을 보는 노트북이다.
핵심 질문은 `lesson_completed` 이후 사용자가 왜 `quiz_submitted`까지 도달하지 못하는가이다.

## 분석한 항목

### 1) 이벤트 로우데이터 규모 확인

* 전체 이벤트 수: 1,048,575

### 2) 핵심 이벤트 집합 정리

* lesson_started 유저 수: 13,637
* lesson_completed 유저 수: 13,105
* quiz_submitted 유저 수: 5,542
* lesson_completed 이벤트 수: 99,654
* quiz_submitted 이벤트 수: 12,268

즉, 전체 데이터 기준으로 lesson_completed 자체는 꽤 많이 발생하지만, 그 다음 퀴즈 연결은 훨씬 제한적이다.

### 3) lesson_completed와 가장 가까운 후속 quiz_submitted 매칭

한 사용자 내에서 각 `lesson_completed`를 가장 가까운 뒤의 `quiz_submitted`와 비중복 매칭했다.

* 매칭된 quiz 수: 12,268

이 과정을 통해 `time_to_quiz_min` 파생변수를 만들었다.

### 4) Immediate Conversion 분포

구간:

* 0~5분
* 5~10분
* 10~30분
* 30분 초과

#### 이벤트 기준

* 0~5분: 12,266 / 99,654 = 12.31%
* 5~10분: 0
* 10~30분: 0
* 30분 초과: 2

#### 사용자 기준

* 0~5분: 5,542 / 13,105 = 42.29%
* 5~10분: 0
* 10~30분: 0
* 30분 초과: 2 / 13,105 = 0.02%

#### 보조 지표

* lesson_started_users: 13,637
* lesson_completed_users: 13,105
* quiz_within_30m_users: 5,542
* 30분 이내 quiz / lesson_started 유저 비율: 40.64%
* 30분 이내 quiz / lesson_completed 유저 비율: 42.29%

즉, 퀴즈 전환은 사실상 **lesson 완료 직후 5분 내**에만 발생한다.

### 5) Delayed Conversion 분포

30분 내 전환하지 않은 lesson_completed에 대해, 이후 돌아와서 퀴즈를 하는지를 봤다.

#### 이벤트 기준

* 1시간 이내: 0 / 87,388 = 0.0%
* 24시간 이내: 0
* 3일 이내: 0
* 7일 이내: 1

#### 사용자 기준

* 1시간 이내: 0 / 12,731 = 0.00%
* 24시간 이내: 0
* 3일 이내: 0
* 7일 이내: 1 / 12,731 = 0.01%

#### Immediate vs Delayed 비교

* Immediate (30분 이내): 12,266 / 99,654 = 12.31%
* Delayed (30분 초과~7일): 1 / 99,654 ≈ 0.00%

즉, 한번 놓친 유저가 나중에 돌아와 퀴즈를 푸는 구조는 거의 없다고 봐야 한다.

### 6) lesson_completed 이후 다음 행동

#### 상위 20개 next action

* session_ended: 57,057, 57.26%
* page_viewed: 19,480, 19.55%
* quiz_submitted: 12,227, 12.27%
* pricing_page_viewed: 6,590, 6.61%
* referral_sent: 1,986, 1.99%
* chat_started: 1,520, 1.53%
* review_submitted: 505, 0.51%
* session_started: 113, 0.11%
* lesson_completed: 75, 0.08%
* lesson_started: 35, 0.04%
* course_detail_viewed: 32, 0.03%
* course_searched: 13
* course_wishlisted: 12
* onboarding_step_completed: 6
* checkout_started: 1
* plan_selected: 1
* 후속 행동 없음(24시간 기준): 1

#### 그룹 요약

* 기타 이벤트: 61.50%
* page_viewed: 19.55%
* quiz_submitted: 12.27%
* pricing_page_viewed: 6.61%
* lesson_started: 0.04%
* course_detail_viewed: 0.03%
* 후속 행동 없음: 사실상 0%

즉, lesson 완료 직후 퀴즈로 직행하는 경우보다 다른 행동으로 흩어지는 경우가 훨씬 많다.

### 7) 가설별 근거표 정리

노트북 안에서 5개 가설을 정리했다.

* 가설 1: 즉시 CTA 부재
* 가설 2: quiz가 다음 단계로 인지되지 않음
* 가설 3: 즉시 행동하지 않으면 다시 돌아오지 않음
* 가설 4: lesson 종료 시점 경험 단절
* 가설 5: quiz 가치 인식 부족

각각에 대해

* 30분 이내 전환율
* next action 분포
* Immediate vs Delayed 비교
* quiz 선택 비중 vs 다른 행동 비중
  을 근거로 붙였다.

### 8) 최종 결론

이 노트북의 결론은 아주 명확하다.

* 사용자는 lesson 완료 직후 바로 quiz로 넘어가지 않는다.
* 바로 넘어가지 않으면 나중에 다시 돌아오지도 않는다.
* Activation 문제는 `lesson_completed 이후 quiz가 즉시 다음 행동으로 연결되지 않고, 다른 행동으로 분산되거나 종료되어 버리는 구조적 병목`이다.

---

# 5. `mission3_1_2_activation_funnel_sequence_analysis.ipynb`

이 노트북은 **세션 시퀀스 관점에서 lesson_completed 이후 흐름**을 보는 노트북이다. 시간 분석보다 더 직접적으로, 사용자가 세션 안에서 어떤 경로로 움직였는지를 본다.

## 분석한 항목

### 1) 세션 단위 데이터 구성

* 전체 세션 수: 120,313
* 고유 유저 수: 13,296

세션별로 다음이 정리되어 있다.

* session_start / session_end
* event_count
* unique_event_count
* first_event / last_event
* first_page / last_page
* first_course_id / last_course_id
* first_lesson_id / last_lesson_id
* ordered_events
* session_duration_min

### 2) lesson_completed 포함 세션 추출

* lesson_completed 포함 세션 수: 61,210
* lesson_completed 포함 유저 수: 10,334

### 3) lesson_completed 이후 next_action 추출

각 세션에서 lesson_completed 다음 첫 행동을 뽑아 `next_action`으로 정의했다.
또, lesson_completed 이후의 전체 나열을 `post_sequence`로 만들었다.

### 4) lesson_completed 직후 첫 행동 분포

* session_ended: 34,108세션 / 8,495명 / 55.72%
* 탐색형: 11,181세션 / 4,382명 / 18.27%
* quiz_submitted: 7,476세션 / 3,939명 / 12.21%
* pricing_page_viewed: 6,038세션 / 4,475명 / 9.86%
* referral_sent: 1,044세션 / 785명 / 1.71%
* chat_started: 860세션 / 761명 / 1.40%
* 후속 행동 없음: 277세션 / 271명 / 0.45%
* review_submitted: 204세션 / 186명 / 0.33%
* plan_selected: 22세션 / 22명 / 0.04%

즉, lesson 완료 직후 기본값은 퀴즈가 아니라 **세션 종료**다.

### 5) lesson_completed 이후 전체 후속 시퀀스 분포

상위 시퀀스:

* session_ended: 34,108 / 8,495 / 55.72%
* 탐색형 > session_ended: 10,256 / 4,264 / 16.76%
* quiz_submitted > session_ended: 4,887 / 2,981 / 7.98%
* pricing_page_viewed > session_ended: 2,148 / 1,908 / 3.51%
* quiz_submitted > 탐색형 > session_ended: 1,386 / 1,041 / 2.26%
* pricing_page_viewed > plan_selected > session_ended: 1,158 / 1,092 / 1.89%
* pricing_page_viewed > plan_selected > checkout_started ... : 1,041 / 982 / 1.70%
* referral_sent > session_ended: 977 / 749 / 1.60%
* chat_started > session_ended: 852 / 754 / 1.39%
* pricing_page_viewed > 탐색형 > session_ended: 738 / 706 / 1.21%
* 기타 다수

즉, 퀴즈로 가는 긍정 시퀀스보다 `끝남`, `탐색 후 끝남`, `가격 확인 후 끝남` 시퀀스가 훨씬 지배적이다.

### 6) 상위 5개 시퀀스 + 기타 재구성

* session_ended: 55.72%
* 탐색형 > session_ended: 16.76%
* 기타: 13.76%
* quiz_submitted > session_ended: 7.98%
* pricing_page_viewed > session_ended: 3.51%
* quiz_submitted > 탐색형 > session_ended: 2.26%

### 7) lesson_completed 이후 후속 이벤트 빈도

* session_ended: 60,725 occurrences, 10,312 users
* 탐색형: 14,396 occurrences, 5,388 users
* quiz_submitted: 7,476 occurrences, 3,939 users
* pricing_page_viewed: 6,754 occurrences, 4,838 users
* plan_selected: 3,389 occurrences, 2,842 users
* referral_sent: 1,673
* chat_started: 1,647
* checkout_started: 1,620
* review_submitted: 382

즉, 가격 탐색 이후 plan_selected, checkout_started까지 가는 흐름은 일부 존재하지만, lesson 직후의 핵심 분기점에서는 퀴즈가 압도적이지 않다.

---

# 6. `mission3_2_1_activation_action_cohort_analysis.ipynb`

이 노트북은 **행동 코호트별 퀴즈 전환율**을 분석하는 노트북이다.

## 분석한 항목

### 1) 세션 데이터 구성

* cohort users: 14,050
* session rows: 121,067

세션마다 ordered_events, session_duration_min 등이 붙어 있다.

### 2) 유저 플래그 생성

유저 단위로 다음 플래그를 만들었다.

* onboarding_started
* onboarding_completed
* lesson_started
* lesson_completed
* quiz_submitted
* exploration_heavy
* pricing_intent
* lesson_completed_session_count
* repeat_learning

즉, 사용자를 “어떤 행동을 했는지” 기준으로 코호트화했다.

### 3) 코호트별 퀴즈 전환율 비교

* Repeat Learning

  * users 7,739
  * quiz_users 3,613
  * quiz_conversion_rate 46.69%

* Lesson Completed

  * users 10,334
  * quiz_users 3,948
  * quiz_conversion_rate 38.20%

* Pricing Intent

  * users 7,751
  * quiz_users 2,858
  * quiz_conversion_rate 36.87%

* Lesson Started

  * users 10,870
  * quiz_users 3,949
  * quiz_conversion_rate 36.33%

* Onboarding Completed

  * users 7,848
  * quiz_users 2,638
  * quiz_conversion_rate 33.61%

* Exploration Heavy

  * users 12,233
  * quiz_users 3,918
  * quiz_conversion_rate 32.03%

* Onboarding Started

  * users 11,866
  * quiz_users 3,620
  * quiz_conversion_rate 30.51%

### 4) 핵심 해석 포인트

* 가장 높은 전환율은 `Repeat Learning`이다.
* 온보딩 관련 코호트는 퀴즈 전환력 자체가 그렇게 높지 않다.
* lesson 관련 행동을 많이 한 유저, 반복 학습한 유저일수록 퀴즈 전환율이 높다.

즉, Activation을 올리려면 온보딩이 아니라 **학습 반복성/학습 깊이**를 건드리는 게 더 중요하다는 힌트가 나온다.

---

# 7. `mission3_2_2_quiz_drop_time_cohort_analysis.ipynb`

이 노트북은 **Quiz Drop 유저를 시간 코호트와 성과 관점에서 분석**하는 노트북이다.

## 분석한 항목

### 1) 8일 내 그룹 분류

유저를 3그룹으로 나눴다.

* Quiz Drop: 7,531
* Low Engagement: 4,169
* Aha Group: 2,350

비중:

* Quiz Drop 54%
* Low Engagement 30%
* Aha Group 17%

즉, 가장 큰 집단은 명확히 `Quiz Drop`이다.

### 2) 가입 주차별 Quiz Drop 추이

주차별로 total_users, quiz_drop_users, aha_users, quiz_drop_rate, aha_rate를 계산했다.

대체로 대부분의 주차에서

* Quiz Drop Rate는 0.54~0.60 수준
* Aha Rate는 0.16~0.20 수준

예시:

* 2025-03-04/2025-03-10: total 665, quiz_drop 399, aha 114, quiz_drop_rate 0.60, aha_rate 0.17
* 2025-04-22/2025-04-28: total 927, quiz_drop 546, aha 157, quiz_drop_rate 0.59, aha_rate 0.17
* 2025-05-06/2025-05-12: total 951, quiz_drop 570, aha 163, quiz_drop_rate 0.60, aha_rate 0.17

즉, Quiz Drop은 특정 주간의 이상치가 아니라 **지속적 구조 문제**다.

### 3) 가입 월별 Quiz Drop 추이

* 2025-01: total 1,525 / quiz_drop 874 / aha 285 / quiz_drop_rate 0.57 / aha_rate 0.19
* 2025-02: 2,214 / 1,248 / 402 / 0.56 / 0.18
* 2025-03: 3,124 / 1,811 / 569 / 0.58 / 0.18
* 2025-04: 3,647 / 2,113 / 659 / 0.58 / 0.18
* 2025-05: 3,540 / 1,485 / 435 / 0.42 / 0.12

5월은 관측 기간 이슈가 섞일 수 있지만, 1~4월은 계속 56~58% 수준이다.

### 4) 그룹별 14일 전환율/이탈률

* Aha Group

  * users 2,350
  * converted_users 962
  * conversion_rate_14d 0.41
  * churn_rate 1.00

* Low Engagement

  * users 4,169
  * converted_users 271
  * conversion_rate_14d 0.07
  * churn_rate 1.00

* Quiz Drop

  * users 7,531
  * converted_users 1,973
  * conversion_rate_14d 0.26
  * churn_rate 1.00

즉,

* Aha는 41%
* Quiz Drop은 26%
* Low Engagement는 7%

Quiz Drop은 완전 무관심 집단은 아니고, 이미 일정 수준 가치 경험을 했지만 핵심 경험까지는 못 간 집단이다.

### 5) Quiz Drop의 주차별 전환율

주차별 Quiz Drop conversion_rate_14d를 따로 봤다.
대체로 0.23~0.28 수준에서 움직이고,
일부 주차는 0.32, 0.36까지도 간다.

즉, Quiz Drop은 그냥 죽은 집단이 아니라 **전환 잠재력이 남아 있는 대형 손실 집단**이다.

### 6) 유입 채널별 Quiz Drop 비율

전체 기준:

* youtube 2,491명 중 1,430 Quiz Drop, 0.57
* content_marketing 1,999명 중 1,133 Quiz Drop, 0.57
* google_ads 2,847명 중 1,585 Quiz Drop, 0.56
* organic 2,771명 중 1,534 Quiz Drop, 0.55
* referral 1,124명 중 617 Quiz Drop, 0.55
* instagram_influencer 1,067명 중 545 Quiz Drop, 0.51
* meta_ads 1,751명 중 687 Quiz Drop, 0.39

즉, 채널별 차이는 있지만 Quiz Drop 문제는 거의 전 채널에 걸쳐 있다.

---

# 8. `mission3_2_3_quiz_drop_action_cohort_analysis.ipynb`

이 노트북은 `lesson_completed = TRUE`라는 같은 출발선에서 **누가 quiz까지 가고, 누가 drop되는지**를 행동 코호트별로 비교하는 노트북이다.

## 분석한 항목

### 1) 분석 대상 고정

* 가입 후 8일 내 `lesson_completed >= 1` 유저만 남겼다.
* 분석 테이블 크기: 9,881명 × 32개 지표

### 2) 구매 의도 기반 코호트

`pricing_page_viewed` 여부로 나눴다.

* Non Price Viewer

  * users 3,421
  * quiz_users 676
  * avg_learning_time 22.41
  * pricing_view_rate 0.00
  * quiz_conversion_rate 0.20
  * quiz_non_conversion_rate 0.80

* Price Viewer

  * users 6,460
  * quiz_users 1,674
  * avg_learning_time 33.84
  * pricing_view_rate 1.00
  * quiz_conversion_rate 0.26
  * quiz_non_conversion_rate 0.74

즉, 가격을 본 유저가 오히려 평균적으로 더 오래 학습하고 퀴즈 전환율도 약간 높다.
하지만 여전히 74%는 퀴즈를 안 한다.

### 3) 학습 깊이 기반 코호트

* Shallow (1)

  * users 4,279
  * quiz_users 565
  * avg_learning_time 13.63
  * pricing_view_rate 0.51
  * quiz_conversion_rate 0.13
  * quiz_non_conversion_rate 0.87

* Mid (2-3)

  * users 4,660
  * quiz_users 1,326
  * avg_learning_time 36.35
  * pricing_view_rate 0.73
  * quiz_conversion_rate 0.28
  * quiz_non_conversion_rate 0.72

* Deep (4+)

  * users 942
  * quiz_users 459
  * avg_learning_time 71.68
  * pricing_view_rate 0.91
  * quiz_conversion_rate 0.49
  * quiz_non_conversion_rate 0.51

이 노트북에서 가장 중요한 표 중 하나다.
학습 깊이가 깊어질수록 퀴즈 전환율이 거의 선형적으로 올라간다.

### 4) 속도(speed) 기반 코호트

* Fast (Day 0)

  * users 8,753
  * quiz_users 2,122
  * avg_learning_time 31.02
  * pricing_view_rate 0.65
  * quiz_conversion_rate 0.24

* Mid (1-3d)

  * users 784
  * quiz_users 178
  * avg_learning_time 24.02
  * pricing_view_rate 0.63
  * quiz_conversion_rate 0.23

* Slow (4d+)

  * users 344
  * quiz_users 50
  * avg_learning_time 14.19
  * pricing_view_rate 0.82
  * quiz_conversion_rate 0.15

즉, 느리게 들어오는 유저일수록 퀴즈 전환율이 더 낮다.

### 5) 재시청(rewatch) 여부 코호트

* No Rewatch

  * users 6,088
  * quiz_users 1,437
  * avg_learning_time 24.51
  * pricing_view_rate 0.60
  * quiz_conversion_rate 0.24

* Rewatch

  * users 3,793
  * quiz_users 913
  * avg_learning_time 38.49
  * pricing_view_rate 0.74
  * quiz_conversion_rate 0.24

즉, 재시청 여부 그 자체는 퀴즈 전환율을 거의 나누지 못한다.
차이를 만드는 건 재시청 여부보다 **학습 깊이/난이도 문제**에 더 가깝다.

### 6) acquisition_source별 퀴즈 전환율

* meta_ads

  * users 812
  * quiz_users 125
  * avg_learning_time 19.99
  * pricing_view_rate 0.46
  * quiz_conversion_rate 0.15

* google_ads

  * 1,964 / 379 / 27.03 / 0.60 / 0.19

* instagram_influencer

  * 679 / 134 / 25.89 / 0.63 / 0.20

* content_marketing

  * 1,457 / 324 / 29.58 / 0.68 / 0.22

* youtube

  * 1,926 / 496 / 31.76 / 0.69 / 0.26

* organic

  * 2,137 / 603 / 32.79 / 0.70 / 0.28

* referral

  * 906 / 289 / 37.53 / 0.73 / 0.32

즉, referral과 organic이 강하고, meta_ads가 가장 약하다.

### 7) device_type별 퀴즈 전환율

* android

  * users 2,273
  * quiz_users 434
  * avg_learning_time 26.12
  * pricing_view_rate 0.62
  * quiz_conversion_rate 0.19

* ios

  * users 2,960
  * quiz_users 693
  * avg_learning_time 29.71
  * pricing_view_rate 0.63
  * quiz_conversion_rate 0.23

* web

  * users 4,648
  * quiz_users 1,223
  * avg_learning_time 31.83
  * pricing_view_rate 0.69
  * quiz_conversion_rate 0.26

즉, 디바이스별로는 web > iOS > Android 순으로 퀴즈 전환이 높다.

### 8) 비교용 요약 매트릭스

마지막에 각 차원별 퀴즈 전환율만 모아서 요약했다.
대표값:

* Price Viewer 0.26 / Non Price Viewer 0.20
* Shallow 0.13 / Mid 0.28 / Deep 0.49
* Fast 0.24 / Mid 0.23 / Slow 0.15
* Rewatch 0.24 / No Rewatch 0.24
* android 0.19 / ios 0.23 / web 0.26

---

# 9. `mission4_1_customer_jouney_map_analysis.ipynb`

이 노트북은 **Purchase Hesitator**를 중심으로 고객 여정을 세그먼트화한 노트북이다.

## 분석한 항목

### 1) Purchase Hesitator 정의

가입 후 8일 내 이벤트 기준으로, 다음 조건을 만족하는 유저를 타깃으로 고정했다.

* lesson_completed 있음
* pricing_page_viewed 있음
* quiz_submitted 없음

결과:

* cohort_users = 14,050
* purchase_hesitator_users = 4,786

즉, 전체 신규 유저의 약 34%가 “구매 의사는 보이는데 퀴즈 없이 멈춘” 집단이다.

### 2) 유저 단위 행동 지표 생성

각 Purchase Hesitator에 대해

* 이벤트별 count
* 첫 발생 시점
* lesson_started / lesson_completed 횟수
* page_viewed 횟수
* price_intent
* checkout_started_cnt
* plan_selected_cnt
* course_search / course_detail / wishlist
* session_started_cnt / session_ended_cnt
  등을 붙였다.

이후 이들을 가설별 segment로 잘라봤다.

### 3) Confidence Gap 세그먼트

* users 1,145
* share 0.24

즉, Purchase Hesitator 중 24%는 재시청은 많지 않지만 충분한 학습 시간은 있었고, 그럼에도 퀴즈를 안 한 집단으로 잡힌다.
해석상 “이해는 했지만 풀 자신이 없다”에 가까운 집단이다.

### 4) Cognitive Overload 세그먼트

* users 1,331
* share 0.28

즉, Purchase Hesitator 중 28%는 재시청과 긴 학습 시간을 보이며, 난이도/설명 구조 때문에 퀴즈로 못 넘어간 집단으로 본다.

### 5) Premature Purchase Evaluation 세그먼트

* users 4,372
* share 0.91

즉, Purchase Hesitator의 91%가량이 **학습 검증보다 가격 판단을 먼저 하는 패턴**을 보였다.
이 노트북에서 가장 강한 구조적 발견이다.

### 6) Low Engagement 세그먼트

* users 2,156
* share 0.45

즉, lesson 완료는 했지만 학습 깊이가 얕고, 빠르게 구매 판단으로 넘어가거나 금방 멈춘 집단이다.

### 7) UX Friction 세그먼트

* users 133
* share 0.03

즉, 아주 작지만, 후속 행동 자체가 거의 없는 전형적인 UX 마찰 구간도 따로 식별했다.

### 8) 전체 여정 유형 요약

* Premature Purchase Evaluation: 4,372명, 91%
* Low Engagement: 2,156명, 45%
* Cognitive Overload: 1,331명, 28%
* Confidence Gap: 1,145명, 24%
* UX Friction: 133명, 3%

이 수치는 상호배타 집단이 아니라 가설별 태그 성격이다.
즉, 한 유저가 여러 특성을 동시에 가질 수 있다.

핵심은 이 노트북이 `Quiz Drop`을 더 쪼개서,
그 안에서도 특히 **“가격을 확인했지만 확신이 없어서 못 가는 집단”**을 큰 문제로 본다는 점이다.

---

# 10. 노트북 전체를 파일명 기준으로 다시 한 줄씩만 정리하면

이건 요약이 아니라, **각 파일이 맡은 분석 역할**을 구분해주는 메모다.

* `acquisition_analysis.ipynb`
  → 유입 채널/가입 방식/기간 전후 유입 구조 분석

* `mission1_core_service_analysis.ipynb`
  → Aha Moment 후보 비교 및 Activation/Retention/Conversion KPI 정의

* `mission2_aarrr_framework.ipynb`
  → AARRR 전체 KPI 프레임 계산 및 월별 추이 확인

* `mission3_1_1_activation_funnel_time_analysis.ipynb`
  → lesson 완료 후 quiz 전환의 시간 구조 분석, 즉시성/지연 전환 검증

* `mission3_1_2_activation_funnel_sequence_analysis.ipynb`
  → lesson 완료 후 실제 세션 내 행동 흐름과 시퀀스 분석

* `mission3_2_1_activation_action_cohort_analysis.ipynb`
  → 행동 코호트별 quiz 전환율 비교

* `mission3_2_2_quiz_drop_time_cohort_analysis.ipynb`
  → Quiz Drop 규모, 시계열 추이, 전환율 비교

* `mission3_2_3_quiz_drop_action_cohort_analysis.ipynb`
  → lesson_completed 유저를 기준으로 학습 깊이/가격 탐색/속도/디바이스/채널별 quiz 전환 차이 분석

* `mission4_1_customer_jouney_map_analysis.ipynb`
  → Purchase Hesitator 중심 고객 여정 유형화 및 원인 세그먼트 도출

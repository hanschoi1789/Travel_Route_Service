# Travel_Route_Service
# Part 3: 대중교통 경로 엔진 (버스, API 없는 버전)

방문할 장소 목록(Part 2 결과 `route_input.json`)을 받아 **서울 버스 + 도보로 장소 사이 최단 이동 경로와 방문 순서**를 계산하고, 시간표(`route_schedule.csv`)와 지도(`route_map_transit.html`)로 보여준다.
`route_optimizer_no_api_ver/demo.py`(Streamlit)에서 `part3.py`의 `run_custom_part3`를 호출한다.

이 폴더는 **노선정보 API 없이** 공개 엑셀 2개와 OSM 지도만으로 동작하는 버전이다. API 버전(`C:\route_optimizer`)과의 차이는 아래 [API 버전과의 차이](#api-버전과의-차이) 참고.

---

## 전체 흐름

```
[전처리: preprocess_raptor.py, 한 번만]
 서울시 버스 엑셀 2개 ─┬─ 노선별 정류장 순서
                      ├─ 정류장 사이 '버스가 다닐 길'을 OSM 차도망에서 다익스트라로 찾아 거리 계산 (road_distance.py)
                      ├─ 노선 운행시간(엑셀)을 구간 거리 비율로 나눔 → 정류장별 누적 소요시간
                      ├─ 첫차·막차·배차간격으로 출발편 생성 (평일/토/공휴일)
                      └─ 정류장 사이 도보 환승(350 m 이내)
                      → raptor_db.json

[실행: part3.py]
 장소 → 1 km 안 정류장까지 도보 (OSM 보행망)
      → RAPTOR (탄 버스 수별 최단 도착시각, 환승 최대 2회)
      → 장소 사이 이동시간 (출발 시각에 따라 달라짐)
      → 방문 순서: 시간 의존 TSP (DFS + 가지치기)
      → 시간표 + folium 지도 (버스 구간은 차도망 위 실제 길로 그림)
```

---

## 실행

```bash
# route_optimizer_no_api_ver 폴더에서
python -m pip install -r part3/requirements.txt streamlit

python part3/preprocess_raptor.py           # raptor_db.json 이 없거나 전처리 설정을 바꿨을 때 (약 5분)
python -m streamlit run demo.py             # 데모
python part3/part3.py outputs/<폴더>/route_input.json   # 단독 테스트: 시간표 출력 + route_map_test.html
```

서울 전체 도보망·차도망(graphml)을 처음 불러올 때 수십 초, 메모리 약 3.5 GB를 쓴다.

---

## 파일

### 엔진

| 파일 | 역할 |
|---|---|
| `part3.py` | 장소↔정류장 도보, RAPTOR, 시간 의존 TSP, 시간표·지도 출력. 설정값은 파일 맨 위 |
| `preprocess_raptor.py` | 엑셀 2개 → `raptor_db.json` (정류장·노선·시각표·도보 환승망) |
| `road_distance.py` | 정류장 사이 버스 경로 거리: 도로 등급 벌점 + 일방통행 준수 + 도로(간선) 위 투영점 스냅 |
| `raptor_db.json` | 전처리 결과 |

### 데이터

| 파일 | 내용 |
|---|---|
| `서울시버스노선기본정보(20260902).xlsx` | 노선별 운행시간, 첫차·막차, 배차간격 (평일/토/공휴일 시트) |
| `서울시버스노선별정류소정보(20260902).xlsx` | 노선별 정류장 순서와 좌표 |
| `seoul_drive_edges_bus.npz` | 서울 차도망 (OSM, 도로 등급 포함) – 전처리용 |
| `seoul_drive_network.graphml`, `seoul_walk_network.graphml` | 서울 전체 차도망·보행망 (OSM) – 지도·도보 계산용. 없으면 `jongno_*_network.graphml`(종로)을 찾고, 그것도 없으면 OSM에서 받음 |

### 검증·실험 스크립트 (결과는 `compare_data/`)

| 파일 | 하는 일 | 결과 파일 |
|---|---|---|
| `validate_raptor.py` | RAPTOR 결과를 시간 의존 다익스트라(전수 탐색)와 비교 | 콘솔 출력 |
| `compare_kakao.py` | 무작위 경로를 카카오 대중교통 길찾기 API(실시간)와 비교. 카카오 키 필요 | `kakao_compare_<날짜>.csv` |
| `plot_kakao_compare.py` | 위 결과로 우리 엔진(가상시각표) vs 카카오 그래프 | `kakao_vs_timetable.png` |
| `plot_wait_models.py` | 대기 모델 3가지(가상시각표·기대대기·고정 2분) vs 카카오 | `wait_models_*.png` |
| `tune_road_penalty.py` | 도로 등급 벌점 튜닝 (API 공식 구간거리 기준) | `road_penalty_tuning.csv/png` |
| `sweep_access_walk.py` | 최대 도보거리 300~1500 m 민감도 | `access_walk_sweep.csv/png` |
| `collect_arrivals.py` | 실시간 버스 도착정보로 대기시간 실측. **`fetch_bus_api.py`가 필요해서 API 버전 폴더(`C:\route_optimizer\part3`)에서 실행** | `arrival_points_<날짜>.csv/png` |

`tune_road_penalty.py`는 API 버전 폴더의 `bus_api_cache.json`(노선정보 API로 받은 공식 구간거리)을 정답 데이터로 쓴다 (`--api` 옵션으로 경로 지정).

---

## 핵심 모델

**정류장 간 소요시간**: 노선 운행시간(엑셀)을 정류장 구간의 차도 경로 거리 비율로 나눈다. 한 노선 안에서는 속도가 일정하다고 보는 셈이고, 노선 총 운행시간은 엑셀 값 그대로다.
- 차도 경로: 실제 길이 × 도로 등급 벌점이 가장 작은 길 (대로·버스전용차로 1, `unclassified` 3, 골목 등 15). 거리는 벌점 없는 실제 길이.
- 경로를 못 찾은 구간(대부분 서울 경계 밖 정류장)은 직선거리 × 1.12.

**시각표**: 서울 버스는 정해진 시각표가 없고 첫차·막차·배차간격만 공개되므로, 첫차부터 배차간격마다 한 대씩 출발편을 만든다 (가상시각표, GTFS `frequencies.txt`의 `exact_times=1` 방식과 같음).

**대기시간 모델** (`part3.py`의 `WAIT_MODEL`)

| 값 | 의미 |
|---|---|
| `"timetable"` | 가상시각표에서 정류장 도착 후 오는 다음 버스를 탐 |
| `"expected"` | 탈 때마다 배차간격 × `WAIT_ALPHA`(0.59, 실측) 기다림 |
| `"fixed"` | 탈 때마다 `WAIT_FIXED_MIN`(2분) 기다림 – 비교 실험용 |

**RAPTOR**: 라운드(탄 버스 수)별로 정류장 도착시각을 갱신하는 다중 출발 RAPTOR. 기준은 **가장 이른 도착시각**(거리·환승 수는 기준 아님). 도보 환승은 버스에서 내린 직후 1회.

**방문 순서**: 출발 시각에 따라 이동시간이 바뀌는 TSP를 DFS로 풀고, 남은 체류시간 합으로 가지치기.

---

## 설정값

| 파일 | 이름 | 현재값 | 의미 |
|---|---|---|---|
| `part3.py` | `WAIT_MODEL` | `"expected"` | 대기 모델. 검증 결과 가상시각표(`"timetable"`) 사용으로 정함 – 바꿀 것 |
| | `MAX_ACCESS_WALK_M` | 1000 | 장소↔정류장 최대 도보거리 (m) |
| | `MAX_TRIPS` | 3 | 최대 탑승 버스 수 (환승 2회) |
| | `ALLOW_DIRECT_WALK` | True | 버스 없이 걷는 경우도 비교 |
| | `VISIT_MINUTES` | 60 | 장소별 체류시간 (Part 2 결과로 대체 예정) |
| | `REGION_MARGIN_M` | 3000 | 방문 장소 영역 밖으로 버스망을 쓰는 범위 |
| `preprocess_raptor.py` | `MAX_TRANSFER_WALK_M` | 350 | 정류장↔정류장 도보 환승 최대 직선거리 |
| | `WALK_M_PER_MIN` | 65 | 보행 속도 (약 3.9 km/h) |
| | `DETOUR_FACTOR` | 1.25 | 도보망 없이 계산할 때 직선거리 보정 |
| `road_distance.py` | `PENALTY_MAIN` / `PENALTY_UNCLASSIFIED` / `PENALTY_OTHER` | 1 / 3 / 15 | 도로 등급 벌점 |
| | `road_distances(..., include_snap=)` | True | 정류장~도로 거리를 구간 거리에 더할지 |

전처리 쪽 값을 바꾸면 `preprocess_raptor.py`를 다시 실행해야 한다.

---

## 검증·튜닝 결과 요약

| 항목 | 방법 | 결과 | 그림 |
|---|---|---|---|
| RAPTOR 정확성 | 시간 의존 다익스트라와 무작위 질의 비교 | 불일치 0개 (약 7.7만 쌍) | – |
| 카카오 비교 | 서울 무작위 100경로(버스만, 환승 1회 이상, 직선 3–10 km, 11/23 19:04 실시간) | 가상시각표: 평균 차이 +0.2분, 평균 절대오차 6.1분, ±10분 이내 83% | `kakao_vs_timetable.png` |
| 대기 모델 | 같은 100경로에서 3가지 모델 비교 | 가상시각표가 카카오와 가장 가까움. 고정 2분은 배차 긴 버스를 골라 실제로는 오래 걸림 | `wait_models_*.png` |
| 대기 비율 α | 서울 정류장 300곳 실시간 도착정보 (11/23 17:43) | 첫 버스까지 남은 시간 / 배차간격 평균 0.59 (95% 구간 0.53–0.64) | `C:\route_optimizer\part3\compare_data\arrival_points_*.png` |
| 도로 등급 벌점 | API 공식 구간거리 약 4만 구간(717개 노선), 노선 반반 train/test | 벌점 없음(1) 2.56% → 2 이상은 2.41~2.43%로 평평. 3~5 권장 | `road_penalty_tuning.png` |
| 구간 거리 계산 방식 | 같은 정답 데이터, 차도망 범위 안 3.6만 구간 | 직선 × 1.12: 11.4% / 현재(정류장~도로 거리 포함): 4.5% / 도로 위 길이만: 1.8% | `road_distance_methods.png` |
| 최대 도보거리 | 같은 100경로, 300~1500 m | 1500 m 대비 300 m +2.7분, 700 m +0.5분, 1000 m +0.1분 → 700 m 이후 거의 평평 | `access_walk_sweep.png` |

참고로 해 봤지만 채택하지 않은 것: 시간대별 차량 통행속도(서울시 TOPIS, 2026년 1월)로 구간시간을 나누는 방식. 카카오 비교에서 오차가 줄지 않아(평균 절대오차 6.1 → 7.6분) 거리 비율 방식을 유지했다.

---

## API 버전과의 차이

| | 이 폴더 (`route_optimizer_no_api_ver`) | API 버전 (`route_optimizer`) |
|---|---|---|
| 정류장 간 거리 | OSM 차도망 다익스트라 | 노선정보 API 공식 구간거리 |
| 구간 소요시간 배분 | 운행시간 × 거리 비율 | 운행시간 × (거리 ÷ API 구간속도) 비율 |
| 지도의 버스 선 | 차도망 위 경로 | API 노선 경로 |
| 필요한 것 | 엑셀 2개 + OSM | 엑셀 2개 + 공공데이터포털 키 (`fetch_bus_api.py`로 노선 718개 받기) |

---

## 키와 데이터 관리

- 카카오 REST 키, Google Places 키는 `.streamlit/secrets.toml`에 둔다. **`.streamlit` 폴더는 GitHub에 올리지 않는다.** 코드 안 키 변수(`KAKAO_REST_API_KEY = ""` 등)는 비워 둔 채로 올린다.
- 카카오 API 이용 조건상 응답 원본은 저장하지 않는다. `compare_kakao.py`는 비교에 필요한 소요시간 숫자만 CSV에 남긴다.
- graphml 파일(수백 MB)은 GitHub에 올리지 말고 따로 공유한다.

---

## 알려진 한계 / 다음 할 일

- 차도망을 서울시 경계까지만 받아서, 경기도로 넘어가는 구간(약 12%)은 직선거리 대체값을 쓴다 → 차도망 범위 확장 필요
- 정류장~도로 거리를 빼면 구간 거리 오차가 절반 이하로 줄어듦 → 전처리에 반영할지 결정 (`include_snap=False`)
- 벌점 3~5, 최대 도보거리 700~1000 m 반영 여부 결정 (도보거리는 문헌 범위 확인 후)
- 우리 엔진의 환승 횟수가 카카오보다 많음 (평균 1.48회 vs 1.0회) → 환승 벌점 검토
- 가상시각표의 출발 시각은 실제 버스와 무관, 도심 정체·시간대별 속도 미반영, 회전 제한(좌회전 금지 등) 미반영
- 지하철 미포함, Part 2의 영업시간·장소별 체류시간 미사용, 공휴일은 일요일만 자동 인식

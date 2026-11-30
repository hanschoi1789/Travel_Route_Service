# Travel_Route_Service
AI 기반 여행 동선 시각화 서비스 (종합설계프로젝트 2팀)

여행 지역·메인 장소·취향을 입력하면 방문할 장소를 고르고(Part 1, 2), 서울 버스와 도보로 이동 순서와 시간표를 계산해(Part 3) 지도로 보여주는 서비스.

Part 1  후보 추천        Google Places 검색 + 취향·거리 점수        → candidate_places_google_new.csv / .json
Part 2  최종 장소 선정    평점·영업시간·식사 시간 조건으로 6~7곳 선정 → final_places.csv, route_input.json
Part 3  경로 계산·시각화  RAPTOR(버스) + 도보 + 방문 순서 최적화     → route_schedule.csv, route_map_transit.html
실행
bash
# route_optimizer_no_api_ver 폴더에서 (Python 3.11 이상)
python -m pip install -r part1/requirements.txt -r part2/requirements.txt -r part3/requirements.txt streamlit
python part3/preprocess_raptor.py     # 처음 한 번 (part3/raptor_db.json 생성, 약 5분)
python -m streamlit run demo.py       # Part 1 → 2 → 3 을 한 화면에서 실행

실행할 때마다 결과가 outputs/<실행ID>/ 폴더에 저장된다 (candidates.*, final_places.csv, route_input.json, selection_audit.csv, route_schedule.csv, route_map_transit.html).

Part 1: 후보 장소 추천 (part1/)
run_part1(): Google Places API(New)로 메인 장소 주변 장소를 검색하고, 취향 7항목(자연·맛집·문화·쇼핑·휴식·활동·실내) 적합도와 거리로 점수를 매긴다.
메인 장소를 포함한 **초기 추천 6~7곳(식당 정확히 2곳)**과 교체용 예비 후보를 함께 내보낸다.
파트 간 연동 키는 장소명이 아니라 place_id(Google 장소 ID).
자세한 함수·컬럼 설명: part1/README.md
Part 2: 최종 방문 장소 선정 (part2/)
run_part2(): Part 1 후보 전체에 Google 상세 정보(평점, 평가 수, 영업상태, 영업시간)를 붙인다.
휴업·폐업 장소와 시간 조건이 안 맞는 후보를 빼고, 평가 수가 적은 장소를 보정한 평점으로 점수를 매긴다.
보정평점 = (n × R + 20 × C) / (n + 20). R은 장소 평점, n은 평가 수, C는 유효 후보 평균 평점.
조건을 만족하는 조합 중 총점이 가장 높은 것을 고른다.
메인 장소 포함, 식당 2곳, 총 6~7곳
점심(11:00~14:30)·저녁(17:00~19:30)에 각각 갈 수 있는 식당
체류시간(일반 90분, 식당 60분)은 영업시간 검사용 임시값이다.
출력 route_input.json에 장소 좌표, 영업시간, 방문 가능 시간대가 들어가고 Part 3의 입력이 된다.
테스트: python -m unittest discover -s part2/tests -v
자세한 선정 규칙·출력 형식: part2/README.md
Part 3: 대중교통 경로 계산과 시각화 (part3/)
서울시 버스 엑셀(노선·정류장·배차)과 OSM 도로망으로 가상시각표를 만들고, RAPTOR로 장소 사이 버스+도보 최단 경로를, 시간 의존 TSP로 방문 순서를 계산한다.
카카오 길찾기와 비교 검증, 도로 벌점·도보거리 튜닝 결과까지: part3/README.md
API 키
GOOGLE_PLACES_API_KEY(Part 1, 2)와 KAKAO_REST_API_KEY(Part 3 비교 실험)는 .streamlit/secrets.toml에 둔다.
.streamlit 폴더와 키가 들어간 파일은 GitHub에 올리지 않는다.
용량이 큰 파일(part3/*.graphml, cache/, outputs/)도 올리지 말고 따로 공유한다.

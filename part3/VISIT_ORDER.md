# 시간 의존 방문 순서 최적화

최종본 `route_optimizer_no_api_ver/part3/part3.py`의 `solve_order()`를 검토할 수 있도록 분리했다. 장소마다 같은 시간만큼 체류하는 조건에서, 마지막 장소의 체류를 가장 일찍 마치는 방문 순서를 찾는다.

`planner.from_place(장소 번호, 출발 시각)`는 목적지별 이동시간과 도착 시각을 돌려준다. 시각과 소요 시간의 단위는 분이며, 도달할 수 없는 목적지는 생략하거나 `None`으로 표시한다. 첫 방문지와 마지막 방문지를 지정할 수 있다. 여러 장소에서 양쪽을 모두 지정할 때는 서로 다른 장소 번호를 사용한다.

현재 출발 시각에서 이동시간이 짧은 후보부터 탐색한다. 앞으로 이동에 걸리는 시간을 0으로 잡고 남은 체류시간만 더해도 현재 최선의 종료 시각보다 빠를 수 없는 경우, 그 이후 순서를 계산하지 않는다.

## 실행 예제

저장소 루트에서 Python으로 실행할 수 있다. 예제의 B → D 버스는 12분, 32분, 52분에 출발하며, 탑승 후 1분 뒤 도착한다.

```python
from part3.visit_order import solve_order


class ExamplePlanner:
    def from_place(self, origin, depart):
        travel = {
            0: {1: 1, 2: 4},
            1: {2: 10, 3: (12 - depart) % 20 + 1},
            2: {1: 1, 3: 1},
        }
        return {
            target: {"minutes": minutes, "arrive": depart + minutes}
            for target, minutes in travel.get(origin, {}).items()
        }


best, stats = solve_order(ExamplePlanner(), 4, 0, 2, start_idx=0, end_idx=3)
print(best["seq"], best["finish"])
# [0, 2, 1, 3] 15
```

A에서 B까지는 1분, C까지는 4분이다. B에 먼저 가면 일정이 20분에 끝나고, C를 먼저 방문하면 12분에 출발하는 버스를 탈 수 있어 15분에 끝난다.

# make_before_map.py (루트 폴더에 저장 후 실행)
import sys
import part3.part3 as P

# 1) 문제점 1 재현: 도로 곡선(geometry) 파싱 무력화 -> 노드/정류장 간 직선 연결(건물 관통)
P._parse_geom_coords = lambda geom: None

# 2) 문제점 2 재현: 간선 투영(_bus_path) 제거 + 무방향(역주행 허용) + 골목길 벌점 제거(모두 1.0)
P._bus_path = lambda gi, coords: None
P.road_penalty = lambda highway: 1.0

orig_load_graph = P._load_graph
def _broken_load_graph(kind, places):
    gi = orig_load_graph(kind, places)
    if kind == "drive" and gi is not None:
        gi.G = gi.G.to_undirected()
        for _, _, _, d in gi.G.edges(keys=True, data=True):
            d["bus_weight"] = float(d.get("length", 1.0))
    return gi

P._load_graph = _broken_load_graph

if __name__ == "__main__":
    P.run_custom_part3(sys.argv[1], html_output_path="before_map.html", verbose=True)
    

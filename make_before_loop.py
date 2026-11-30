import sys
import part3.part3 as P

# 1) 해결 2 무력화: _despike(75m 이상 왕복 꼬리 제거) 끄기
P._despike = lambda pts, tol_m=25, window=15: list(pts)

# 2) 근본 해결(_bus_path 간선 투영) 끄기 -> 교차로 노드에 단순 스냅하여 반대 차선 U턴 유도
P._bus_path = lambda gi, coords: None

# 3) 해결 1 무력화: _road_path 내 '고리 제거(where)' 로직을 우회해 노드 루프를 그대로 그림
import networkx as nx
def _road_path_with_loops(gi, coords, snap_limit=P.SNAP_LIMIT_M, mode="walk"):
    if gi is None or len(coords) < 2:
        return list(coords)
    G_dir = gi.G
    G_undir = G_dir.to_undirected(as_view=True) if G_dir.is_directed() else G_dir
    weight_key = "bus_weight" if mode == "bus" else "length"
    def node_ll(n):
        return (float(G_dir.nodes[n]["y"]), float(G_dir.nodes[n]["x"]))

    out = [coords[0]]
    for (lat1, lon1), (lat2, lon2) in zip(coords[:-1], coords[1:]):
        u, du = gi.nearest(lat1, lon1)
        v, dv = gi.nearest(lat2, lon2)
        if du > snap_limit or dv > snap_limit:
            out.append((lat2, lon2))
            continue
        nodes = None
        for G_try in ([G_dir, G_undir] if (mode == "bus" and G_dir.is_directed()) else [G_undir]):
            try:
                nodes = nx.shortest_path(G_try, u, v, weight=weight_key)
                break
            except Exception:
                continue
        if not nodes:
            out.append((lat2, lon2))
            continue
        for x, y in zip(nodes[:-1], nodes[1:]):
            edges = G_dir.get_edge_data(x, y) or G_undir.get_edge_data(x, y) or {}
            data = min(edges.values(), key=lambda e: float(e.get(weight_key, e.get("length", P.INF)))) if edges else {}
            pts = P._parse_geom_coords(data.get("geometry"))
            if pts:
                a = node_ll(x)
                if (pts[0][0] - a[0]) ** 2 + (pts[0][1] - a[1]) ** 2 > (pts[-1][0] - a[0]) ** 2 + (pts[-1][1] - a[1]) ** 2:
                    pts.reverse()
                out.extend(pts[1:])
            else:
                out.append(node_ll(y))
    out.append(coords[-1])
    return out

P._road_path = _road_path_with_loops

if __name__ == "__main__":
    P.run_custom_part3(sys.argv[1], html_output_path="before_loop_map.html", verbose=True)

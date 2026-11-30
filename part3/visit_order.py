"""?? ?? ??? ???? ??? ?? ?? ?? ?? ??."""

INF = float("inf")


def solve_order(planner, n, start_time, visit_min, start_idx=None, end_idx=None):
    best = {"finish": INF, "seq": None, "legs": None}
    stats = {"nodes": 0, "pruned": 0}

    def dfs(i, depart, seq, legs, visited):
        stats["nodes"] += 1
        remaining = n - len(seq)
        if remaining == 0:
            if depart < best["finish"]:
                best.update(finish=depart, seq=seq[:], legs=legs[:])
            return
        # 하한: 남은 장소 체류시간만 더해도 지금 최선보다 늦으면 볼 필요 없음
        if depart + remaining * visit_min >= best["finish"]:
            stats["pruned"] += 1
            return
        options = planner.from_place(i, depart)
        for j in sorted((j for j in range(n) if not visited[j]),
                        key=lambda j: options[j]["minutes"] if options.get(j) else INF):
            if end_idx is not None and j == end_idx and remaining > 1:
                continue                                 # 마지막 방문지는 맨 끝에만
            leg = options.get(j)
            if leg is None:
                continue
            visited[j] = True
            seq.append(j)
            legs.append(leg)
            dfs(j, leg["arrive"] + visit_min, seq, legs, visited)
            legs.pop()
            seq.pop()
            visited[j] = False

    starts = [start_idx] if start_idx is not None else [s for s in range(n) if s != end_idx or n == 1]
    for s in starts:
        visited = [False] * n
        visited[s] = True
        dfs(s, start_time + visit_min, [s], [], visited)
    return best, stats

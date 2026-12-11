#!/usr/bin/env python3
"""Shortest Path Blitz — single-source shortest path solver.

Input (stdin), one case:
    N M Q
    M lines: u v w   (directed edge u -> v, non-negative integer weight w)
    Q lines: s t     (query: shortest distance from s to t)

Output (stdout): one line per query — the exact minimum total weight
from s to t, or -1 when t is unreachable from s.

Algorithm
---------
Dijkstra over an adjacency list with a binary heap (heapq). Queries are
grouped by source and each group is answered with the cheaper strategy:

* Group with >= 6 queries: one forward Dijkstra run for the source,
  stopping as soon as every target of that source is settled. One run
  answers the whole group, so this wins whenever many queries share a
  source (and it bounds the cost of unreachable targets to one run
  per source instead of one run per query).
* Smaller group: bidirectional Dijkstra per query (forward on the
  adjacency list, backward on the reverse adjacency list), which on
  large sparse graphs explores far less than a full Dijkstra run.
  Distances use timestamped (version-stamped) arrays, so no O(N)
  allocation happens per query. The stopping rule is the classic one:
  stop when the smallest unsettled forward key plus the smallest
  unsettled backward key is >= the best s-t path found so far (heap
  tops are cleaned of stale entries first, so the rule is exact).
  A pop budget guards the bad case: if a bidirectional search keeps
  expanding without settling (a far or unreachable target), it aborts
  and the whole source group falls back to one forward Dijkstra run,
  so the cost stays bounded by one run per source instead of one
  expensive search per query.

The reverse adjacency list is only built when some group actually
needs bidirectional search.

Node ids are auto-detected: 0-based when any id is 0, otherwise
1-based. Both spellings describe the same graph up to a consistent
relabelling, so distances are identical either way. Zero-weight edges
are allowed (weights are non-negative, so Dijkstra stays exact).
"""

import sys
import heapq

INF = 1 << 62
GROUPED_MIN_QUERIES = 6


def solve() -> None:
    data = sys.stdin.buffer.read().split()
    if not data:
        return
    nums = list(map(int, data))
    n, m, q = nums[0], nums[1], nums[2]

    # Slice out the endpoints to detect 0-based vs 1-based node ids.
    # (Weights may be 0, so we must only look at endpoint positions.)
    edge_end = 3 + 3 * m
    us = nums[3:edge_end:3]
    vs = nums[4:edge_end:3]
    ss = nums[edge_end:edge_end + 2 * q:2]
    ts = nums[edge_end + 1:edge_end + 2 * q:2]
    off = 0 if (0 in us or 0 in vs or 0 in ss or 0 in ts) else 1

    # Group queries by source: {source: [(answer_index, target), ...]}
    by_src = {}
    for i in range(q):
        by_src.setdefault(ss[i] - off, []).append((i, ts[i] - off))

    # The reverse adjacency list is only worth building when some
    # group is small enough to use bidirectional search.
    need_bidir = any(len(v) < GROUPED_MIN_QUERIES for v in by_src.values())

    adj = [[] for _ in range(n)]
    radj = [[] for _ in range(n)] if need_bidir else None
    idx = 3
    for _ in range(m):
        u = nums[idx] - off
        v = nums[idx + 1] - off
        w = nums[idx + 2]
        adj[u].append((v, w))
        if radj is not None:
            radj[v].append((u, w))
        idx += 3

    answers = [-1] * q
    if q == 0:
        return

    if need_bidir:
        df = [0] * n
        db = [0] * n
        vf = [0] * n  # version stamps: vf[u] == mark means df[u] valid
        vb = [0] * n
        mark = 0
        # Pop budget for one bidirectional search: past this point the
        # search is expensive enough that a shared Dijkstra run for the
        # whole source group is cheaper.
        budget = max(1000, n // 4)
    else:
        df = db = vf = vb = None
        budget = 0

    for src, qlist in by_src.items():
        if len(qlist) >= GROUPED_MIN_QUERIES:
            _dijkstra_source(adj, n, src, qlist, answers)
        else:
            for i, t in qlist:
                mark += 1
                result = _bidir(adj, radj, n, src, t,
                                df, db, vf, vb, mark, budget)
                if result is None:
                    # Search was getting expensive (far/unreachable
                    # target): one shared Dijkstra run answers the
                    # whole group instead.
                    _dijkstra_source(adj, n, src, qlist, answers)
                    break
                answers[i] = result

    sys.stdout.write("\n".join(map(str, answers)))
    sys.stdout.write("\n")


def _dijkstra_source(adj, n, src, qlist, answers):
    """One Dijkstra run from src; stops once all group targets settle."""
    heappush = heapq.heappush
    heappop = heapq.heappop
    targets = {t for _, t in qlist}
    dist = [INF] * n
    dist[src] = 0
    heap = [(0, src)]
    remaining = len(targets)
    settled = set()
    while heap:
        d, u = heappop(heap)
        if d != dist[u]:
            continue
        if u in targets and u not in settled:
            settled.add(u)
            remaining -= 1
            if remaining == 0:
                break
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heappush(heap, (nd, v))
    for i, t in qlist:
        d = dist[t]
        answers[i] = d if d != INF else -1


def _bidir(adj, radj, n, s, t, df, db, vf, vb, mark, budget):
    """Bidirectional Dijkstra for one query; -1 when unreachable.

    Returns None when the pop budget is exceeded (caller falls back
    to a shared Dijkstra run for the whole source group).
    """
    if s == t:
        return 0
    heappush = heapq.heappush
    heappop = heapq.heappop
    df[s] = 0
    vf[s] = mark
    db[t] = 0
    vb[t] = mark
    hf = [(0, s)]
    hb = [(0, t)]
    best = INF
    forward_turn = True
    pops = 0
    while hf and hb:
        # Clean stale heap tops, then apply the exact stopping rule.
        while hf and (vf[hf[0][1]] != mark or df[hf[0][1]] != hf[0][0]):
            heappop(hf)
            pops += 1
        while hb and (vb[hb[0][1]] != mark or db[hb[0][1]] != hb[0][0]):
            heappop(hb)
            pops += 1
        if not hf or not hb:
            break
        if hf[0][0] + hb[0][0] >= best:
            break
        if forward_turn:
            d, u = heappop(hf)
            pops += 1
            if pops > budget:
                return None
            if vb[u] == mark and d + db[u] < best:
                best = d + db[u]
            for v, w in adj[u]:
                nd = d + w
                if vf[v] != mark or nd < df[v]:
                    df[v] = nd
                    vf[v] = mark
                    heappush(hf, (nd, v))
                    if vb[v] == mark and nd + db[v] < best:
                        best = nd + db[v]
        else:
            d, u = heappop(hb)
            pops += 1
            if pops > budget:
                return None
            if vf[u] == mark and d + df[u] < best:
                best = d + df[u]
            for v, w in radj[u]:
                nd = d + w
                if vb[v] != mark or nd < db[v]:
                    db[v] = nd
                    vb[v] = mark
                    heappush(hb, (nd, v))
                    if vf[v] == mark and nd + df[v] < best:
                        best = nd + df[v]
        forward_turn = not forward_turn
    return best if best != INF else -1


if __name__ == "__main__":
    solve()

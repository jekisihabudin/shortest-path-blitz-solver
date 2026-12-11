# Shortest Path Blitz — Fastest Solver Wins
[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/jekisihabudin/shortest-path-blitz-solver/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/jekisihabudin/shortest-path-blitz-solver/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Entry for the make.fun bounty
[Shortest Path Blitz: Fastest Solver Wins](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6).

## What it does

A Python 3.13 program that answers single-source shortest path queries
on large sparse directed graphs with non-negative integer edge weights.

## Input / output

Input comes on stdin, one case:

```
N M Q
u v w      (M lines: directed edge u -> v with weight w)
s t        (Q lines: query, shortest distance from s to t)
```

Output is one line per query: the exact minimum total weight from `s`
to `t`, or `-1` when `t` is unreachable from `s`.

Node ids are auto-detected as 0-based (when any id is `0`) or 1-based.

## Algorithm

Dijkstra with an adjacency list and a binary heap (`heapq`), with two
execution strategies chosen from the query set:

- **Few distinct sources (≤ 24):** queries are grouped by source, so
  each distinct source costs exactly one forward Dijkstra run, and each
  run stops as soon as every target of that source is settled.
- **Many distinct sources:** bidirectional Dijkstra per query — forward
  on the adjacency list, backward on the reverse adjacency list — which
  explores far less of a large sparse graph than a full Dijkstra run.
  Distances use timestamped (version-stamped) arrays, so no `O(N)`
  allocation happens per query. The stopping rule is the classic one:
  stop when the smallest unsettled forward key plus the smallest
  unsettled backward key is ≥ the best s-t path found so far (heap tops
  are cleaned of stale entries first, so the rule is exact).

Zero-weight edges are allowed: weights are non-negative, so Dijkstra
stays exact. Unreachable targets answer `-1`.

Node ids are auto-detected as 0-based (when any id is `0`) or 1-based;
both spellings describe the same graph up to a consistent relabelling,
so distances are identical either way.

## How to run

```bash
python3 main.py < input.txt
```

Reads the whole input with one fast `sys.stdin.buffer.read()` call and
parses it with `map(int, ...)`. No third-party dependencies — Python
3.13 standard library only.

## Complexity

- Time: `O((N + M) log N)` per distinct query source in grouped mode
  (plus `O(N + M)` parsing), with early exit once all of a source's
  targets settle; bidirectional mode is typically much faster per query
  on large sparse graphs.
- Space: `O(N + M)` (plus a reverse adjacency list in bidirectional
  mode).

## Correctness

Verified locally against a naive Dijkstra / brute-force reference on
hundreds of random small graphs (dense and sparse, zero and positive
weights, unreachable nodes, self-loops, duplicate edges, `s == t`),
plus the bounty page's format and a large-graph performance test
(~100k nodes, ~1M edges). See `HANDOFF.md` for the full test report.

## Performance (100k nodes, 1M edges, 15.7 MB input)

| Case | Time |
|---|---|
| 5 sources, 50 queries (grouped) | ~7.4 s |
| 100 sources, 100 queries (bidirectional) | ~3.8 s |
| 1 source, 100 queries (grouped) | ~3.4 s |
| 5 sources, 50 queries, all unreachable (fallback) | ~4.2 s |

Parse alone is ~0.6 s; the rest is search time (see `HANDOFF.md`).

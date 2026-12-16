"""32 Road Networks: fastest Python shortest paths.

Reads the single test file from /input/<id>.in and writes one answer
line per map to /output/<id>.out: the number of nodes reachable from
any hub and the sum of their shortest distances from the nearest hub.

Approach, tuned for least CPU time in a fresh interpreter per test:

- Every integer in the file is parsed in one C-level pass
  (``map(int, data.split())``), so no Python loop touches raw text.
- Each map is solved with one multi-source Dijkstra run seeded with
  all of its hubs at distance 0, never one run per hub.
- Heap entries are packed into a single integer, ``distance << 13 |
  node`` (node ids stay below 8192), so heap comparisons are plain
  integer compares with no tuple allocation.
- The heap itself comes from ``_heapq``, the C accelerator module,
  imported directly: importing the Python ``heapq`` wrapper would
  cost its compile time on every run in the read-only sandbox.
- Roads are stored as per-node lists of packed integers,
  ``head << 20 | length`` (lengths stay below 2**20), built by
  zipping C-level slices of the parsed numbers. Self-loops are
  dropped while reading, since a non-negative road from a node to
  itself can never shorten any distance. On a tiny dense map, where
  parallel roads vastly outnumber the possible node pairs, only the
  shortest road of each pair is kept.
- A node is counted and its distance added to the sum when it leaves
  the heap for the last time, and the run stops as soon as every
  node is settled, so unreachable tails cost nothing extra.
"""

from _heapq import heappop, heappush
from os import environ, listdir

INF = 1 << 62


def solve(data):
    """Return the answer lines for one test file's bytes."""
    nums = list(map(int, data.split()))
    pos = 1
    answers = []
    append_answer = answers.append
    for _ in range(nums[0]):
        n = nums[pos]
        m = nums[pos + 1]
        s = nums[pos + 2]
        pos += 3
        hubs = nums[pos:pos + s]
        pos += s

        adj = [[] for _ in range(n)]
        end = pos + 3 * m
        roads = zip(nums[pos:end:3], nums[pos + 1:end:3],
                    nums[pos + 2:end:3])
        if m > 4 * n * n:
            shortest = {}
            for u, v, w in roads:
                if u == v:
                    continue
                key = (u << 13) | v
                old = shortest.get(key)
                if old is None or w < old:
                    shortest[key] = w
            for key, w in shortest.items():
                adj[key >> 13].append(((key & 8191) << 20) | w)
        else:
            for u, v, w in roads:
                if u != v:
                    adj[u].append((v << 20) | w)
        pos = end

        dist = [INF] * n
        heap = []
        push = heappush
        pop = heappop
        for hub in hubs:
            dist[hub] = 0
            push(heap, hub)
        count = 0
        total = 0
        while heap:
            packed = pop(heap)
            u = packed & 8191
            d = packed >> 13
            if d != dist[u]:
                continue
            count += 1
            total += d
            if count == n:
                break
            for road in adj[u]:
                v = road >> 20
                nd = d + (road & 1048575)
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd << 13) | v)
        append_answer(f"{count} {total}")
    return "\n".join(answers) + "\n"


def main():
    in_dir = environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = listdir(in_dir)[0]
    with open(in_dir + "/" + name, "rb") as fh:
        data = fh.read()
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(out_dir + "/" + out_name, "w") as fh:
        fh.write(solve(data))


if __name__ == "__main__":
    main()

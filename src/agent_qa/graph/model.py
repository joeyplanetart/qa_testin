from __future__ import annotations

from collections.abc import Sequence

Graph = dict[str, list[str]]

DEFAULT_GRAPH: Graph = {
    "START": ["QUERY"],
    "QUERY": ["CHECK", "END", "HUMAN"],
    "CHECK": ["REFUND", "HUMAN"],
    "REFUND": ["END"],
    "HUMAN": ["END"],
}


def enumerate_paths(graph: Graph, start: str = "START", end: str = "END") -> list[list[str]]:
    """DFS all acyclic paths (article §8). Cycles are skipped, not exploded."""

    def dfs(node: str, path: list[str]) -> list[list[str]]:
        nxt_path = path + [node]
        if node == end:
            return [nxt_path]
        found: list[list[str]] = []
        for nxt in graph.get(node, []):
            if nxt in nxt_path and nxt != end:
                continue
            found.extend(dfs(nxt, nxt_path))
        return found

    return dfs(start, [])


def coverage(graph: Graph, observed_paths: Sequence[Sequence[str]]) -> dict[str, float]:
    expected = enumerate_paths(graph)
    expected_set = {tuple(p) for p in expected}
    observed_norm = [tuple(_normalize(p)) for p in observed_paths]
    hit_paths = {p for p in observed_norm if p in expected_set}

    expected_nodes = {n for p in expected for n in p}
    observed_nodes = {n for p in observed_norm for n in p}

    expected_tools = {n for n in expected_nodes if n not in {"START", "END"}}
    observed_tools = {n for n in observed_nodes if n not in {"START", "END"}}

    exception_expected = [p for p in expected if "HUMAN" in p]
    exception_hit = [p for p in hit_paths if "HUMAN" in p]

    def ratio(num: int, den: int) -> float:
        return round(num / den, 4) if den else 1.0

    return {
        "path": ratio(len(hit_paths), len(expected_set)),
        "node": ratio(len(expected_nodes & observed_nodes), len(expected_nodes)),
        "tool": ratio(len(expected_tools & observed_tools), len(expected_tools) or 1),
        "exception_path": ratio(len(exception_hit), len(exception_expected) or 1),
        "expected_path_count": float(len(expected_set)),
        "covered_path_count": float(len(hit_paths)),
    }


def uncovered_paths(graph: Graph, observed_paths: Sequence[Sequence[str]]) -> list[list[str]]:
    expected = enumerate_paths(graph)
    seen = {tuple(_normalize(p)) for p in observed_paths}
    return [list(p) for p in expected if tuple(p) not in seen]


def _normalize(path: Sequence[str]) -> list[str]:
    out: list[str] = []
    for node in path:
        if not out or out[-1] != node:
            out.append(node)
    if out and out[0] != "START":
        out = ["START", *out]
    if out and out[-1] != "END":
        out = [*out, "END"]
    return out


uncovered_paths = uncovered_paths

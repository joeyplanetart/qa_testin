from agent_qa.graph.model import DEFAULT_GRAPH, coverage, enumerate_paths


def test_dfs_enumerates_article_style_paths():
    paths = [" -> ".join(p) for p in enumerate_paths(DEFAULT_GRAPH)]
    assert "START -> QUERY -> CHECK -> REFUND -> END" in paths
    assert "START -> QUERY -> CHECK -> HUMAN -> END" in paths


def test_coverage_grows_with_observed_paths():
    expected = enumerate_paths(DEFAULT_GRAPH)
    empty = coverage(DEFAULT_GRAPH, [])
    assert empty["path"] == 0
    full = coverage(DEFAULT_GRAPH, expected)
    assert full["path"] == 1.0
    assert full["node"] == 1.0

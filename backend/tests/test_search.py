from app.search import dot, rank


def test_dot_product_of_simple_vectors():
    assert dot([1.0, 0.0], [0.5, 0.5]) == 0.5


def test_rank_puts_best_match_first_and_limits_results():
    query = [1.0, 0.0]
    candidates = [
        ({"id": "a"}, [0.0, 1.0]),  # orthogonal, worst match
        ({"id": "b"}, [1.0, 0.0]),  # identical, best match
        ({"id": "c"}, [0.6, 0.8]),  # in between
    ]
    result = rank(query, candidates, top_k=2)

    assert [chunk["id"] for _, chunk in result] == ["b", "c"]
    assert len(result) == 2


def test_rank_returns_all_when_fewer_candidates_than_top_k():
    result = rank([1.0], [({"id": "x"}, [1.0])], top_k=5)
    assert len(result) == 1
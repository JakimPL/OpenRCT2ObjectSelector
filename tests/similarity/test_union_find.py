from objectselector.similarity.union_find import UnionFind


def test_unions_are_transitive() -> None:
    sets = UnionFind(["a", "b", "c", "d"])
    sets.union("a", "b")
    sets.union_all(["c", "b"])
    assert sets.find("c") == sets.find("a")
    assert sorted(sorted(group) for group in sets.groups()) == [["a", "b", "c"], ["d"]]


def test_union_of_same_set_is_harmless() -> None:
    sets = UnionFind(["a", "b"])
    sets.union("a", "b")
    sets.union("b", "a")
    assert len(sets.groups()) == 1

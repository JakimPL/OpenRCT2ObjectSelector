from objectselector.objects.types import ObjectType
from objectselector.similarity.fingerprints import Fingerprint
from objectselector.similarity.neighbors import MAXIMUM_NEIGHBORS, find_neighbors


def print_with(perceptual: str, aspect: float) -> Fingerprint:
    return Fingerprint(exact="e", shade="s", perceptual=perceptual, aspect=aspect)


def test_close_hashes_of_the_same_type_are_neighbors() -> None:
    fingerprints = {
        "a": print_with("0" * 32, 1.0),
        "b": print_with("0" * 31 + "3", 1.1),
        "c": print_with("f" * 32, 1.0),
        "d": print_with("0" * 32, 3.0),
        "e": print_with("0" * 32, 1.0),
    }
    candidates = {
        "a": ObjectType.SMALL_SCENERY,
        "b": ObjectType.SMALL_SCENERY,
        "c": ObjectType.SMALL_SCENERY,
        "d": ObjectType.SMALL_SCENERY,
        "e": ObjectType.WALL,
        "missing": ObjectType.WALL,
    }
    found = find_neighbors(candidates, fingerprints)
    assert [(item.path, item.distance) for item in found["a"]] == [("b", 2)]
    assert "c" not in found
    assert "e" not in found


def test_neighbor_lists_are_capped() -> None:
    fingerprints = {f"o{index}": print_with("0" * 32, 1.0) for index in range(MAXIMUM_NEIGHBORS + 5)}
    found = find_neighbors({path: ObjectType.WALL for path in fingerprints}, fingerprints)
    assert len(found["o0"]) == MAXIMUM_NEIGHBORS

from collections import defaultdict
from typing import Final

import numpy as np
import numpy.typing as npt
from pydantic import BaseModel, ConfigDict

from objectselector.objects.types import ObjectType
from objectselector.similarity.fingerprints import Fingerprint

MAXIMUM_DISTANCE: Final = 14
MAXIMUM_NEIGHBORS: Final = 12
MAXIMUM_ASPECT_RATIO: Final = 1.4
ROWS_PER_CHUNK: Final = 256
WORDS: Final = 2

type WordArray = npt.NDArray[np.uint64]


class Neighbor(BaseModel):
    """A look-alike object and how many of the 128 fingerprint bits differ."""

    model_config = ConfigDict(frozen=True)

    path: str
    distance: int


def hash_words(fingerprints: list[Fingerprint]) -> WordArray:
    raw = b"".join(bytes.fromhex(item.perceptual) for item in fingerprints)
    return np.frombuffer(raw, dtype=">u8").astype(np.uint64).reshape(-1, WORDS)


def distances(block: WordArray, everything: WordArray) -> npt.NDArray[np.int64]:
    differing = np.bitwise_xor(block[:, np.newaxis, :], everything[np.newaxis, :, :])
    return np.bitwise_count(differing).sum(axis=2, dtype=np.int64)


def nearest(paths: list[str], fingerprints: list[Fingerprint]) -> dict[str, list[Neighbor]]:
    """Finds, for each object, the closest look-alikes among objects of the same type."""
    words = hash_words(fingerprints)
    aspects = np.array([item.aspect for item in fingerprints], dtype=np.float64)
    found: dict[str, list[Neighbor]] = {}
    for start in range(0, len(paths), ROWS_PER_CHUNK):
        stop = min(start + ROWS_PER_CHUNK, len(paths))
        block = distances(words[start:stop], words)
        block[~aspect_block(aspects, start, stop)] = MAXIMUM_DISTANCE + 1
        for row in range(stop - start):
            block[row, start + row] = MAXIMUM_DISTANCE + 1
            close = np.flatnonzero(block[row] <= MAXIMUM_DISTANCE)
            ordered = close[np.argsort(block[row, close], kind="stable")][:MAXIMUM_NEIGHBORS]
            if ordered.size:
                found[paths[start + row]] = [
                    Neighbor(path=paths[index], distance=int(block[row, index])) for index in ordered
                ]
    return found


def aspect_block(aspects: npt.NDArray[np.float64], start: int, stop: int) -> npt.NDArray[np.bool_]:
    """Marks pairs whose trimmed sprites have similar proportions; very different shapes never count as alike."""
    ratios = aspects[start:stop, np.newaxis] / aspects[np.newaxis, :]
    return (ratios <= MAXIMUM_ASPECT_RATIO) & (ratios >= 1 / MAXIMUM_ASPECT_RATIO)


def find_neighbors(
    candidates: dict[str, ObjectType], fingerprints: dict[str, Fingerprint]
) -> dict[str, list[Neighbor]]:
    """Compares candidates type by type; callers pass one representative per variant group."""
    by_type: dict[ObjectType, list[str]] = defaultdict(list)
    for path, object_type in candidates.items():
        if path in fingerprints:
            by_type[object_type].append(path)
    found: dict[str, list[Neighbor]] = {}
    for paths in by_type.values():
        found.update(nearest(paths, [fingerprints[path] for path in paths]))
    return found

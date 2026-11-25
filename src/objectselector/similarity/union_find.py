from collections.abc import Iterable


class UnionFind:
    """Disjoint sets of string keys, used to merge objects that share any identifying trait."""

    def __init__(self, items: Iterable[str]) -> None:
        self.parents: dict[str, str] = {item: item for item in items}

    def find(self, item: str) -> str:
        root = item
        while self.parents[root] != root:
            root = self.parents[root]
        while self.parents[item] != root:
            self.parents[item], item = root, self.parents[item]
        return root

    def union(self, first: str, second: str) -> None:
        first_root, second_root = self.find(first), self.find(second)
        if first_root != second_root:
            self.parents[max(first_root, second_root)] = min(first_root, second_root)

    def union_all(self, items: list[str]) -> None:
        for item in items[1:]:
            self.union(items[0], item)

    def groups(self) -> list[list[str]]:
        members: dict[str, list[str]] = {}
        for item in self.parents:
            members.setdefault(self.find(item), []).append(item)
        return list(members.values())

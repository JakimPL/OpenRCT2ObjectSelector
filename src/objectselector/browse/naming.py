from typing import Final

FIRST_NAME_NUMBER: Final = 2


def free_name(name: str, taken: set[str]) -> str:
    """``name``, or ``name`` with the lowest number that makes it differ from every name in ``taken``, ignoring case."""
    lowered = {item.lower() for item in taken}
    number = FIRST_NAME_NUMBER
    candidate = name
    while candidate.lower() in lowered:
        candidate = f"{name} {number}"
        number += 1
    return candidate

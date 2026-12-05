from typing import Final

type Color = tuple[int, int, int]

HEX_DIGITS: Final = frozenset("0123456789abcdefABCDEF")
HEX_COLOR_LENGTH: Final = 7
HEX_PREFIX: Final = "#"
BLACK: Final[Color] = (0, 0, 0)


def parse_hex_color(text: str) -> Color | None:
    """Reads a color written as ``#RRGGBB``, the only form OpenRCT2 accepts in object files."""
    if len(text) != HEX_COLOR_LENGTH or not text.startswith(HEX_PREFIX) or not set(text[1:]) <= HEX_DIGITS:
        return None
    value = int(text[1:], 16)
    return (value >> 16) & 0xFF, (value >> 8) & 0xFF, value & 0xFF

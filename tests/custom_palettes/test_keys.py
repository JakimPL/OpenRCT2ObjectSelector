import pytest

from objectselector.custom_palettes.keys import (
    palette_identifier,
    palette_key,
    palette_reference,
    token_of_identifier,
    token_of_key,
)
from objectselector.objects.types import ObjectType

TOKEN = "0123456789abcdef0123456789abcdef"


def test_keys_and_identifiers_round_trip() -> None:
    assert token_of_key(palette_key(TOKEN)) == TOKEN
    assert token_of_identifier(palette_identifier(TOKEN)) == TOKEN
    assert palette_reference(TOKEN).object_type == ObjectType.WATER


@pytest.mark.parametrize(
    "key",
    [
        "json:rct2.water.wtrcyan",
        f"dat:{TOKEN}",
        "json:objectselector.water.short",
        f"json:objectselector.scenery_group.{TOKEN}",
        f"objectselector.water.{TOKEN}",
    ],
)
def test_other_keys_name_no_palette_of_yours(key: str) -> None:
    assert token_of_key(key) is None

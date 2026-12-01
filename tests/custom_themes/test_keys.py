import pytest

from objectselector.custom_themes.keys import (
    custom_key,
    group_identifier,
    is_token,
    new_token,
    token_of,
    token_of_identifier,
)

TOKEN = "0123456789abcdef0123456789abcdef"


def test_new_tokens_are_valid_and_distinct() -> None:
    tokens = {new_token() for _ in range(100)}
    assert len(tokens) == 100
    assert all(is_token(token) for token in tokens)


def test_keys_and_identifiers_round_trip() -> None:
    assert token_of(custom_key(TOKEN)) == TOKEN
    assert token_of_identifier(group_identifier(TOKEN)) == TOKEN


@pytest.mark.parametrize(
    "key", ["json:rct2.scenery_group.scgtrees", "custom:", "custom:not-a-token", f"dat:{TOKEN}", f"custom:{TOKEN}0"]
)
def test_other_keys_name_no_theme_of_yours(key: str) -> None:
    assert token_of(key) is None


@pytest.mark.parametrize(
    "identifier",
    ["rct2.scenery_group.scgtrees", "objectselector.scenery_group.short", f"someone.scenery_group.{TOKEN}"],
)
def test_other_groups_were_not_exported_by_the_selector(identifier: str) -> None:
    assert token_of_identifier(identifier) is None

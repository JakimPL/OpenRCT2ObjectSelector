from objectselector.tokens import is_token, new_token


def test_new_tokens_are_valid_and_distinct() -> None:
    tokens = {new_token() for _ in range(100)}
    assert len(tokens) == 100
    assert all(is_token(token) for token in tokens)


def test_other_text_is_no_token() -> None:
    assert not is_token("0123456789ABCDEF0123456789ABCDEF")
    assert not is_token("short")

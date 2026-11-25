from objectselector.formats.park.hashing import FNV_OFFSET, FNV_PRIME, WORD_MASK, fnv1a_words


def test_empty_input_is_the_offset_basis() -> None:
    assert fnv1a_words(b"") == FNV_OFFSET.to_bytes(8, "little")


def test_partial_word_is_zero_padded() -> None:
    expected = ((FNV_OFFSET ^ 0x0201) * FNV_PRIME) & WORD_MASK
    assert fnv1a_words(b"\x01\x02") == expected.to_bytes(8, "little")
    assert fnv1a_words(b"\x01\x02") == fnv1a_words(b"\x01\x02\x00\x00\x00\x00\x00\x00")


def test_words_are_processed_in_order() -> None:
    assert fnv1a_words(bytes(range(16))) != fnv1a_words(bytes(range(8, 16)) + bytes(range(8)))

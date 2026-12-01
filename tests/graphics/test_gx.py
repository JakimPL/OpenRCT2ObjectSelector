import struct

import numpy as np
import pytest

from objectselector.errors import CorruptChunkError
from objectselector.graphics.gx import ElementFlag, read_gx, read_split_archive, write_gx
from objectselector.graphics.sprite import Sprite
from tests.builders import ELEMENT, RLE_FLAGS, encode_rle_rows, image_table


def test_decodes_rle_sprite_runs() -> None:
    rows = [[(1, bytes([10, 11]))], [(0, bytes([12])), (2, bytes([13]))]]
    archive = read_gx(image_table([(encode_rle_rows(rows), 3, 2, 4, 5, RLE_FLAGS)]))
    sprite = archive.sprite(0)
    np.testing.assert_array_equal(sprite.pixels, [[0, 10, 11], [12, 0, 13]])
    assert (sprite.x_offset, sprite.y_offset) == (4, 5)
    assert sprite.opaque_pixel_count == 4


def test_rle_runs_past_the_width_are_clipped() -> None:
    archive = read_gx(image_table([(encode_rle_rows([[(1, bytes([10, 11, 12]))]]), 2, 1, 0, 0, RLE_FLAGS)]))
    np.testing.assert_array_equal(archive.sprite(0).pixels, [[0, 10]])


def test_palette_entries_decode_as_empty() -> None:
    archive = read_gx(image_table([(bytes(9), 3, 1, 10, 0, int(ElementFlag.PALETTE))]))
    assert archive.sprite(0).is_empty
    assert archive.sprite(0).width == 0


def test_short_raw_data_is_padded() -> None:
    archive = read_gx(image_table([(bytes([7]), 2, 1, 0, 0, 1)]))
    np.testing.assert_array_equal(archive.sprites()[0].pixels, [[7, 0]])


def test_declared_data_size_pads_the_archive() -> None:
    table = struct.pack("<II", 1, 4) + ELEMENT.pack(0, 2, 2, 0, 0, 1, 0)
    assert read_gx(table).sprite(0).is_empty


def test_corrupt_rle_raises() -> None:
    with pytest.raises(CorruptChunkError):
        read_gx(image_table([(struct.pack("<H", 40), 1, 1, 0, 0, RLE_FLAGS)])).sprite(0)


def test_split_archive_uses_separate_headers() -> None:
    headers = ELEMENT.pack(0, 1, 1, 0, 0, 1, 0) + ELEMENT.pack(1, 1, 1, 0, 0, 1, 0)
    archive = read_split_archive(headers, bytes([5, 6]))
    assert len(archive) == 2
    assert int(archive.sprite(1).pixels[0, 0]) == 6


def test_written_tables_read_back() -> None:
    sprites = (
        Sprite(pixels=np.array([[0, 5, 6], [7, 0, 8]], dtype=np.uint8), x_offset=-3, y_offset=4),
        Sprite(pixels=np.full((4, 2), 9, dtype=np.uint8), x_offset=0, y_offset=0),
    )
    archive = read_gx(write_gx(sprites))
    assert len(archive) == 2
    for index, sprite in enumerate(sprites):
        read = archive.sprite(index)
        assert np.array_equal(read.pixels, sprite.pixels)
        assert (read.x_offset, read.y_offset) == (sprite.x_offset, sprite.y_offset)

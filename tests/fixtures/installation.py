import json
import zipfile
from pathlib import Path

import pytest

from objectselector.paths import CacheLayout, DataLayout, OpenRCT2Layout, RCT2Layout
from objectselector.settings.model import Settings
from tests.builders import RawImage, dat_file, descriptor_bytes, raw_image_table, string_table

TREE_IMAGE = RawImage(width=2, height=1, pixels=bytes([20, 243]), x_offset=0, y_offset=0)


def small_scenery_dat(name: str, flags: int) -> bytes:
    header = bytearray(0x1C)
    header[6:10] = flags.to_bytes(4, "little")
    header[10] = 40
    group = descriptor_bytes(0x07, "SCGTREES", 1)
    body = bytes(header) + string_table({0: f"{name}\x01 tree"}) + group + raw_image_table([TREE_IMAGE] * 4)
    return dat_file(descriptor_bytes(0x01, name, 5), body)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    user = tmp_path / "OpenRCT2"
    install = tmp_path / "install"
    game = tmp_path / "RCT2"
    (user / "object" / "pack").mkdir(parents=True)
    (install / "data" / "object" / "rct2").mkdir(parents=True)
    (game / "Data").mkdir(parents=True)
    (game / "ObjData").mkdir()
    (game / "Data" / "g1.dat").write_bytes(raw_image_table([TREE_IMAGE]))
    (user / "object" / "TREE1.DAT").write_bytes(small_scenery_dat("TREE1", (1 << 3) | (1 << 10)))
    (user / "object" / "pack" / "BROKEN.DAT").write_bytes(b"<!DOCTYPE html>")
    (user / "object" / "notes.txt").write_text("ignored", encoding="utf-8")
    manifest = {
        "id": "a.scenery_wall.fence",
        "objectType": "scenery_wall",
        "authors": ["Someone"],
        "originalId": "00000003|FENCE1  |00000000",
        "strings": {"name": {"en-GB": "Fence"}},
        "properties": {"hasPrimaryColour": True, "height": 8},
        "images": ["$G1[0]", "$G1[0]"],
    }
    with zipfile.ZipFile(user / "object" / "fence.parkobj", "w") as archive:
        archive.writestr("object.json", json.dumps(manifest))
    group = {
        "id": "rct2.scenery_group.scgtrees",
        "objectType": "scenery_group",
        "properties": {"entries": ["TREE1", "a.scenery_wall.fence", 5]},
        "images": ["$G1[0]", "$G1[0]"],
    }
    (install / "data" / "object" / "rct2" / "scgtrees.json").write_text(json.dumps(group), encoding="utf-8")
    return Settings(
        openrct2=OpenRCT2Layout(user_directory=user, install_directory=install),
        rct2=RCT2Layout(game_directory=game),
        rct1=None,
        cache=CacheLayout(cache_directory=tmp_path / "cache"),
        data=DataLayout(data_directory=tmp_path / "data"),
    )

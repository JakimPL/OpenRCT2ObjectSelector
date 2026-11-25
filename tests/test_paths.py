from pathlib import Path

from objectselector.paths import OpenRCT2Layout, RCT1Layout


def test_landscape_path_places_bare_names(tmp_path: Path) -> None:
    layout = OpenRCT2Layout(user_directory=tmp_path, install_directory=tmp_path)
    assert layout.landscape_path(Path("Mine")) == tmp_path / "landscape" / "Mine.park"
    assert layout.landscape_path(tmp_path / "x.park") == tmp_path / "x.park"
    assert layout.default_template == tmp_path / "landscape" / "Empty.park"
    assert layout.fonts_file == tmp_path / "data" / "fonts.dat"


def test_csg_files_need_both_header_and_data(tmp_path: Path) -> None:
    (tmp_path / "Data").mkdir()
    (tmp_path / "Data" / "CSG1.DAT").write_bytes(b"")
    layout = RCT1Layout(game_directory=tmp_path)
    assert layout.csg_files is None
    (tmp_path / "RCTdeluxe_install" / "Data").mkdir(parents=True)
    (tmp_path / "RCTdeluxe_install" / "Data" / "CSG1I.DAT").write_bytes(b"")
    assert layout.csg_files == (tmp_path / "RCTdeluxe_install" / "Data" / "CSG1I.DAT", tmp_path / "Data" / "CSG1.DAT")

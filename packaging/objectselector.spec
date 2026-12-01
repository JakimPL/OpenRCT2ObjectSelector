from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

from objectselector.paths import WEB_BUILD_DIRECTORY

APP_NAME = "ObjectSelector"

if not (WEB_BUILD_DIRECTORY / "index.html").is_file():
    raise SystemExit("The editor's web page is missing. Run `just web` before bundling.")

# Uvicorn chooses its event loop, protocol and lifespan modules by name at run time, out of the analysis' sight.
# The version comes from the package metadata, which PyInstaller leaves out unless asked.
analysis = Analysis(
    [str(Path(SPECPATH) / "launcher.py")],
    datas=collect_data_files("objectselector") + copy_metadata("openrct2objectselector"),
    hiddenimports=collect_submodules("uvicorn"),
    excludes=["tkinter"],
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    console=True,
    icon=str(Path(SPECPATH) / "icon.ico"),
)
COLLECT(exe, analysis.binaries, analysis.datas, name=APP_NAME)

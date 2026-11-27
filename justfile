set default-list := true
set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

[group("setup")]
install:
    uv sync
    npm --prefix web ci
    uv run pre-commit install --hook-type pre-commit --hook-type pre-push

[group("web")]
web:
    npm --prefix web run build

[group("web")]
web-check:
    npm --prefix web run check

[group("release")]
bundle: web
    uv run --group bundle pyinstaller packaging/objectselector.spec --noconfirm --clean
    $version = uv run python -c "from objectselector import __version__; print(__version__)"; Compress-Archive -Path dist/ObjectSelector -DestinationPath "dist/ObjectSelector-$version-windows.zip" -Force

[group("release")]
icon:
    uv run python scripts/make_icon.py --ico packaging/icon.ico --png web/public/icon.png --png-size 32

[group("app")]
start *options:
    uv run objectselector start {{ options }}

[group("app")]
prepare:
    uv run objectselector index
    uv run objectselector group

[group("app")]
serve *options:
    uv run objectselector serve {{ options }}

[group("quality")]
format:
    uv run isort src tests
    uv run black src tests

[group("quality")]
lint:
    uv run isort --check-only src tests
    uv run black --check src tests
    uv run pylint src
    uv run mypy

[group("quality")]
test:
    uv run pytest -n auto

[group("quality")]
test-integration:
    uv run pytest -m integration

[group("quality")]
coverage:
    uv run pytest --cov --cov-report=term-missing

[group("quality")]
check: lint coverage

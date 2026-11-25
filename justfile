set default-list := true

[group("setup")]
install:
    uv sync
    uv run pre-commit install --hook-type pre-commit --hook-type pre-push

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

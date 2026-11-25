# Guidelines

## Workflow

1. Run `just format`, then `just check` after each change. `just check` runs the linters, the type checker and the tests with coverage.
1. The pre-commit hooks in `.pre-commit-config.yaml` enforce the same checks on each commit and run the tests on each push.
1. Validate types with `mypy` in strict mode.

## General

1. Keep code modularized around clear ownership boundaries.
1. If a function has several meaningful steps, split them into helpers with one clear responsibility.
1. Prefer subpackages over large modules or a flat directory structure.
1. Do not abbreviate variable names. Use `note`, not `n`.
1. Avoid hardcoded semantic values. Prefer `Final` constants, and move them to a shared module when the concept is reused.
1. Restrict default values to parameters that are rarely changed, such as a seed. Declare each such default as a top-level `Final` constant.
1. Be cautious about optional parameters. Values the logic relies on, including configuration instances, are required.
1. Separate function options with `*`. Choose positional arguments intentionally.
1. Be explicit about type expectations. Avoid dynamic `getattr` or `hasattr`.
1. Prefer protocols over inheritance.
1. Prefer `match` statements over long `isinstance` chains, and for enumeration handling.
1. Prefer computed properties over stored booleans. A boolean derived from existing state is a `@property` (or a `@computed_field` on a Pydantic model).
1. Use `pathlib.Path` instead of `os.path`.
1. Define the file layout in one `paths.py` module instead of resolving `Path(__file__)` across the codebase.
1. Avoid the _tramp data_ antipattern.
1. Keep internal APIs, configs and data shapes free of backward-compatibility layers unless they are explicitly requested.

## Shared ownership

1. General-purpose helpers belong in shared modules, not inside feature modules.
1. Import a helper directly from the module that owns its implementation. Avoid re-export modules.
1. `__init__` exposes only what lives inside its own tree.
1. Before adding a helper, search the repository for existing logic.
1. If new code duplicates existing logic, extract the shared rule first and make both call sites use it.
1. Wrap an external command-line tool or third-party library behind a typed interface in the module that owns that boundary.

## Type hints

1. Specify all input and return types in function signatures, including `None`.
1. Fill generic types. Use `dict[str, int]`, not a bare `dict`.
1. Avoid `Any` and `object` unless the boundary genuinely accepts arbitrary data.
1. Do not cast or silence type errors unless the boundary is an untyped or mistyped third-party API.
1. Use modern built-in generics and union syntax: `dict[str, int]`, `tuple[int, ...]`, `X | None`.

## Error handling

1. Let failures crash unless the code can recover meaningfully.
1. Handle errors at the execution boundary when possible.
1. Do not add `try`/`except` blocks that only repackage failures.
1. Bare `except` and `except Exception` are forbidden.
1. An error handling block covers only the code that can fail, unless there is a valid reason.

## Models

1. Prefer Pydantic models for validated or serialized data.
1. Use `frozen` when instances are not meant to change.
1. Dataclasses are acceptable for small internal state objects that are neither serialized nor validated.

## Messages

1. Write every message addressed to a user in plain American English, for regular users rather than developers.
1. Keep messages in one place, so they can be translated.

## Documentation

1. Explain the intention of a class or function and the context it is used in.
1. Write American English throughout: prose, docstrings, comments and identifiers.
1. State functionality in positive terms. Describe what a class or function does, not what it avoids, omits or no longer does. Negative phrasing is reserved for contracts: `Raises:` clauses, precondition bounds and documented edge-case returns.
1. Justify arbitrary choices in docstrings, framed by what the choice achieves.
1. Avoid code comments. They are acceptable for tensor shapes, third-party API quirks and non-obvious invariants.
1. Avoid comments and docstrings that restate the code, and use clear names instead of explanatory comments.
1. Do not use comments or docstrings to record changes or progress.
1. Do not write module docstrings.

## Tests

1. Test files mirror the ownership of the code they exercise.
1. When functionality moves between packages, move its direct unit tests in the same change.
1. Parametrize test functions that share a body, using a test case dataclass.
1. Use a test scenario suite class for a multi-step scenario: a series of functions with assertions.
1. Prefer fixtures over factories, and define shared fixtures in an appropriate place.
1. A shipped value is a choice, not a contract. Test behavior instead: validation bounds, serialization round-trips and invariants.
1. Unit tests may mock system boundaries (file I/O, external services, IPC channels), but not the domain logic under test. Integration tests exercise real computation pipelines against real or synthetically built data.
1. When a test expectation diverges from the production code, determine which one is wrong before acting. Never silently delete or weaken a test to make it pass.

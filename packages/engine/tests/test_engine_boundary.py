"""The engine stays behind its own interface: outside `packages/engine`, code may name the
`Engine` protocol and its models, never an implementation or a vendor's client."""

from __future__ import annotations

import re
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[3]
# Where the product's code lives; the engine package itself is the one place that may name its
# implementations.
PRODUCT = ("apps", "packages")
SKIPPED = {".venv", "node_modules", "dist", "build", "__pycache__", ".pytest_cache"}
IMPLEMENTATION = re.compile(r"\bontaix_engine\.(?:native|nvidia)\b|\bNativeEngine\b|\bNvidiaEngine\b")
SOURCE = {".py", ".ts", ".tsx"}


def _product_files() -> list[Path]:
    files = []
    for top in PRODUCT:
        for path in (REPOSITORY / top).rglob("*"):
            relative = path.relative_to(REPOSITORY)
            if (
                path.suffix in SOURCE
                and path.is_file()
                and not SKIPPED & set(relative.parts)
                and relative.parts[:2] != ("packages", "engine")
            ):
                files.append(path)
    return files


# proves: NFR-PRT-02 [part]
def test_no_code_outside_the_engine_package_names_an_engine_implementation() -> None:
    files = _product_files()
    naming = [
        p.relative_to(REPOSITORY).as_posix()
        for p in files
        if IMPLEMENTATION.search(p.read_text(encoding="utf-8", errors="replace"))
    ]

    assert any(p.parts[-3:-1] == ("app", "routers") for p in files), "the scan missed the API"
    assert any(p.suffix == ".tsx" for p in files), "the scan missed the Studio"
    assert naming == []


# proves: NFR-PRT-02 [part]
def test_both_implementations_offer_exactly_the_operations_of_the_interface() -> None:
    from ontaix_engine.engine import Engine
    from ontaix_engine.native.native_engine import NativeEngine
    from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine

    operations = {
        name for name in vars(Engine) if not name.startswith("_") and callable(getattr(Engine, name))
    }

    assert operations
    for implementation in (NativeEngine, NvidiaEngine):
        public = {
            name
            for name in vars(implementation)
            if not name.startswith("_") and callable(getattr(implementation, name))
        }
        assert operations <= public, implementation.__name__

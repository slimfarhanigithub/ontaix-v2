"""The API the application serves against `contracts/openapi.yaml` and `contracts/events.yaml`.

Every operation the application serves under its `/api` base is an operation of the OpenAPI
contract, and every version 2 operation the contract assigns to wave 0 is served. Every event
type the application writes to the outbox is a channel of the event catalogue. Path parameters
are compared by position, since the contract names them in camel case and the code in snake case.
"""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path

import yaml

from app.main import app

CONTRACTS = Path(
    os.environ.get("ONTAIX_CONTRACTS_DIR") or Path(__file__).resolve().parents[3] / "contracts"
)
APP = Path(__file__).resolve().parents[1] / "app"
API_BASE = "/api"
HTTP_METHODS = {"get", "put", "post", "patch", "delete"}
# Probes of the container platform, outside the `/api` base the contract describes.
PROBES = {("get", "/healthz")}
SERVED_WAVES = {"W0"}


def _operation(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "{}", path)


def _contract_operations() -> dict[tuple[str, str], dict]:
    document = yaml.safe_load((CONTRACTS / "openapi.yaml").read_text(encoding="utf-8"))
    return {
        (method, _operation(path)): operation
        for path, operations in document["paths"].items()
        for method, operation in operations.items()
        if method in HTTP_METHODS
    }


def _served_operations() -> set[tuple[str, str]]:
    return {
        (method, path)
        for path, operations in app.openapi()["paths"].items()
        for method in operations
        if method in HTTP_METHODS
    }


# proves: US-147/C1 NFR-PRT-03
def test_every_operation_the_api_serves_is_in_the_openapi_contract() -> None:
    contract = _contract_operations()
    served = _served_operations() - PROBES
    outside_base = sorted(op for op in served if not op[1].startswith(f"{API_BASE}/"))
    unknown = sorted(
        (method, path)
        for method, path in served
        if (method, _operation(path.removeprefix(API_BASE))) not in contract
    )

    assert len(served) > 50
    assert outside_base == []
    assert unknown == []


# proves: US-147/C1 NFR-PRT-03
def test_every_version_2_operation_of_the_served_waves_is_served() -> None:
    served = {
        (method, _operation(path.removeprefix(API_BASE))) for method, path in _served_operations()
    }
    planned = {
        key
        for key, operation in _contract_operations().items()
        if key[1].startswith("/v2/") and operation.get("x-wave") in SERVED_WAVES
    }

    assert planned
    assert sorted(planned - served) == []


# proves: US-147/C1 NFR-PRT-03
def test_every_event_the_api_writes_to_the_outbox_is_in_the_event_catalogue() -> None:
    catalogue = yaml.safe_load((CONTRACTS / "events.yaml").read_text(encoding="utf-8"))
    addresses = {
        channel["address"].removeprefix("ontaix.{tenantId}.")
        for channel in catalogue["channels"].values()
        if channel["address"].startswith("ontaix.{tenantId}.")
    }
    emitted, unresolved = _emitted_event_types()

    assert unresolved == []
    assert len(emitted) > 10
    assert sorted(emitted - addresses) == []


def _emitted_event_types() -> tuple[set[str], list[str]]:
    """The event types passed to `outbox_service.emit`, read from the source of the application.

    An event type is a string literal, a module constant, or a parameter of a function whose
    callers pass a literal or a constant. Anything else is returned as unresolved.
    """
    modules = {path: ast.parse(path.read_text(encoding="utf-8")) for path in APP.rglob("*.py")}
    constants = {
        path: {
            target.id: node.value.value
            for node in tree.body
            if isinstance(node, ast.Assign)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
            for target in node.targets
            if isinstance(target, ast.Name)
        }
        for path, tree in modules.items()
    }
    emitted: set[str] = set()
    unresolved: list[str] = []
    forwarded: list[tuple[str, int]] = []

    def resolve(arg: ast.expr | None, path: Path, function: ast.AST | None) -> None:
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            emitted.add(arg.value)
        elif isinstance(arg, ast.Name) and arg.id in constants[path]:
            emitted.add(constants[path][arg.id])
        elif (
            isinstance(arg, ast.Name)
            and isinstance(function, ast.FunctionDef | ast.AsyncFunctionDef)
            and arg.id in [a.arg for a in function.args.args]
        ):
            forwarded.append((function.name, [a.arg for a in function.args.args].index(arg.id)))
        else:
            unresolved.append(f"{path.name}: {ast.unparse(arg) if arg else 'no event type'}")

    for path, tree in modules.items():
        for function in ast.walk(tree):
            if not isinstance(function, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            for call in ast.walk(function):
                if (
                    isinstance(call, ast.Call)
                    and isinstance(call.func, ast.Attribute)
                    and call.func.attr == "emit"
                    and isinstance(call.func.value, ast.Name)
                    and call.func.value.id == "outbox_service"
                ):
                    resolve(_argument(call, 3, "event_type"), path, function)

    for name, index in forwarded:
        callers = [
            (path, call)
            for path, tree in modules.items()
            for call in ast.walk(tree)
            if isinstance(call, ast.Call)
            and (
                (isinstance(call.func, ast.Name) and call.func.id == name)
                or (isinstance(call.func, ast.Attribute) and call.func.attr == name)
            )
        ]
        if not callers:
            unresolved.append(f"{name}: no caller")
        for path, call in callers:
            resolve(_argument(call, index, "event_type"), path, None)
    return emitted, unresolved


def _argument(call: ast.Call, index: int, keyword: str) -> ast.expr | None:
    if len(call.args) > index:
        return call.args[index]
    return next((k.value for k in call.keywords if k.arg == keyword), None)

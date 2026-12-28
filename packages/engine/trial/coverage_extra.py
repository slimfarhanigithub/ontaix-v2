"""Additional expressibility checks for common misses, independent of proposal selection."""

from __future__ import annotations

KEYS = {30: (4, 22, 24, 27, 35), 31: (9,)}


def controls() -> dict:
    maple = ["eq", "area", ["place", "Maple"]]
    juniper = ["eq", "area", ["place", "Juniper"]]
    slate = ["eq", "area", ["place", "Slate"]]
    checked = ["count_if", ["eq", "status", ["state", "K"]]]
    return {
        4: dict(
            steps=[
                [
                    "group",
                    ["entity", "day"],
                    {"v0": ["count_if", maple], "v1": ["count_if", juniper], "v2": ["count_if", slate]},
                ],
                ["filter", ["eq", "v2", 0]],
                ["window", ["entity"], {"v3": ["range", -1, -1, ["sum", "v0"]]}],
                ["filter", ["and", ["gt", "v1", 0], ["gt", "v3", 0]]],
            ],
            result=["distinct", "entity"],
        ),
        22: dict(
            steps=[
                ["window", ["entity"], {"v0": ["row", "asc"], "v1": ["row", "desc"]}],
                [
                    "group",
                    ["entity"],
                    {
                        "v2": ["min", "day"],
                        "v3": ["max", ["if", ["eq", "v0", 1], "area"]],
                        "v4": ["max", ["if", ["eq", "v1", 1], "area"]],
                    },
                ],
                ["window", ["v2", "v3"], {"v5": ["count"]}],
                ["group", ["v2", "v3", "v4"], {"v6": ["max", "v5"], "v7": ["count"]}],
                ["group", ["v2", "v3"], {"v8": ["max", "v6"], "v9": ["sum", ["pairs", "v7"]]}],
            ],
            result=["sum", ["sub", ["pairs", "v8"], "v9"]],
        ),
        24: dict(
            steps=[
                [
                    "group",
                    ["day"],
                    {"v0": ["sum", ["if", juniper, "units", 0]], "v1": ["sum", ["if", slate, "units", 0]]},
                ],
                ["filter", ["gt", "v0", "v1"]],
                ["window", [], {"v2": ["day_run"]}],
                ["group", ["v2"], {"v3": ["count"]}],
                ["group", [], {"v4": ["max", "v3"]}],
            ],
            result=["sum", "v4"],
        ),
        27: dict(
            steps=[
                ["window", ["entity"], {"v0": ["range", 1, 3, checked]}],
                ["window", ["entity", "area"], {"v1": ["range", 1, 3, checked]}],
                ["filter", ["eq", "status", ["state", "C"]]],
            ],
            result=["sum", ["sub", "v0", "v1"]],
        ),
        # Deduplicate the date first. An entity contributes on its last active
        # date in the window, so daily contributions are mutually exclusive.
        35: dict(
            steps=[
                ["group", ["area", "entity", "day"], {"v0": ["count"]}],
                [
                    "window",
                    ["area", "entity"],
                    {"v1": ["range", 1, 1, ["count"]], "v2": ["range", 1, 2, ["count"]]},
                ],
                [
                    "window",
                    ["area"],
                    {
                        "v3": ["range", 0, 0, ["count"]],
                        "v4": ["range", -1, -1, ["count_if", ["eq", "v1", 0]]],
                        "v5": ["range", -2, -2, ["count_if", ["eq", "v2", 0]]],
                    },
                ],
                ["group", [], {"v6": ["max", ["add", "v3", ["add", "v4", "v5"]]]}],
            ],
            result=["sum", "v6"],
        ),
        9: dict(
            grain="detail",
            steps=[
                ["window", ["entity"], {"v0": ["min", ["if", ["eq", "status", ["state", "T"]], "day"]]}],
                ["derive", {"v1": ["days", "day", "v0"]}],
                ["filter", ["and", ["eq", "status", ["state", "F"]], ["ge", "v1", 1], ["le", "v1", 7]]],
            ],
            result=["sum", "units"],
        ),
    }

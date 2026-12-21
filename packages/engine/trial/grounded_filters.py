"""An experimental, conservative filter vocabulary for the one-call typed candidate.

Every eligible question still gets both operation families and both refusal forms.
English lexical evidence can be incomplete or ambiguous. Refuse on disagreement,
never strip an unsupported condition from a proposed query and execute the rest.
"""

from __future__ import annotations

import re

from ontaix_engine.analytics.coverage import _mentions, _named, _unquoted
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.provider_json import decode_response
from trial import bound_path
from trial.candidate_adapter import Decision
from trial.integer_policy import envelope

_AMOUNT = re.compile(
    r"\b(?:how many|how much|number of|count of|total|sum|combined)\s+"
    r"(?:(?:the|of|all|signed|net|combined|overall)\s+)*"
)


def _report(text: str, r: Release) -> str | None:
    """Only specialize direct aggregate phrases. Leave ambiguous output choices open."""
    e = r.detail if isinstance(r, RelatedRelease) else r
    fields = {"units": e.fields[4], "cents": e.fields[5]}
    if isinstance(r, RelatedRelease):
        fields["parent"] = r.parent_fields[2]
    first = _AMOUNT.search(text)
    if first is None or first.group().startswith(("number of", "count of")):
        return None
    tail = text[first.end() :]
    matches = set()
    for role, field in fields.items():
        if role in {"cents", "parent"} and first.group().startswith("how many"):
            continue
        name = field.replace("_", " ")
        base = name.removesuffix(" cents")
        terms = {name, base}
        if name.endswith(" cents"):
            terms.update((base + " amount", base + " in cents"))
        if any(re.match(re.escape(term) + r"s?\b", tail) for term in terms):
            matches.add(role)
    return next(iter(matches)) if len(matches) == 1 else None


def _state(text: str, label: str) -> bool:
    """Include ordinary event inflections such as filed/filing or started/starting."""
    word = label.casefold().replace("_", " ")
    variants = {word}
    if word.endswith("ed") and len(word) > 3:
        base = word[:-2]
        variants.update([base, base + "e", base + "ing"])
    return any(_mentions(text, w) for w in variants)


def _quoted_states(question: str, r: Release) -> set[str]:
    e = r.detail if isinstance(r, RelatedRelease) else r
    lookup = {name.casefold(): code for name, code in e.states}
    words = set(e.fields[6].split("_")[-1:]) | {"note", "text", "contains", "containing", "substring"}
    codes = {
        code
        for _, code in e.states
        if re.search(r"""\b(?:status|code|state)\s+["']?""" + re.escape(code) + r"\b", question, re.I)
    }

    for m in re.finditer(r"""(?<!\w)["'‘“]([^"'‘’“”]+)["'’”](?!\w)""", question):
        label = m[1].casefold()
        prefix = question[: m.start()].casefold().replace("_", " ")
        if label in lookup and not any(_mentions(prefix, w) for w in words):
            codes.add(lookup[label])
    return codes


_LITERAL = r"[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)"
_OPS = {
    "at least": "ge",
    "at most": "le",
    "more than": "gt",
    "over": "gt",
    "above": "gt",
    "under": "lt",
    "below": "lt",
    "less than": "lt",
    "exactly": "eq",
}


def _row_limits(text: str, r: Release) -> dict[str, tuple[str, int]]:
    e = r.detail if isinstance(r, RelatedRelease) else r
    limits = {}
    for role, field in zip(("units", "cents"), e.fields[4:6], strict=True):
        label = re.escape(field.replace("_", " ").removesuffix(" cents").removesuffix("s")) + r"s?\b"
        tests = set()
        for m in re.finditer(r"\b(negative|positive|zero)\s+" + label, text):
            tests.add(({"negative": "lt", "positive": "gt", "zero": "eq"}[m[1]], 0))
        pattern = r"\b(" + "|".join(_OPS) + r")\s+(" + _LITERAL + r")\s+" + label
        for match in re.finditer(pattern, text):
            tests.add((_OPS[match[1]], int(match[2].replace(",", ""))))
        if len(tests) == 1:
            limits[role] = tests.pop()
    return limits


def _specialize(question: str, r: Release, schema: dict) -> str | None:
    e = r.detail if isinstance(r, RelatedRelease) else r
    places = {"area": e.permitted_areas}
    columns = [e.fields[7]]
    if isinstance(r, RelatedRelease):
        places["region"] = r.permitted_zones
        columns.append(r.parent_fields[3])
    text = _unquoted(question, *columns)
    labels = _named(text, [v for values in places.values() for v in values])
    allowed = {
        role: [v for v in choices if v.casefold().replace("_", " ") in labels]
        for role, choices in places.items()
    }
    quoted = _quoted_states(question, r)
    allowed["status"] = [code for label, code in e.states if code in quoted or _state(text, label)]
    note_words = set(re.findall(r"\w+", e.flag.casefold().replace("_", " "))) - set(e.item.casefold().split())
    note_words.update(e.fields[6].split("_")[-1:])
    flag = any(_mentions(text, w) for w in note_words)
    numeric_text = re.sub(
        r"\b(?:return(?:ing)?|report|use|give|show)\s+(?:0|zero)\b(?=\s+(?:if|when|for)\b)", " ", text
    )
    for name, _ in e.states:
        numeric_text = re.sub(r"(?<!\w)" + re.escape(name.casefold()) + r"(?!\w)", " ", numeric_text)
    sign = bool(
        re.search(r"\b(?:negative|positive|zero|nonzero|nonnegative|nonpositive|loss|gain)\b", numeric_text)
    )
    number = sign or bool(
        re.search(
            r"\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|"
            r"fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|"
            r"ninety|hundred|thousand|million|billion)\b",
            numeric_text,
        )
    )
    order = bool(re.search(r"\b(?:first|last|earliest|latest|initial|final|most recent)\b", text))

    options = {
        k: v["properties"]
        for item in schema["oneOf"]
        for k, v in item["properties"].items()
        if k in {"rows", "compare"}
    }
    rows, compare = options["rows"], options["compare"]
    result = _report(text, r)
    if result:
        rows["report"] = {"enum": [result]}
    # The grammar reuses one operand object on both sides. Check each on replay too.
    for fields in [rows, compare["left"]["properties"], compare["right"]["oneOf"][0]["properties"]]:
        for key in list(fields):
            if key in allowed:
                if not allowed[key]:
                    del fields[key]
                elif fields is rows:
                    fields[key]["items"] = {"enum": allowed[key]}
                else:
                    fields[key] = {"enum": allowed[key]}
            elif key in ("units", "cents") and not number:
                del fields[key]
            elif (
                (key == "pick" and not order) or (key == "flag" and not flag) or (key == "sign" and not sign)
            ):
                del fields[key]
    # Restrict explicit integer thresholds without interpreting dates or decimal fragments.
    values = {
        int(m[0].replace(",", ""))
        for m in re.finditer(r"(?<![\w.,])" + _LITERAL + r"(?!\w|[.,]\d)", numeric_text)
    }
    if sign:
        values.add(0)
    if 0 < len(values) <= 16:
        for role in ("units", "cents"):
            if role in rows:
                rows[role]["prefixItems"][1] = {"enum": sorted(values)}
        compare["right"]["oneOf"][1] = {"enum": sorted(values | {0})}
    for key, (op, n) in _row_limits(numeric_text, r).items():
        if key in rows and result != "parent":
            rows[key] = dict(rows[key], prefixItems=[{"enum": [op]}, {"enum": [n]}])
            schema["oneOf"][0]["properties"]["rows"]["required"].append(key)
    return result


def request(question: str, release: Release) -> dict:
    r = _checked(release)
    packet = bound_path.request(question, r)
    result = _specialize(question, r, packet["response_schema"])
    hint = "\nOnly include filters explicitly supported by the question. Leave all other conditions absent."
    if result:
        hint += f" For a direct total the requested report is {result}."
    packet["messages"][0]["content"] += hint
    return packet


def _allowed(spec: dict, fields: dict) -> bool:
    # The underlying admitted, strictly typed proposal already guarantees the value shapes.
    for k, v in spec.items():
        if k not in fields:
            return False
        field = fields[k]
        if "enum" in field and v not in field["enum"]:
            return False
        if "prefixItems" in field:
            for item, part in zip(v, field["prefixItems"], strict=True):
                if "enum" in part and item not in part["enum"]:
                    return False
        if "items" in field and not set(v) <= set(field["items"]["enum"]):
            return False
    return True


def decide(question: str, response: object, release: Release) -> Decision:
    r = _checked(release)
    choice = bound_path.decide(question, response, r)
    if choice.sql is None:
        return choice
    assert isinstance(response, dict)
    raw, _ = envelope(response)
    assert raw is not None
    data = decode_response(raw)
    schema = request(question, r)["response_schema"]
    if "rows" in data:
        fields = schema["oneOf"][0]["properties"]["rows"]["properties"]
        required = schema["oneOf"][0]["properties"]["rows"]["required"]
        allowed = set(required) <= set(data["rows"]) and _allowed(data["rows"], fields)
        codes = set(data["rows"].get("status", []))
    else:
        fields = schema["oneOf"][1]["properties"]["compare"]["properties"]
        spec = data["compare"]
        allowed = _allowed(spec["left"], fields["left"]["properties"])
        if isinstance(spec["right"], dict):
            allowed = allowed and _allowed(spec["right"], fields["right"]["oneOf"][0]["properties"])
        elif "enum" in fields["right"]["oneOf"][1]:
            allowed = allowed and spec["right"] in fields["right"]["oneOf"][1]["enum"]
        codes = {
            side["status"]
            for side in (spec["left"], spec["right"])
            if isinstance(side, dict) and "status" in side
        }
    allowed = allowed and _quoted_states(question, r) <= codes
    return choice if allowed else Decision("blocked", True, choice.digest)

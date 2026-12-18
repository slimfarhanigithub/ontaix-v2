"""The data map of the control-plane schema (NFR-PRV-03): what is stored, where, how long, why.

Run from anywhere: `python tools/data_map.py` writes `docs/security/data-map.md`;
`python tools/data_map.py --check` writes nothing and fails (exit 1) when the committed map differs
from what the schema and the hand-kept file give.

The generator reads the baseline `contracts/schema.sql`, renames the tables the target renames,
then applies `contracts/schema-target.sql` on top of it, so that the map describes the tables the
target reaches. A column is listed when it can hold personal data or client content: free text, a
structured document, bytes, a network address, a type the generator does not know, or the
identifier of a person. Its classification is read from a schema comment that ends with

    Data map: category <category>; kept <retention>; reason <why>[; erasure <what erasure does>].

on the column, or else on its table. A listed column without such a comment is "not classified",
and an annotation that does not follow the form is shown as written: nothing is guessed.

What is stored outside PostgreSQL (object store, secret store, logs, backups) is kept by hand in
`docs/security/data-outside-the-database.toml`, one `[[store]]` table per store with the fields
store, what, category, kept, reason and erasure, each a non-empty string; the generator renders it
as the section Data Outside the Database and refuses an entry that misses a field or adds one.

Standard library only; Python 3.12; Windows and Linux.
"""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = Path("contracts") / "schema.sql"
TARGET = Path("contracts") / "schema-target.sql"
OUTSIDE = Path("docs") / "security" / "data-outside-the-database.toml"
OUTPUT = Path("docs") / "security" / "data-map.md"

OUTSIDE_FIELDS = ("store", "what", "category", "kept", "reason", "erasure")

# The target is written on top of the baseline with these tables renamed (its header says so).
BASELINE_RENAMES = {"company": "ontology"}

# The tables that hold a person; their primary key is the identifier of a person.
PERSON_TABLES = ("app_user", "account")

PERSON_NAME_RE = re.compile(r"(?:_by|(?:^|_)(?:user|account|actor|subject)_ids?)$")
ANNOTATION_MARK = "Data map:"
LABELS = ("category", "kept", "reason", "erasure")
REQUIRED_LABELS = ("category", "kept", "reason")

TEXT_TYPES = {
    "text",
    "varchar",
    "character varying",
    "char",
    "character",
    "citext",
    "tsvector",
    "name",
}
DOCUMENT_TYPES = {"json", "jsonb", "xml"}
BYTE_TYPES = {"bytea"}
NETWORK_TYPES = {"inet", "cidr", "macaddr", "macaddr8"}
PLAIN_TYPES = {
    "uuid",
    "integer",
    "int",
    "int2",
    "int4",
    "int8",
    "bigint",
    "smallint",
    "serial",
    "bigserial",
    "smallserial",
    "boolean",
    "bool",
    "numeric",
    "decimal",
    "real",
    "double precision",
    "float4",
    "float8",
    "timestamptz",
    "timestamp",
    "timestamp with time zone",
    "timestamp without time zone",
    "date",
    "time",
    "timetz",
    "time with time zone",
    "interval",
}
MULTI_WORD_TYPES = (
    "double precision",
    "character varying",
    "timestamp with time zone",
    "timestamp without time zone",
    "time with time zone",
)
TABLE_CONSTRAINT_WORDS = {"constraint", "unique", "primary", "foreign", "check", "exclude", "like"}

STATUS_CLASSIFIED = "classified"
STATUS_UNSTRUCTURED = "unstructured"
STATUS_NOT_CLASSIFIED = "not_classified"


class SchemaError(Exception):
    """The schema names a table or a column that does not exist where it is changed."""


class OutsideError(Exception):
    """An entry of the hand-kept file of data outside the database is not in its form."""


@dataclass
class Column:
    name: str
    type: str
    definition: str
    comment: str | None = None


@dataclass
class ForeignKey:
    columns: tuple[str, ...]
    table: str
    ref_columns: tuple[str, ...] | None


@dataclass
class Table:
    name: str
    columns: dict[str, Column] = field(default_factory=dict)
    primary_key: tuple[str, ...] = ()
    foreign_keys: list[ForeignKey] = field(default_factory=list)
    comment: str | None = None


@dataclass
class Schema:
    tables: dict[str, Table] = field(default_factory=dict)
    enums: set[str] = field(default_factory=set)


@dataclass
class Annotation:
    status: str
    text: str
    category: str | None = None
    kept: str | None = None
    reason: str | None = None
    erasure: str | None = None


@dataclass
class Entry:
    table: str
    column: str
    type: str
    listed_because: str
    status: str
    source: str | None = None
    category: str | None = None
    kept: str | None = None
    reason: str | None = None
    erasure: str | None = None
    annotation: str | None = None


@dataclass(frozen=True)
class OutsideStore:
    """One store outside the database, as the hand-kept file describes it."""

    store: str
    what: str
    category: str
    kept: str
    reason: str
    erasure: str


def read_contracts(root: Path = ROOT) -> Schema:
    """The schema the target reaches: the baseline, its renames, then the target on top."""
    baseline = (root / BASELINE).read_text(encoding="utf-8")
    target = (root / TARGET).read_text(encoding="utf-8")
    return parse_schema([baseline, target], renames=BASELINE_RENAMES)


def read_outside(root: Path = ROOT) -> list[OutsideStore]:
    """The stores of the hand-kept file, in the order it lists them."""
    return parse_outside((root / OUTSIDE).read_text(encoding="utf-8"))


def parse_outside(text: str) -> list[OutsideStore]:
    """Every `[[store]]` table of the text; refuses an entry with a missing, extra or empty field."""
    try:
        document = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise OutsideError(f"{OUTSIDE.as_posix()}: {error}") from None
    extra_keys = set(document) - {"store"}
    if extra_keys:
        raise OutsideError(f"{OUTSIDE.as_posix()}: unknown keys {sorted(extra_keys)}")
    raw = document.get("store")
    if not isinstance(raw, list) or not raw:
        raise OutsideError(f"{OUTSIDE.as_posix()}: no [[store]] entry")
    stores: list[OutsideStore] = []
    for number, entry in enumerate(raw, start=1):
        where = f"{OUTSIDE.as_posix()}: store {number}"
        if not isinstance(entry, dict):
            raise OutsideError(f"{where}: not a [[store]] table")
        missing = [name for name in OUTSIDE_FIELDS if name not in entry]
        extra = sorted(set(entry) - set(OUTSIDE_FIELDS))
        if missing or extra:
            raise OutsideError(f"{where}: missing {missing}, unknown {extra}")
        empty = [
            name
            for name in OUTSIDE_FIELDS
            if not isinstance(entry[name], str) or not entry[name].strip()
        ]
        if empty:
            raise OutsideError(f"{where}: empty or not text {empty}")
        stores.append(OutsideStore(**{name: entry[name].strip() for name in OUTSIDE_FIELDS}))
    return stores


def parse_schema(texts: list[str], renames: dict[str, str]) -> Schema:
    """Apply the SQL texts in order; `renames` applies between the first text and the rest."""
    schema = Schema()
    for position, text in enumerate(texts):
        if position == 1:
            for old, new in renames.items():
                _rename_table(schema, old, new)
        for statement in split_statements(text):
            _apply(schema, statement)
    if len(texts) == 1:
        for old, new in renames.items():
            _rename_table(schema, old, new)
    return schema


def map_entries(schema: Schema) -> list[Entry]:
    """Every listed column, with its classification, ordered by table and column position."""
    persons = _person_columns(schema)
    entries: list[Entry] = []
    for table in sorted(schema.tables.values(), key=lambda t: t.name):
        table_annotation = parse_annotation(table.comment)
        for column in table.columns.values():
            column_annotation = parse_annotation(column.comment)
            because = _listed_because(schema, table, column, persons)
            if because is None and column_annotation is None:
                continue
            annotation, source = (
                (column_annotation, "column") if column_annotation else (table_annotation, "table")
            )
            entry = Entry(
                table.name, column.name, column.type, because or "annotated", STATUS_NOT_CLASSIFIED
            )
            if annotation is not None:
                entry.status = annotation.status
                entry.source = source
                entry.annotation = annotation.text
                entry.category = annotation.category
                entry.kept = annotation.kept
                entry.reason = annotation.reason
                entry.erasure = annotation.erasure
            entries.append(entry)
    return entries


def parse_annotation(comment: str | None) -> Annotation | None:
    """The data map annotation at the end of a comment, structured when it follows the form."""
    if not comment or ANNOTATION_MARK not in comment:
        return None
    text = comment.split(ANNOTATION_MARK, 1)[1].strip()
    fields: dict[str, str] = {}
    body = text.removesuffix(".")
    for clause in body.split(";"):
        label, _, value = clause.strip().partition(" ")
        if label not in LABELS or label in fields or not value.strip():
            return Annotation(STATUS_UNSTRUCTURED, text)
        fields[label] = value.strip()
    if any(label not in fields for label in REQUIRED_LABELS):
        return Annotation(STATUS_UNSTRUCTURED, text)
    return Annotation(STATUS_CLASSIFIED, text, **fields)


def generate(root: Path = ROOT) -> str:
    """The text of `docs/security/data-map.md`."""
    schema = read_contracts(root)
    return render(schema, map_entries(schema), read_outside(root))


def render(schema: Schema, entries: list[Entry], outside: list[OutsideStore]) -> str:
    classified = [e for e in entries if e.status == STATUS_CLASSIFIED]
    unstructured = [e for e in entries if e.status == STATUS_UNSTRUCTURED]
    not_classified = [e for e in entries if e.status == STATUS_NOT_CLASSIFIED]
    listed_tables = {e.table for e in entries}
    annotated_tables = [
        t for t in sorted(schema.tables) if parse_annotation(schema.tables[t].comment)
    ]
    quiet_tables = [t for t in sorted(schema.tables) if t not in listed_tables]

    out: list[str] = []
    add = out.append
    add("# Data Map")
    add("")
    add(
        "What the control plane stores that is personal data or client content, where, for how "
        "long and why (NFR-PRV-03, ADR 0016, ADR 0028). This file is generated by "
        "`python tools/data_map.py` from `contracts/schema.sql` with "
        "`contracts/schema-target.sql` applied on top of it and from "
        f"`{OUTSIDE.as_posix()}`, and `tools/tests/test_data_map.py` fails when it differs from "
        "what they give. Do not edit it: change the comments of the schema or the hand-kept file "
        "and run the generator."
    )
    add("")
    add("## Where the Data Lives")
    add("")
    renames = ", ".join(f"`{a}` to `{b}`" for a, b in BASELINE_RENAMES.items())
    add(
        "PostgreSQL, schema `ontaix`: the tables of the baseline and of the wave 1 target, with "
        f"the renames of the target applied ({renames}). Data kept outside this schema, in the "
        "object store, the secret store, logs, backups and the services Ontaix sends data to, is "
        "listed under Data Outside the Database."
    )
    add("")
    add("## Data Outside the Database")
    add("")
    add(
        f"Kept by hand by the security reviewer in `{OUTSIDE.as_posix()}`: one entry per store, "
        "each fact with the file that sets it, TBD where no file of the repository sets it."
    )
    add("")
    add("| Store | What | Category | Kept | Reason | Erasure |")
    add("|---|---|---|---|---|---|")
    for s in outside:
        add(
            _row(
                _cell(s.store),
                _cell(s.what),
                _cell(s.category),
                _cell(s.kept),
                _cell(s.reason),
                _cell(s.erasure),
            )
        )
    add("")
    add("## How a Column Is Classified")
    add("")
    add(
        "A comment of the schema, on the column or else on its table, ends with `Data map: "
        "category <category>; kept <retention>; reason <why>[; erasure <what erasure does>].` "
        "The clauses are separated by semicolons, start with their label and contain no "
        "semicolon. A column annotation wins over the annotation of its table. An annotation that "
        "does not follow the form is shown as written under Annotations Not in the Structured "
        "Form and is not split. A listed column with no annotation is not classified."
    )
    add("")
    add("## Which Columns Are Listed")
    add("")
    add("A column is listed when one of these holds, or when it carries an annotation of its own:")
    add("")
    add(
        "- free text: `text`, `varchar`, `char`, `citext`, `tsvector`, unless its own CHECK fixes "
        "its values to a list;"
    )
    add("- structured document: `json`, `jsonb`, `xml`;")
    add("- bytes or hash: `bytea`;")
    add("- network address: `inet`, `cidr`, `macaddr`;")
    add(
        "- person identifier (foreign key): it references the key of "
        + ", ".join(f"`{t}`" for t in PERSON_TABLES)
        + ", directly or through another such column;"
    )
    add(
        "- person identifier (by name): a `uuid` named `*_by`, `*user_id`, `*account_id`, "
        "`*actor_id` or `*subject_id`;"
    )
    add("- unknown type: a type the generator does not know, listed so that nothing is missed.")
    add("")
    add("Enumerations, numbers, booleans, times and other identifiers are not listed.")
    add("")
    add("## Summary")
    add("")
    add("| Measure | Count |")
    add("|---|---|")
    add(f"| Tables in the schema | {len(schema.tables)} |")
    add(f"| Tables with a listed column | {len(listed_tables)} |")
    add(f"| Tables with an annotation | {len(annotated_tables)} |")
    add(f"| Listed columns | {len(entries)} |")
    add(f"| Classified | {len(classified)} |")
    add(f"| Annotation not in the structured form | {len(unstructured)} |")
    add(f"| Not classified | {len(not_classified)} |")
    add(f"| Stores outside the database | {len(outside)} |")
    add("")
    add("```mermaid")
    add("pie showData title Listed columns")
    add(f'  "Classified" : {len(classified)}')
    add(f'  "Not in the structured form" : {len(unstructured)}')
    add(f'  "Not classified" : {len(not_classified)}')
    add("```")
    add("")
    add("## Categories")
    add("")
    if classified:
        add("| Category | Columns | Tables |")
        add("|---|---|---|")
        per_category = Counter(e.category for e in classified)
        for category in sorted(per_category):
            tables = sorted({e.table for e in classified if e.category == category})
            names = ", ".join(f"`{t}`" for t in tables)
            add(_row(_cell(category), str(per_category[category]), names))
    else:
        add("No column is classified in the structured form.")
    add("")
    add("## Table Annotations")
    add("")
    if annotated_tables:
        add("| Table | Category | Kept | Reason | Erasure |")
        add("|---|---|---|---|---|")
        for name in annotated_tables:
            a = parse_annotation(schema.tables[name].comment)
            if a.status == STATUS_CLASSIFIED:
                add(
                    _row(
                        f"`{name}`",
                        _cell(a.category),
                        _cell(a.kept),
                        _cell(a.reason),
                        _cell(a.erasure),
                    )
                )
            else:
                add(f"| `{name}` | not in the structured form: {_cell(a.text)} | | | |")
    else:
        add("No table carries an annotation.")
    add("")
    add("## Classified Columns")
    add("")
    if classified:
        add(
            _row(
                "Table",
                "Column",
                "Type",
                "Listed because",
                "From",
                "Category",
                "Kept",
                "Reason",
                "Erasure",
            )
        )
        add("|---|---|---|---|---|---|---|---|---|")
        for e in classified:
            add(
                _row(
                    *_where(e),
                    _cell(e.category),
                    _cell(e.kept),
                    _cell(e.reason),
                    _cell(e.erasure),
                )
            )
    else:
        add("No column is classified in the structured form.")
    add("")
    add("## Annotations Not in the Structured Form")
    add("")
    if unstructured:
        add("| Table | Column | Type | Listed because | From | Annotation as written |")
        add("|---|---|---|---|---|---|")
        for e in unstructured:
            add(_row(*_where(e), _cell(e.annotation)))
    else:
        add("Every annotation follows the structured form.")
    add("")
    add("## Not Classified Columns")
    add("")
    if not_classified:
        add("| Table | Column | Type | Listed because |")
        add("|---|---|---|---|")
        for e in not_classified:
            add(f"| `{e.table}` | `{e.column}` | `{e.type}` | {e.listed_because} |")
    else:
        add("Every listed column is classified.")
    add("")
    add("## Tables With No Column Listed")
    add("")
    add(", ".join(f"`{t}`" for t in quiet_tables) if quiet_tables else "None.")
    add("")
    return "\n".join(out)


def split_statements(text: str) -> list[str]:
    """The SQL statements of a text, with comments removed; strings and dollar quotes kept whole."""
    statements: list[str] = []
    current: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "-" and text.startswith("--", i):
            end = text.find("\n", i)
            i = n if end == -1 else end
            current.append(" ")
            continue
        if ch == "/" and text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
            current.append(" ")
            continue
        if ch in ("'", '"'):
            end = i + 1
            while end < n:
                if text[end] == ch:
                    if end + 1 < n and text[end + 1] == ch:
                        end += 2
                        continue
                    break
                end += 1
            current.append(text[i : end + 1])
            i = end + 1
            continue
        if ch == "$":
            match = re.match(r"\$([A-Za-z_][A-Za-z0-9_]*)?\$", text[i:])
            if match:
                tag = match.group(0)
                end = text.find(tag, i + len(tag))
                end = n if end == -1 else end + len(tag)
                current.append(text[i:end])
                i = end
                continue
        if ch == ";":
            statement = "".join(current).strip()
            if statement:
                statements.append(statement)
            current = []
            i += 1
            continue
        current.append(ch)
        i += 1
    statement = "".join(current).strip()
    if statement:
        statements.append(statement)
    return statements


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check", action="store_true", help="fail when the committed map is stale; write nothing"
    )
    args = parser.parse_args(argv)
    text = generate(ROOT)
    path = ROOT / OUTPUT
    if args.check:
        committed = (
            path.read_text(encoding="utf-8").replace("\r\n", "\n") if path.exists() else None
        )
        if committed != text:
            print(f"{OUTPUT.as_posix()} is stale: run `python tools/data_map.py`")
            return 1
        print(f"{OUTPUT.as_posix()} is current")
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print(f"wrote {OUTPUT.as_posix()}")
    return 0


def _apply(schema: Schema, statement: str) -> None:
    head = " ".join(statement.split()[:5]).lower()
    if re.match(r"create type \S+ as enum", head):
        schema.enums.add(_name(statement.split()[2]))
    elif re.match(r"create (?:unlogged )?table", head):
        _create_table(schema, statement)
    elif head.startswith("alter table"):
        _alter_table(schema, statement)
    elif head.startswith("drop table"):
        _drop_table(schema, statement)
    elif head.startswith(("comment on table", "comment on column")):
        _comment(schema, statement)


def _create_table(schema: Schema, statement: str) -> None:
    match = re.match(
        r"(?is)create\s+(?:unlogged\s+)?table\s+(?:if\s+not\s+exists\s+)?([\w.\"]+)\s*\(", statement
    )
    if not match:
        raise SchemaError(f"cannot read: {statement[:80]}")
    table = Table(_name(match.group(1)))
    open_at = match.end() - 1
    body = statement[open_at + 1 : _matching_paren(statement, open_at)]
    for element in _split_top_level(body):
        _add_element(table, element)
    schema.tables[table.name] = table


def _add_element(table: Table, element: str) -> None:
    words = element.split(None, 1)
    if not words:
        return
    first = words[0].lower()
    if first in TABLE_CONSTRAINT_WORDS:
        _add_table_constraint(table, element)
        return
    column = _column(element)
    table.columns[column.name] = column
    if re.search(r"(?i)\bprimary\s+key\b", element):
        table.primary_key = (column.name,)
    ref = re.search(r"(?is)\breferences\s+([\w.\"]+)\s*(?:\(([^)]*)\))?", element)
    if ref:
        table.foreign_keys.append(
            ForeignKey((column.name,), _name(ref.group(1)), _names(ref.group(2)))
        )


def _add_table_constraint(table: Table, element: str) -> None:
    pk = re.search(r"(?is)\bprimary\s+key\s*\(([^)]*)\)", element)
    if pk:
        table.primary_key = _names(pk.group(1)) or ()
    fk = re.search(
        r"(?is)\bforeign\s+key\s*\(([^)]*)\)\s*references\s+([\w.\"]+)\s*(?:\(([^)]*)\))?", element
    )
    if fk:
        table.foreign_keys.append(
            ForeignKey(_names(fk.group(1)) or (), _name(fk.group(2)), _names(fk.group(3)))
        )


def _column(element: str) -> Column:
    name, _, rest = element.strip().partition(" ")
    rest = rest.strip()
    lowered = " ".join(rest.lower().split())
    base = next((t for t in MULTI_WORD_TYPES if lowered.startswith(t)), None)
    if base is None:
        match = re.match(r"[a-z_][a-z0-9_.\"]*", lowered)
        base = _name(match.group(0)) if match else lowered.split(" ", 1)[0]
    after = lowered[len(base) :] if lowered.startswith(base) else lowered.split(" ", 1)[-1]
    modifier = re.match(r"\s*(\([^)]*\))?((?:\s*\[\])*)", after)
    array = "[]" if modifier and modifier.group(2) else ""
    return Column(_name(name), base + array, element.strip())


def _alter_table(schema: Schema, statement: str) -> None:
    match = re.match(
        r"(?is)alter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?([\w.\"]+)\s+(.*)$", statement
    )
    if not match:
        raise SchemaError(f"cannot read: {statement[:80]}")
    name = _name(match.group(1))
    if name not in schema.tables:
        raise SchemaError(f"ALTER TABLE {name}: no such table")
    table = schema.tables[name]
    for action in _split_top_level(match.group(2)):
        _alter_action(schema, table, action.strip())


def _alter_action(schema: Schema, table: Table, action: str) -> None:
    lowered = action.lower()
    rename_table = re.match(r"(?is)rename\s+to\s+([\w.\"]+)$", action)
    rename_column = re.match(r"(?is)rename\s+(?:column\s+)?([\w\"]+)\s+to\s+([\w\"]+)$", action)
    if rename_table:
        _rename_table(schema, table.name, _name(rename_table.group(1)))
    elif rename_column:
        old, new = _name(rename_column.group(1)), _name(rename_column.group(2))
        column = _existing_column(table, old)
        del table.columns[old]
        column.name = new
        table.columns[new] = column
        for fk in table.foreign_keys:
            fk.columns = tuple(new if c == old else c for c in fk.columns)
        for other in schema.tables.values():
            for fk in other.foreign_keys:
                if fk.table == table.name and fk.ref_columns:
                    fk.ref_columns = tuple(new if c == old else c for c in fk.ref_columns)
    elif lowered.startswith("add"):
        rest = re.sub(r"(?is)^add\s+(?:column\s+)?(?:if\s+not\s+exists\s+)?", "", action)
        words = rest.split(None, 1)
        if re.match(r"(?is)^add\s+column\b", action) or (
            words and words[0].lower() not in TABLE_CONSTRAINT_WORDS
        ):
            _add_element(table, rest)
        else:
            _add_table_constraint(table, rest)
    elif lowered.startswith("drop column"):
        match = re.match(r"(?is)drop\s+column\s+(if\s+exists\s+)?([\w\"]+)", action)
        column = _name(match.group(2))
        if column not in table.columns:
            if match.group(1):
                return
            raise SchemaError(f"ALTER TABLE {table.name} DROP COLUMN {column}: no such column")
        del table.columns[column]
        table.foreign_keys = [fk for fk in table.foreign_keys if column not in fk.columns]
    elif lowered.startswith("alter"):
        match = re.match(r"(?is)alter\s+(?:column\s+)?([\w\"]+)\s+(.*)$", action)
        column = _existing_column(table, _name(match.group(1)))
        new_type = re.match(r"(?is)(?:set\s+data\s+)?type\s+(.*)$", match.group(2))
        if new_type:
            column.type = _column(f"{column.name} {new_type.group(1)}").type


def _drop_table(schema: Schema, statement: str) -> None:
    match = re.match(
        r"(?is)drop\s+table\s+(if\s+exists\s+)?(.*?)(?:\s+cascade|\s+restrict)?$", statement
    )
    for raw in match.group(2).split(","):
        name = _name(raw.strip())
        if name not in schema.tables and not match.group(1):
            raise SchemaError(f"DROP TABLE {name}: no such table")
        schema.tables.pop(name, None)


def _comment(schema: Schema, statement: str) -> None:
    match = re.match(
        r"(?is)comment\s+on\s+(table|column)\s+([\w.\"]+)\s+is\s+(null|'((?:[^']|'')*)')$",
        statement,
    )
    if not match:
        raise SchemaError(f"cannot read: {statement[:80]}")
    text = None if match.group(3).lower() == "null" else match.group(4).replace("''", "'")
    target = [_name(p) for p in match.group(2).split(".")]
    if (
        target
        and target[0] == "ontaix"
        and len(target) > (1 if match.group(1).lower() == "table" else 2)
    ):
        target = target[1:]
    if match.group(1).lower() == "table":
        _existing_table(schema, target[0]).comment = text
    else:
        _existing_column(_existing_table(schema, target[0]), target[1]).comment = text


def _rename_table(schema: Schema, old: str, new: str) -> None:
    if old not in schema.tables:
        raise SchemaError(f"rename {old} to {new}: no such table")
    table = schema.tables.pop(old)
    table.name = new
    schema.tables[new] = table
    for other in schema.tables.values():
        for fk in other.foreign_keys:
            if fk.table == old:
                fk.table = new


def _person_columns(schema: Schema) -> set[tuple[str, str]]:
    persons = {
        (t, c) for t in PERSON_TABLES if t in schema.tables for c in schema.tables[t].primary_key
    }
    changed = True
    while changed:
        changed = False
        for table in schema.tables.values():
            for fk in table.foreign_keys:
                target = schema.tables.get(fk.table)
                ref_columns = fk.ref_columns or (target.primary_key if target else ())
                for column, ref_column in zip(fk.columns, ref_columns, strict=True):
                    key = (table.name, column)
                    if (
                        column != "tenant_id"
                        and (fk.table, ref_column) in persons
                        and key not in persons
                    ):
                        persons.add(key)
                        changed = True
    return persons


def _listed_because(
    schema: Schema, table: Table, column: Column, persons: set[tuple[str, str]]
) -> str | None:
    base = column.type.removesuffix("[]")
    if (table.name, column.name) in persons:
        return "person identifier (foreign key)"
    if base == "uuid":
        return "person identifier (by name)" if PERSON_NAME_RE.search(column.name) else None
    if base in TEXT_TYPES:
        return None if _fixed_values(column) else "free text"
    if base in DOCUMENT_TYPES:
        return "structured document"
    if base in BYTE_TYPES:
        return "bytes or hash"
    if base in NETWORK_TYPES:
        return "network address"
    if base in PLAIN_TYPES or base in schema.enums:
        return None
    return "unknown type"


def _fixed_values(column: Column) -> bool:
    name = re.escape(column.name)
    listed = rf"(?is)\b{name}\s+in\s*\(\s*'[^']*'(?:\s*,\s*'[^']*')*\s*\)"
    single = rf"(?is)\bcheck\s*\(\s*{name}\s*=\s*'[^']*'\s*\)"
    return bool(re.search(listed, column.definition) or re.search(single, column.definition))


def _existing_table(schema: Schema, name: str) -> Table:
    if name not in schema.tables:
        raise SchemaError(f"{name}: no such table")
    return schema.tables[name]


def _existing_column(table: Table, name: str) -> Column:
    if name not in table.columns:
        raise SchemaError(f"{table.name}.{name}: no such column")
    return table.columns[name]


def _matching_paren(text: str, open_at: int) -> int:
    depth = 0
    i = open_at
    while i < len(text):
        ch = text[i]
        if ch in ("'", '"'):
            i = _string_end(text, i)
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise SchemaError(f"unbalanced parentheses: {text[:80]}")


def _split_top_level(text: str) -> list[str]:
    parts: list[str] = []
    depth, start, i = 0, 0, 0
    while i < len(text):
        ch = text[i]
        if ch in ("'", '"'):
            i = _string_end(text, i)
        elif ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(text[start:i].strip())
            start = i + 1
        i += 1
    parts.append(text[start:].strip())
    return [p for p in parts if p]


def _string_end(text: str, i: int) -> int:
    quote = text[i]
    j = i + 1
    while j < len(text):
        if text[j] == quote:
            if j + 1 < len(text) and text[j + 1] == quote:
                j += 2
                continue
            return j
        j += 1
    return j


def _name(raw: str) -> str:
    name = raw.strip().strip('"').lower()
    return name.split(".", 1)[1] if name.startswith(("ontaix.", "public.")) else name


def _names(raw: str | None) -> tuple[str, ...] | None:
    if raw is None:
        return None
    return tuple(_name(p) for p in raw.split(",") if p.strip())


def _row(*cells: str) -> str:
    return "| " + " | ".join(cells) + " |"


def _where(e: Entry) -> tuple[str, ...]:
    return (f"`{e.table}`", f"`{e.column}`", f"`{e.type}`", e.listed_because, e.source or "")


def _cell(value: str | None) -> str:
    return "" if value is None else value.replace("|", "\\|").replace("\n", " ")


if __name__ == "__main__":
    sys.exit(main())

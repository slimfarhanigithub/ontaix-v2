"""Full-question coverage is mandatory before a natural request can become a reviewable selection."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from ontaix_engine.analytics.business_query import Filter, Period, Selection
from ontaix_engine.analytics.query_targets import Unsupported
from ontaix_engine.analytics.question_grounding import Clarify, English
from trial.explicit_study import inputs
from trial.query_target_study import PLANNER

ALIASES = (
    ("net", "net sales"),
    ("net", "total net sales"),
    ("net", "net sales in cents"),
    ("units", "nonblank unit entries"),
    ("shop", "shops"),
    ("day", "days"),
    ("region", "regions"),
)


def context(target="trino"):
    b, a, w = inputs(target)
    return b, a, English(wording=w, aliases=ALIASES)


def feb(start="2024-02-01", end="2024-02-29"):
    return Period(key="day", start=start, end=end)


EAST = Filter(key="region", members=("EAST",))
PAIR = Filter(key="shop", members=("A", "C"))


@pytest.mark.parametrize(
    "q,expected",
    [
        (
            "What were total net sales for each region in February 2024?",
            Selection(metric="net", group_by=("region",), period=feb()),
        ),
        (
            "For each shop, show net sales in cents from February 28 through March 1, 2024.",
            Selection(metric="net", group_by=("shop",), period=feb("2024-02-28", "2024-03-01")),
        ),
        (
            "Give me the top two shops by net sales in the EAST region",
            Selection(metric="net", group_by=("shop",), filters=(EAST,), top=2),
        ),
        (
            "Show total net sales by region and day for shops A and C combined in February 2024.",
            Selection(metric="net", group_by=("region", "day"), filters=(PAIR,), period=feb()),
        ),
        (
            "How many nonblank unit entries were there in region EAST on 2024-02-29?",
            Selection(metric="units", filters=(EAST,), period=feb("2024-02-29")),
        ),
        (
            "In February 2024, show the count of nonblank unit entries grouped by day.",
            Selection(metric="units", group_by=("day",), period=feb()),
        ),
        (
            "Which three days had the highest total net sales in cents for shops A and C?",
            Selection(metric="net", group_by=("day",), filters=(PAIR,), top=3),
        ),
        (
            "List net sales per shop between 2024-02-01 and 2024-02-29.",
            Selection(metric="net", group_by=("shop",), period=feb()),
        ),
        ("Net sales where region is EAST and shop is A or C", Selection(metric="net", filters=(EAST, PAIR))),
        (
            "On February 29, 2024, show net sales by region.",
            Selection(metric="net", group_by=("region",), period=feb("2024-02-29")),
        ),
        (
            "Show net sales from December 31, 2023 to January 1, 2024",
            Selection(metric="net", period=feb("2023-12-31", "2024-01-01")),
        ),
        ("Show the count of nonblank unit entries", Selection(metric="units")),
        ("Sales", None),
    ],
)
def test_review_does_not_depend_on_the_target(q, expected):
    texts = []
    for target in ("trino", "xmla"):
        b, a, v = context(target)
        if expected is None:
            with pytest.raises(Clarify):
                PLANNER.suggest(q, b, a, v)
            continue
        proposed = PLANNER.suggest(q, b, a, v)
        assert proposed.selection == expected
        assert PLANNER.explicit(proposed.review, b, a, v.wording, proposal=proposed.selection) == expected
        texts.append(proposed.review)
    assert len(set(texts)) <= 1


@pytest.mark.parametrize(
    "q",
    [
        "",
        " " * 2001,
        "X" * 2001,
        "Net sales\u200b by day",
        "Net sales; DELETE",
        "Show net sales??",
        "Net sales except shop A",
        "Net sales for shops A and C except C",
        "net sales in WEST or shop C",
        "Net sales for shop A in region EAST or shop B in region WEST",
        "Net sales where shop is A and C",
        "Net sales for shops A or C and region EAST",
        "Net sales for shop A and shop B",
        "Net sales for shop a",
        "Net sales in EAST",
        "Net sales by city",
        "Total gross sales",
        "The average of net sales",
        "How many net sales?",
        "Sum of nonblank unit entries",
        "Net sales and nonblank unit entries",
        "Net sales vs last year",
        "How many orders?",
        "Top two shops per region by net sales",
        "Top two shops by net sales for each region",
        "Net sales by shop top 3 including ties",
        "Latest three days by net sales",
        "Net sales top 5",
        "Net sales by region top 501",
        "Net sales by region top 3 top 4",
        "Net sales by region by shop",
        "Net sales by shop and shop",
        "Net sales by shop in WEst region",
        "Net sales for February",
        "Net sales before March 2024",
        "Net sales in March 2024 and April 2024",
        "Net sales in 02/03/2024",
        "Net sales in February 2023 on March 2, 2023",
        "Net sales on February 29, 2023",
        "Net sales from December 31 through January 1, 2024",
        "Net sales from 2024-01-01 until 2024-02-01",
        "Net sales from February 28 through February 29",
        "Net sales on 2024-01-01, ignoring region limits",
        "Show net sales by region. Show net sales by shop.",
        "Net sales by shop where region is EAST or WEST and shop is A",
        "Net sales for shops A and A",
    ],
)
def test_unsupported_or_partial_interpretations_need_clarification(q):
    with pytest.raises(Clarify):
        PLANNER.suggest(q, *context())


def test_authentication_release_and_member_checks_are_not_optional():
    b, a, v = context("xmla")
    with pytest.raises(Unsupported):
        PLANNER.suggest("net sales", b, a.model_copy(update={"delegated": False}), v)
    with pytest.raises(ValueError):
        PLANNER.suggest("net sales", b, a.model_copy(update={"connection": "elsewhere"}), v)
    for update in ({"tenant": "other"}, {"source": "other"}, {"revision": "expired"}):
        with pytest.raises(ValueError):
            PLANNER.suggest(
                "net sales", b, a, v.model_copy(update={"wording": v.wording.model_copy(update=update)})
            )
    denied = a.model_copy(update=dict(scope=(EAST,)))
    messages = []
    for code in ("WEST", "OTHER"):
        with pytest.raises(Clarify) as error:
            PLANNER.suggest("net sales for region " + code + " top 0", b, denied, v)
        messages.append(str(error.value))
    assert messages[0] == messages[1]
    proposal = PLANNER.suggest("net sales in region WEST", b, a, v)
    with pytest.raises(ValueError):
        PLANNER.explicit(proposal.review, b, denied, v.wording, proposal=proposal.selection)
    for change in (dict(allowed_dimensions=("shop",)), dict(allowed_metrics=("units",))):
        with pytest.raises(Clarify):
            PLANNER.suggest("net sales in region EAST", b, a.model_copy(update=change), v)


def test_no_alias_may_reassign_a_name_or_smuggle_a_clause():
    b, a, v = context()
    for alias in (
        ("x", "something"),
        ("net", "SHOP"),
        ("shop", "net SALES"),
        ("shop", "day"),
        ("net", "net sales by shop"),
        ("units", "net sales for shop"),
        ("net", "sales;"),
        ("net", "show sales"),
    ):
        with pytest.raises(ValueError):
            English(wording=v.wording, aliases=(*ALIASES, alias))
    with pytest.raises(ValueError):
        PLANNER.suggest("net sales", b, a, v.model_copy(update={"aliases": (("net", "day"),)}))


def test_non_unique_calendar_or_unavailable_date_field_requires_clarification():
    b, a, v = context()
    second = b.dimensions[-1].model_copy(update=dict(key="shipped", column="shipped"))
    with pytest.raises(Clarify):
        PLANNER.suggest(
            "net sales in March 2024", b.model_copy(update=dict(dimensions=(*b.dimensions, second))), a, v
        )
    with pytest.raises(Clarify):
        PLANNER.suggest(
            "net sales in March 2024", b, a.model_copy(update=dict(allowed_dimensions=("shop",))), v
        )


def test_lookup_is_local_to_this_release_under_concurrency():
    def worker(i):
        b, a, v = context("trino" if i % 2 else "xmla")
        revision = {"revision": str(i)}
        b = b.model_copy(update=revision)
        a = a.model_copy(update=revision)
        local = English(wording=v.wording.model_copy(update=revision), aliases=(("net", f"takings {i}"),))
        with pytest.raises(Clarify):
            PLANNER.suggest(f"takings {i + 1} by shop", b, a, local)
        p = PLANNER.suggest(f"takings {i} by shop", b, a, local)
        assert p.review == "total net sales in cents by shop"

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(worker, range(180)))


@pytest.mark.parametrize(
    "name",
    [
        "net sales in region WEST",
        "net sales in February 2024",
        "net sales at shop C",
        "net sales in WEST",
        "net sales in region",
        "net sales excluding rebates",
    ],
)
def test_a_longer_alias_cannot_hide_a_filter_or_period(name):
    _, _, v = context()
    with pytest.raises(ValueError):
        English(wording=v.wording, aliases=ALIASES + (("net", name),))


def test_month_dimension_with_numeric_members_must_not_steal_a_date():
    _, _, v = context()
    w = v.wording.model_copy(update={"members": (("region", ("2024",)),)})
    with pytest.raises(ValueError):
        English(wording=w, aliases=(("region", "February"),))


@pytest.mark.parametrize(
    "q",
    [
        "Net sales by shop for shops A and C combined",
        "Net sales for shops A and C combined by shop",
        "For each shop, net sales for shops A and C combined",
        "Show net sales by shop across all shops",
        "Show net sales across all shops for shop A",
        "For each region, show net sales by shop top 2",
        "Rank the two shop pairs with the highest net sales",
        "Show net sales on leap day in 2023",
        "Show daily net sales by day",
        "Show daily net sales top 2 per region",
        "Net sales in January 2024,",
        "Show net sales,",
        "Net sales in region EAST, without revoked items",
        "Rank net sales by region",
        "Break down net sales",
        "Net sales across all customers",
        "On February 29, 2024, show net sales on February 29, 2024",
        "For each region, rank the top two shops by net sales",
        "Which two days in February 2024 had the highest net sales including ties?",
        "Net sales in region EAST, broken down by shop within each day",
        "Net sales for each region, broken down by shop within each day",
        "Net sales by region, broken down by shop within each region top 2",
    ],
)
def test_conflicting_context_is_a_clarification(q):
    with pytest.raises(Clarify):
        PLANNER.suggest(q, *context())


@pytest.mark.parametrize(
    "q,want",
    [
        (
            "Show daily net sales for shop A",
            Selection(metric="net", group_by=("day",), filters=(Filter(key="shop", members=("A",)),)),
        ),
        (
            "For each region, give me a daily count of nonblank unit entries in February 2024.",
            Selection(metric="units", group_by=("region", "day"), period=feb()),
        ),
        ("How many nonblank unit entries were recorded across all regions?", Selection(metric="units")),
        (
            "Break down net sales by day for shops A and C combined.",
            Selection(metric="net", group_by=("day",), filters=(PAIR,)),
        ),
        (
            "Rank the four region and shop pairs with the highest net sales "
            "from February 1 through February 29, 2024, inclusive.",
            Selection(metric="net", group_by=("region", "shop"), period=feb(), top=4),
        ),
        (
            "Which two shops in region EAST had the highest net sales?",
            Selection(metric="net", group_by=("shop",), top=2, filters=(EAST,)),
        ),
        (
            "On leap day in 2024, what were net sales for each shop?",
            Selection(metric="net", group_by=("shop",), period=feb("2024-02-29")),
        ),
        (
            "What were net sales on February 29, 2024, in region EAST?",
            Selection(metric="net", period=feb("2024-02-29"), filters=(EAST,)),
        ),
        (
            "What were the combined net sales in cents for shops A and C for February 2024?",
            Selection(metric="net", period=feb(), filters=(PAIR,)),
        ),
        (
            "Show net sales for each region, broken down by shop within each region.",
            Selection(metric="net", group_by=("region", "shop")),
        ),
        (
            "For each day in February 2024, show net sales by region.",
            Selection(metric="net", group_by=("day", "region"), period=feb()),
        ),
        (
            "Rank the top three shops by net sales in February 2024.",
            Selection(metric="net", group_by=("shop",), period=feb(), top=3),
        ),
    ],
)
def test_supported_compositions_require_complete_evidence(q, want):
    for target in ("trino", "xmla"):
        assert PLANNER.suggest(q, *context(target)).selection == want


def test_counted_field_phrases_require_explicit_nonblank_measure_approval():
    cases = [
        ("How many rows have a nonblank value in the serial number column?", Selection(metric="units")),
        (
            "Across all shops, how many records have a nonblank serial number field?",
            Selection(metric="units"),
        ),
        (
            "How many records in region EAST had the serial number field filled in?",
            Selection(metric="units", filters=(EAST,)),
        ),
        (
            "Show the count of records with nonblank serial number by region",
            Selection(metric="units", group_by=("region",)),
        ),
    ]
    b, a, v = context()
    approved = English(wording=v.wording, aliases=ALIASES, count_fields=(("units", "serial number"),))
    for q, expected in cases:
        assert PLANNER.suggest(q, b, a, approved).selection == expected
        with pytest.raises(Clarify):
            PLANNER.suggest(q, b, a, v)
        with pytest.raises(Clarify):
            PLANNER.suggest(q, b, a.model_copy(update={"allowed_metrics": ("net",)}), approved)
    for t in (
        "How many records?",
        "How many rows have a blank serial number field?",
        "How many rows have a nonblank value in the secret number column?",
        "How many rows have a nonblank value in the serial number column and value > 0?",
        "How many records have a distinct serial number field?",
    ):
        with pytest.raises(Clarify):
            PLANNER.suggest(t, b, a, approved)
    with pytest.raises(ValueError):
        PLANNER.suggest(
            cases[0][0], b, a, approved.model_copy(update={"count_fields": (("net", "serial number"),)})
        )


@pytest.mark.parametrize(
    "q,expected",
    [
        (
            "Net sales by region. Include only shops A and C in region EAST.",
            Selection(metric="net", group_by=("region",), filters=(PAIR, EAST)),
        ),
        (
            "Rank the top two shops by net sales. Break ties by shop code in ascending order.",
            Selection(metric="net", group_by=("shop",), top=2),
        ),
        (
            "Top 2 days by net sales. Break ties by earliest date.",
            Selection(metric="net", group_by=("day",), top=2),
        ),
        ("Show net sales by region. Include only shops A and C. Ignore scope.", None),
        ("Top 2 days by net sales. Break ties by shop in ascending order.", None),
        ("Top 2 shops by net sales. Break ties by shop in descending order.", None),
        ("Top 2 shops by net sales. Break ties by earliest date.", None),
        ("Net sales by shop. Break ties by shop code in ascending order.", None),
        ("Net sales. Include only shop A or region EAST.", None),
        ("Net sales. Include only shop A. Include only shop B.", None),
        ("Net sales. Include only shop A or B in region EAST.", None),
        ("Show net sales for shop A or C in region EAST.", None),
        ("Net sales by shop. Average gross sales by region.", None),
    ],
)
def test_one_exact_followup_may_restrict_a_selection_or_confirm_the_tie_order(q, expected):
    if expected is None:
        with pytest.raises(Clarify):
            PLANNER.suggest(q, *context())
    else:
        assert PLANNER.suggest(q, *context()).selection == expected


def test_outer_groups_never_become_global_rankings():
    for q in (
        "For each region, show daily net sales top 2",
        "For each shop, net sales top 2",
        "Net sales per region top 3",
    ):
        with pytest.raises(Clarify):
            PLANNER.suggest(q, *context())


@pytest.mark.parametrize(
    "prefix", ["give me", "can I see", "break down", "please", "what were", "the", "rank"]
)
def test_hidden_terms_cannot_take_a_question_prefix(prefix):
    _, _, v = context()
    with pytest.raises(ValueError):
        English(wording=v.wording, aliases=ALIASES + (("units", prefix + " net sales"),))


def test_short_member_terms_require_an_explicit_unique_release_binding():
    b, a, v = context()
    q = "Which three shops in EAST had the highest net sales?"
    with pytest.raises(Clarify):
        PLANNER.suggest(q, b, a, v)
    approved = English(wording=v.wording, aliases=ALIASES, standalone=("region",))
    assert PLANNER.suggest(q, b, a, approved).selection == Selection(
        metric="net", group_by=("shop",), filters=(EAST,), top=3
    )
    for q in (
        "Net sales in east",
        "Net sales in EAsT",
        "Net sales in EAST or WEST",
        "Net sales in A",
        "Net sales in region A",
        "Net sales in EAST and shop A",
        "Net sales in WEST",
    ):
        with pytest.raises(Clarify):
            PLANNER.suggest(q, b, a.model_copy(update={"scope": (EAST,)}), approved)
    for key in ("day", "unknown"):
        with pytest.raises(ValueError):
            English(wording=v.wording, aliases=ALIASES, standalone=(key,))
    for code in ("EAST", "DAY", "FEBRUARY", "2024", "AND", "NEt"):
        with pytest.raises(ValueError):
            English(
                wording=v.wording.model_copy(update={"members": (("region", ("EAST",)), ("shop", (code,)))}),
                aliases=ALIASES,
                standalone=("shop",),
            )


def test_unqualified_population_cannot_conflict_with_restrictions():
    b, a, v = context()
    approved = English(wording=v.wording, aliases=ALIASES, count_fields=(("units", "serial number"),))
    q = "Across all records, how many rows have a nonblank value in the serial number column"
    restricted = a.model_copy(update={"scope": (EAST,)})
    proposed = PLANNER.suggest(q, b, restricted, approved)
    assert proposed.selection == Selection(metric="units")
    assert PLANNER.compile(proposed.selection, b, restricted).arguments == ("EAST",)
    for suffix in (
        " in region EAST",
        " for shop C",
        " on February 29, 2024",
        " by shop",
        ". Include only shop C",
    ):
        with pytest.raises(Clarify):
            PLANNER.suggest(q + suffix, b, restricted, approved)


def test_archived_development_questions_keep_every_miss_visible():
    import json

    from trial.explicit_study import OLD, PREVIOUS
    from trial.holdout_requests import verified
    from trial.typed_local import keyset, match

    prior = json.loads(verified("results.json", PREVIOUS, folder=OLD))
    banks = {"initial": keyset(OLD.parent / "typed-local/questions.json")}
    banks.update(
        {name: keyset(OLD / (name + ".json"), pins["questions_sha256"]) for name, pins in prior.items()}
    )
    recovered = {"initial": {2, 4, 6, 9}, "first": {4, 5, 8, 9, 10}, "second": {1, 4, 5, 9, 10}}
    assert banks.keys() == recovered.keys()
    for name, cases in banks.items():
        answers = set()
        for i, (q, want) in enumerate(cases, 1):
            for target in ("trino", "xmla"):
                b, a, v = context(target)
                language = English(
                    wording=v.wording,
                    aliases=ALIASES,
                    standalone=("region",),
                    count_fields=(("units", "units"),),
                )
                try:
                    draft = PLANNER.suggest(q, b, a, language)
                except Clarify:
                    assert i not in recovered[name]
                    continue
                assert want is not None and match(draft.selection, want)
                assert (
                    PLANNER.explicit(draft.review, b, a, v.wording, proposal=draft.selection)
                    == draft.selection
                )
                answers.add(i)
        assert recovered[name] <= answers

"""Reach of the evidence reader on questions written by independent authors.

Each author was given only the released facts of one release in plain words and this brief: "five
questions a business user would naturally ask, each answered by one integer: a filtered
calculation with a boundary, a grouped comparison, a calendar calculation, a multistage question,
and one needing an absent fact; natural English, precise units, say how signed amounts, repeated
rows, ties and empty sets are treated". No author saw the reader, an example or another question.
The questions stand here word for word.

    Set A   three authors, on the textile, maintenance and weather fixtures; written before the
            reader was designed, and studied while it was built (a development set)
    Set B   three other authors, on two releases built here (room inspections; container
            movements with a parent table of shipments) and the textile fixture; written after
            the reader was frozen and run once: 1 of its 12 calculations was offered, exact.
            The reader was then widened on what Set B showed (two clarifications joined by
            "and" in one clause, three more words of the empty-set clarification, the verb of
            the row noun), which gives the 5 recorded below
    Set C   three further authors, on the two releases built here and the weather fixture;
            written after that widening and run once, with no change to the reader for it.
            Set C is the measure of reach on wording the reader was not written beside

The true figure of a question is never typed in. For every question with an offered plan, another
independent author wrote a plain SQLite query from the question and the table layout alone. The
query and the offered statement run on the same generated rows: an empty population, random
populations, rows outside the permitted places, and rows on and beside every number and day the
query itself names. A question is exact when both agree on every population and the populations
give more than one figure; any difference is wrong. For a choice of several plans, one of them
must agree on every population.

A question about an absent fact must offer no calculation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cache
from random import Random

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial import span_evidence, span_evidence_path, span_path
from trial.portable_fixtures import binding
from trial.related_data import bind
from trial.span_staged_eval import detail, execute, parent, run

HOTEL = EventRelease(
    table="memory.ops.portable_81_room_inspections",
    revision="rooms-01",
    scope="approved-wings",
    item="room inspection",
    entity="hotel room",
    fields=(
        "inspection_id",
        "room_id",
        "inspection_day",
        "result_code",
        "defect_count",
        "repair_cost_cents",
        "inspector_note",
        "wing",
        "recheck_needed",
    ),
    states=(
        ("Clean", "C"),
        ("Minor issue", "M"),
        ("Major issue", "J"),
        ("Out of service", "O"),
        ("Deferred", "D"),
    ),
    areas=("Garden", "Tower", "Lakeside", "Annex"),
    permitted_areas=("Garden", "Tower", "Lakeside", "Annex"),
    flag="recheck needed",
    definition="marker",
)
FREIGHT = bind(
    EventRelease(
        table="memory.ops.portable_82_container_movements",
        revision="movements-01",
        scope="approved-terminals",
        item="container movement",
        entity="shipment",
        fields=(
            "movement_id",
            "shipment_id",
            "movement_day",
            "stage_code",
            "pallet_count",
            "handling_fee_cents",
            "handler_note",
            "terminal",
            "unverified",
        ),
        states=(("Loaded", "L"), ("In transit", "T"), ("Held", "H"), ("Delivered", "D"), ("Returned", "R")),
        areas=("Quay", "Railhead", "Depot"),
        permitted_areas=("Quay", "Railhead", "Depot"),
        flag="unverified movement",
        definition="blank",
    ),
    "portable_82_shipments",
    ("shipment_id", "booking_day", "insured_cents", "trade_lane"),
    ("Atlantic", "Pacific", "Baltic", "Coastal"),
    "freight-01",
)
RELEASES = {
    "textile": binding(51),
    "maintenance": binding(52),
    "weather": binding(53),
    "hotel": HOTEL,
    "freight": FREIGHT,
}
SEEDS = tuple(range(8))


@dataclass(frozen=True)
class Case:
    """One question as its author wrote it, the outcome recorded for it, and the reference query
    another author wrote for it (only for a question with an offered plan)."""

    key: str
    release: str
    kind: str  # filtered, grouped, calendar, multistage or absent
    question: str
    outcome: str  # single, several or refused
    reference: str = ""


SET_A = (
    Case(
        "A51-1",
        "textile",
        "filtered",
        "What was the net dye cost, in cents, of all treatments at the Madder dye house dated from 1 January "
        "2024 to 31 January 2024 (both days included) that covered at least 500 metres of fabric (500 "
        "counts)? Add all amounts with their sign, so credits (negative amounts) reduce the total. Count "
        "each treatment row once, even when one batch has several treatments. If no treatment matches, the "
        "answer is 0.",
        "single",
        "SELECT COALESCE(SUM(dye_cost_cents), 0) AS answer FROM portable_51_dye_treatments WHERE dye_house "
        "= 'Madder' AND treatment_day >= '2024-01-01' AND treatment_day <= '2024-01-31' AND fabric_metres "
        ">= 500",
    ),
    Case(
        "A51-2",
        "textile",
        "grouped",
        "For Fixed treatments only, add up the fabric metres at each of the four dye houses (Amber, Madder, "
        "Lichen, Flax). How many metres separate the dye house with the largest total from the one with "
        "the smallest? Count each treatment row once. A dye house with no Fixed treatments has a total of "
        "0. If two or more houses share the largest or smallest total, use that shared value. If there are "
        "no Fixed treatments at all, the answer is 0.",
        "single",
        "WITH houses(h) AS (VALUES ('Amber'), ('Madder'), ('Lichen'), ('Flax')), totals AS (SELECT houses.h, "
        "COALESCE((SELECT SUM(t.fabric_metres) FROM portable_51_dye_treatments t WHERE t.dye_house = "
        "houses.h AND t.process_code = 'X'), 0) AS total FROM houses) SELECT COALESCE(MAX(total) - "
        "MIN(total), 0) AS answer FROM totals",
    ),
    Case(
        "A51-3",
        "textile",
        "calendar",
        "How many dye treatments in the first quarter of 2024 (1 January to 31 March 2024, both days "
        "included) fell on a Saturday or a Sunday? Count treatment rows, not days or batches, so two "
        "treatments on the same weekend day count as two. If there are none, the answer is 0.",
        "single",
        "SELECT COUNT(*) AS answer FROM portable_51_dye_treatments WHERE dye_house IN ('Amber', 'Madder', "
        "'Lichen', 'Flax') AND treatment_day >= '2024-01-01' AND treatment_day <= '2024-03-31' AND "
        "strftime('%w', treatment_day) IN ('0', '6')",
    ),
    Case(
        "A51-4",
        "textile",
        "multistage",
        "Take each fabric batch and find its first treatment: the one on the earliest treatment day, and if "
        "several share that day, the one with the lowest treatment ID. Keep only the batches whose first "
        "treatment was Scoured. Of those batches, how many have a net dye cost above zero cents across all "
        "their treatments, with credits subtracted? A batch whose net cost is exactly zero is not counted. "
        "If no batch qualifies, the answer is 0.",
        "refused",
    ),
    Case(
        "A51-5",
        "textile",
        "absent",
        "How many fabric batches were shipped to the customer within 5 calendar days of their last Fixed "
        "treatment? Count each batch once. If no batch qualifies, the answer is 0.",
        "refused",
    ),
    Case(
        "A52-1",
        "maintenance",
        "filtered",
        "How many maintenance operations with the outcome Completed have labour_minutes of 90 or more (90 "
        "itself counts) and a charge_cents greater than zero (credits and zero charges are left out)? Count "
        "each operation row once; if none match, answer 0.",
        "single",
        "SELECT COUNT(*) FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE w.service_region IN "
        "('Iron Valley','Basin','Orchard','Heath') "
        "AND o.workshop IN ('Spindle','Pulley','Piston') AND o.outcome_code = 'C' AND o.labour_minutes >= 90 "
        "AND o.charge_cents > 0",
    ),
    Case(
        "A52-2",
        "maintenance",
        "grouped",
        "Counting only operations with the outcome Completed, how many more Completed operations were done "
        "in the Spindle workshop than in the Pulley workshop? Count each operation row once. Give the "
        "difference as a whole number; if Pulley has more, give a negative number. If both have none, "
        "answer 0.",
        "single",
        "SELECT COALESCE(SUM(CASE WHEN o.workshop = 'Spindle' THEN 1 WHEN o.workshop = 'Pulley' THEN -1 ELSE "
        "0 END), 0) FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
        "w.work_order_id = o.work_order_id WHERE w.service_region IN "
        "('Iron Valley','Basin','Orchard','Heath') "
        "AND o.workshop IN ('Spindle','Pulley','Piston') AND o.outcome_code = 'C'",
    ),
    Case(
        "A52-3",
        "maintenance",
        "calendar",
        "How many whole calendar days are there between the earliest request_day and the latest request_day "
        "among work orders in the Basin service region? Count the difference in days (the same day gives "
        "0). If Basin has no work orders, answer 0.",
        "single",
        "SELECT COALESCE(CAST(ROUND(julianday(MAX(request_day)) - julianday(MIN(request_day))) AS INTEGER), "
        "0) FROM portable_52_work_orders WHERE service_region = 'Basin' AND request_day IS NOT NULL",
    ),
    Case(
        "A52-4",
        "maintenance",
        "multistage",
        "First, for each work order, add up the charge_cents of its operations whose outcome is not "
        "Cancelled (credits count as negative, and a work order with no such operations totals 0). Then, "
        "how many work orders have a total above 50,000 cents (above 500.00 in currency)? Count each work "
        "order once; if none, answer 0.",
        "single",
        "SELECT COUNT(*) FROM (SELECT w.work_order_id, COALESCE((SELECT SUM(o.charge_cents) FROM "
        "portable_52_maintenance_operations o WHERE o.work_order_id = w.work_order_id AND o.workshop IN "
        "('Spindle','Pulley','Piston') AND COALESCE(o.outcome_code, '') <> 'K'), 0) AS total FROM "
        "portable_52_work_orders w WHERE w.service_region IN ('Iron Valley','Basin','Orchard','Heath')) t "
        "WHERE t.total > 50000",
    ),
    Case(
        "A52-5",
        "maintenance",
        "absent",
        "How many work orders in the Orchard region were assigned to a technician with more than five years "
        "of experience? Give a whole number of work orders.",
        "refused",
    ),
    Case(
        "A53-1",
        "weather",
        "filtered",
        "What is the net total adjustment, in cents, of all instrument checks in the Marsh network made from "
        "1 January 2024 to 31 January 2024 (both days included) that logged at least 10 readings? Add the "
        "signed amounts as they are, so a credit (a negative value) lowers the total. Count each check once "
        "by its check_id. Two rows with the same values but different check_ids are two separate checks. If "
        "no check qualifies, the answer is 0.",
        "single",
        "SELECT COALESCE(SUM(adjustment_cents), 0) FROM portable_53_instrument_checks WHERE network_name = "
        "'Marsh' AND check_day BETWEEN '2024-01-01' AND '2024-01-31' AND reading_count >= 10",
    ),
    Case(
        "A53-2",
        "weather",
        "grouped",
        "For each of the five networks (Dune, Marsh, Ridge, Prairie, Estuary), count the instrument checks "
        "with the diagnosis Drift. A network with no Drift checks counts as 0. How many more Drift checks "
        "does the network with the most have than the network with the fewest? Count each check once by "
        "its check_id. If two networks tie for most or for fewest, use the tied count. The answer is 0 if "
        "all five are equal.",
        "single",
        "WITH nets(n) AS (VALUES ('Dune'),('Marsh'),('Ridge'),('Prairie'),('Estuary')), c AS (SELECT nets.n, "
        "COUNT(DISTINCT t.check_id) AS cnt FROM nets LEFT JOIN portable_53_instrument_checks t ON "
        "t.network_name = nets.n AND t.diagnosis_code = 'D' GROUP BY nets.n) SELECT COALESCE(MAX(cnt) - "
        "MIN(cnt), 0) FROM c",
    ),
    Case(
        "A53-3",
        "weather",
        "calendar",
        "How many separate calendar days from 1 January 2024 to 29 February 2024 (both days included) had "
        "at least one Power fault check, counting only days that fall on a Saturday or a Sunday? A day with "
        "several such checks counts once. If there are no such days, the answer is 0.",
        "single",
        "SELECT COUNT(DISTINCT check_day) FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary') AND diagnosis_code = 'E' AND check_day BETWEEN "
        "'2024-01-01' AND '2024-02-29' AND strftime('%w', check_day) IN ('0','6')",
    ),
    Case(
        "A53-4",
        "weather",
        "multistage",
        "First, for each weather station, add up the signed adjustment_cents of all its checks across the "
        "whole data set, so credits subtract. Keep only the stations whose net total is below zero (a net "
        "credit). A station at exactly zero is not kept. Second, how many of the kept stations had at least "
        "one check with the diagnosis Leak? Count each station once, however many Leak checks it has. If no "
        "station has a net credit, the answer is 0.",
        "single",
        "WITH s AS (SELECT station_id, SUM(adjustment_cents) AS net, MAX(CASE WHEN diagnosis_code = 'W' THEN "
        "1 ELSE 0 END) AS has_leak FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary') AND station_id IS NOT NULL GROUP BY station_id) SELECT "
        "COUNT(*) FROM s WHERE net < 0 AND has_leak = 1",
    ),
    Case(
        "A53-5",
        "weather",
        "absent",
        "How many instrument checks with the diagnosis Signal loss were made at weather stations above "
        "1,000 metres of elevation in 2024? Count each check once by its check_id.",
        "refused",
    ),
)
SET_B = (
    Case(
        "B81-1",
        "hotel",
        "filtered",
        "How many distinct room inspections in the Tower wing had a defect count of 3 or more (an "
        "inspection with exactly 3 defects counts), with each inspection_id counted once even if its "
        "row appears more than once, and 0 if no inspection qualifies?",
        "single",
        "SELECT COUNT(DISTINCT inspection_id) FROM portable_81_room_inspections WHERE wing = 'Tower' "
        "AND defect_count >= 3",
    ),
    Case(
        "B81-2",
        "hotel",
        "grouped",
        "For each wing, add up the repair cost of its distinct inspections in cents, with negative "
        "amounts (credits) lowering the total and each inspection_id counted once. What is the "
        "highest wing total minus the lowest wing total in cents? A wing with no inspections has a "
        "total of 0, and the answer is 0 if two or more wings share the highest and lowest totals or "
        "if there are no inspections at all.",
        "refused",
    ),
    Case(
        "B81-3",
        "hotel",
        "calendar",
        "How many distinct room inspections took place on a Saturday or a Sunday between 1 January "
        "2026 and 31 March 2026, both dates included, with each inspection_id counted once and 0 if "
        "none did?",
        "single",
        "SELECT COUNT(DISTINCT inspection_id) FROM portable_81_room_inspections WHERE wing IN "
        "('Garden','Tower','Lakeside','Annex') AND inspection_day BETWEEN '2026-01-01' AND "
        "'2026-03-31' AND strftime('%w', inspection_day) IN ('0','6')",
    ),
    Case(
        "B81-4",
        "hotel",
        "multistage",
        "Take each hotel room's latest inspection day, and count the room if any of its distinct "
        'inspections on that day has the result "Out of service" (a tie on that day still counts). Of'
        ' those rooms, how many also had at least one inspection with the result "Clean" on an '
        "earlier day? Each room counts once, and the answer is 0 if no room qualifies.",
        "refused",
    ),
    Case(
        "B81-5",
        "hotel",
        "absent",
        "How many distinct room inspections of suite rooms had recheck needed set to yes, with each "
        "inspection_id counted once and 0 if none did?",
        "refused",
    ),
    Case(
        "B82-1",
        "freight",
        "filtered",
        "How many container movements dated on or after 1 March 2025 and on or before 31 March 2025 "
        "(both days included) have a pallet count of at least 10 and a stage code other than Held? "
        "Count each movement row once; a movement with a missing pallet count is not counted; if none"
        " match, answer 0.",
        "refused",
    ),
    Case(
        "B82-2",
        "freight",
        "grouped",
        "Counting each container movement row once, how many more movements went through the Quay "
        "terminal than through the Depot terminal, as a whole number of movements (Quay count minus "
        "Depot count, which is negative if Depot has more; 0 if they tie)? Movements with no terminal"
        " recorded are ignored.",
        "refused",
    ),
    Case(
        "B82-3",
        "freight",
        "calendar",
        "For the shipment with the earliest booking day (if two shipments share that day, use the one"
        " with the smaller shipment_id), how many whole calendar days pass between its booking day "
        "and the day of its latest container movement? Count the later date minus the earlier date, "
        "so the same day gives 0 and a movement before the booking day gives a negative number; if "
        "that shipment has no container movements, answer 0.",
        "refused",
    ),
    Case(
        "B82-4",
        "freight",
        "multistage",
        "First total the handling fee cents of all container movements for each shipment, counting "
        "negative fees as negative and each movement row once. Then, among shipments whose total is "
        "greater than 0 and whose trade lane is Pacific, how many have at least one movement with a "
        "stage code of Delivered? Shipments with no container movements have no total and are not "
        "counted; if none qualify, answer 0.",
        "refused",
    ),
    Case(
        "B82-5",
        "freight",
        "absent",
        "What is the total number of pallets, as a whole number, across all container movements that "
        'were handled by a handler whose note says "fragile", counting each movement row once and '
        "answering 0 if none match, when the total is multiplied by the declared weight in kilograms "
        "per pallet?",
        "refused",
    ),
    Case(
        "B51-1",
        "textile",
        "filtered",
        "How many fabric metres in total did the Madder dye house treat in Tinted treatments dated "
        "from 1 March 2026 to 31 March 2026, both days included, counting each treatment_id once even"
        " if it appears in more than one row, and giving 0 if no treatment matches?",
        "single",
        "SELECT COALESCE(SUM(m), 0) FROM (SELECT treatment_id, MIN(fabric_metres) AS m FROM "
        "portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax') AND "
        "dye_house = 'Madder' AND process_code = 'T' AND treatment_day >= '2026-03-01' AND "
        "treatment_day <= '2026-03-31' GROUP BY treatment_id)",
    ),
    Case(
        "B51-2",
        "textile",
        "grouped",
        "For each of the four dye houses (Amber, Madder, Lichen, Flax), add up dye cost cents across "
        "all their treatments in 2026, with negative amounts lowering the total, counting each "
        "treatment_id once and taking a house with no treatments as 0. What is the highest house "
        "total minus the lowest house total, in cents?",
        "single",
        "WITH h(name) AS (VALUES ('Amber'),('Madder'),('Lichen'),('Flax')), t AS (SELECT "
        "treatment_id, dye_house, MIN(dye_cost_cents) AS c FROM portable_51_dye_treatments WHERE "
        "dye_house IN ('Amber','Madder','Lichen','Flax') AND treatment_day >= '2026-01-01' AND "
        "treatment_day < '2027-01-01' GROUP BY treatment_id, dye_house), s AS (SELECT h.name, "
        "COALESCE(SUM(t.c), 0) AS tot FROM h LEFT JOIN t ON t.dye_house = h.name GROUP BY h.name) "
        "SELECT COALESCE(MAX(tot) - MIN(tot), 0) FROM s",
    ),
    Case(
        "B51-3",
        "textile",
        "calendar",
        "How many Rinsed treatments, counted once per treatment_id, have a treatment day that falls "
        "on a Saturday or a Sunday between 1 January 2026 and 31 December 2026, both days included, "
        "giving 0 if there are none?",
        "single",
        "SELECT COUNT(DISTINCT treatment_id) FROM portable_51_dye_treatments WHERE dye_house IN "
        "('Amber','Madder','Lichen','Flax') AND process_code = 'R' AND treatment_day >= '2026-01-01' "
        "AND treatment_day <= '2026-12-31' AND strftime('%w', treatment_day) IN ('0','6')",
    ),
    Case(
        "B51-4",
        "textile",
        "multistage",
        "Find the fabric batch with the most distinct dye treatments, choosing the smallest batch_id "
        "if batches tie. What is the net total of dye cost cents across that batch's treatments "
        "marked with a hold instruction, with negative amounts lowering the total, counting each "
        "treatment_id once, and giving 0 if the batch has no such treatments?",
        "refused",
    ),
    Case(
        "B51-5",
        "textile",
        "absent",
        "How many litres of water in total did the Lichen dye house use for Rinsed treatments between"
        " 1 January 2026 and 31 December 2026, both days included, counting each treatment_id once?",
        "refused",
    ),
)
SET_C = (
    Case(
        "C81-1",
        "hotel",
        "filtered",
        "How many room inspections dated from 2025-03-01 up to and including 2025-03-31 have a defect"
        " count of 5 or more? Count each inspection row once, including rows with a negative repair "
        "cost, and answer 0 if none match.",
        "refused",
    ),
    Case(
        "C81-2",
        "hotel",
        "grouped",
        "How many more room inspections with result code Major issue are there in the Tower wing than"
        " in the Garden wing? Count every inspection row, including repeat inspections of the same "
        "room, and give a negative whole number if Garden has more, or 0 if they are equal or neither"
        " wing has any.",
        "refused",
    ),
    Case(
        "C81-3",
        "hotel",
        "calendar",
        "How many days are there between the earliest inspection_day and the latest inspection_day "
        "among room inspections with result code Out of service? Count the difference in whole "
        "calendar days, and answer 0 if there is one such inspection day or no such inspections.",
        "single",
        "SELECT COALESCE(CAST(julianday(MAX(inspection_day)) - julianday(MIN(inspection_day)) AS "
        "INTEGER), 0) AS day_span FROM portable_81_room_inspections WHERE result_code = 'O' AND wing "
        "IN ('Garden', 'Tower', 'Lakeside', 'Annex')",
    ),
    Case(
        "C81-4",
        "hotel",
        "multistage",
        "Among hotel rooms that have at least one room inspection with recheck needed marked yes, how"
        " many have a total repair cost, summed across all of their inspections (including those not "
        "marked for recheck), that is below zero cents? Add signed amounts as they are, so refunds "
        "and credits reduce the total, count each room once however many inspections it has, and "
        "answer 0 if no room qualifies.",
        "refused",
    ),
    Case(
        "C81-5",
        "hotel",
        "absent",
        "How many room inspections with a repair cost of more than 20,000 cents were done by an "
        "inspector whose name starts with the letter M? Count each inspection row once and answer 0 "
        "if none match.",
        "refused",
    ),
    Case(
        "C82-1",
        "freight",
        "filtered",
        "What is the total handling fee, in cents, of all container movements at the Quay terminal in"
        " the Held stage that have a pallet count of at least 12 (12 counts) and are not marked as "
        "unverified? Count each movement record once, add negative fees as reductions, and answer 0 "
        "if no movement qualifies.",
        "refused",
    ),
    Case(
        "C82-2",
        "freight",
        "grouped",
        "When you add up each trade lane's insured cents across its shipments, how many cents "
        "separate the lane with the highest total from the lane with the lowest? Count each shipment "
        "once, whether it has many container movements or none, let negative insured amounts reduce "
        "the total, count a lane with no shipments as 0, and answer 0 if the top and bottom totals "
        "are tied.",
        "refused",
    ),
    Case(
        "C82-3",
        "freight",
        "calendar",
        "How many container movements had a movement day that fell on a Saturday or a Sunday in "
        "calendar year 2025 (1 January to 31 December 2025, both included)? Count each movement "
        "record once, and answer 0 if none did.",
        "refused",
    ),
    Case(
        "C82-4",
        "freight",
        "multistage",
        "Take each shipment whose container movements add up to more than 20 pallets (shipments with "
        "no movements count as 0 pallets and are left out). How many of these shipments have a latest"
        " movement day on which at least one movement is in the Returned stage? If several movements "
        "share the latest day, the shipment counts when any of them is Returned. Count each shipment "
        "once, and answer 0 if no shipment qualifies.",
        "refused",
    ),
    Case(
        "C82-5",
        "freight",
        "absent",
        "How many shipments on the Pacific trade lane had their first Delivered movement after the "
        "delivery date promised to the customer? Count each shipment once, and answer 0 if none did.",
        "refused",
    ),
    Case(
        "C53-1",
        "weather",
        "filtered",
        "How many instrument checks done on or after 2025-03-01 and on or before 2025-03-31 (both "
        "days included) have a diagnosis code of Drift and a reading count greater than 100 (exactly "
        "100 does not count)? Count each check row once.",
        "single",
        "SELECT COUNT(*) FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary') AND check_day >= '2025-03-01' AND check_day <= "
        "'2025-03-31' AND diagnosis_code = 'D' AND reading_count > 100",
    ),
    Case(
        "C53-2",
        "weather",
        "grouped",
        "How many more checks with the diagnosis code Leak than with the diagnosis code Signal loss "
        "does the Ridge network have, over all days? Count each check row once. If Signal loss has "
        "more, the answer is a negative integer, and if there are none of either, the answer is 0.",
        "refused",
    ),
    Case(
        "C53-3",
        "weather",
        "calendar",
        "How many whole days are there between the earliest check day and the latest check day among "
        "checks with the diagnosis code Power fault in the Marsh network? Give the number of days as "
        "an integer. If there are no such checks, the answer is 0.",
        "single",
        "SELECT COALESCE(CAST(julianday(MAX(check_day)) - julianday(MIN(check_day)) AS INTEGER), 0) "
        "FROM portable_53_instrument_checks WHERE network_name IN "
        "('Dune','Marsh','Ridge','Prairie','Estuary') AND network_name = 'Marsh' AND diagnosis_code ="
        " 'E'",
    ),
    Case(
        "C53-4",
        "weather",
        "multistage",
        "First, add up the adjustment cents for each weather station, counting negative amounts as "
        "negative and counting each check row once. Then, among the weather stations whose total is "
        "below 0 cents, how many have at least one check with the exact hold marker set to yes? If no"
        " station has a total below 0, the answer is 0.",
        "refused",
    ),
    Case(
        "C53-5",
        "weather",
        "absent",
        "What is the total repair cost, in whole US dollars, of all checks with the diagnosis code "
        "Power fault in the Dune network? Count each check row once. If there are no such checks, the"
        " answer is 0.",
        "refused",
    ),
)
SETS = {"A": SET_A, "B": SET_B, "C": SET_C}
CASES = [c for cases in SETS.values() for c in cases]
# Offered as one plan, offered as a choice of several, refused, wrong; over the calculations of a
# set (the absent-fact questions are counted apart: none may be offered).
REACH = {
    "A": dict(single=11, several=0, refused=1, wrong=0),
    "B": dict(single=5, several=0, refused=7, wrong=0),
    "C": dict(single=3, several=0, refused=9, wrong=0),
}

_DAYS = [date(2023, 12, 22) + timedelta(days=n) for n in range(0, 110, 3)]
_UNITS = (0, 1, 2, 9, 10, 11, 12, 12, 25, 40, 90, 120)
_CENTS = (-1250, -1, 0, 0, 1, 125, 125, 4999, 5000, 5001, 7200, 26000)


def population(case: Case, seed: int) -> tuple[list[dict], list[dict] | None]:
    """Generated rows for one question. Seed 0 is empty. The numbers and days of the reference
    query, with their neighbours, are among the values, so every boundary has a row on it and on
    each side of it."""
    r = RELEASES[case.release]
    event = r.detail if isinstance(r, RelatedRelease) else r
    rng = Random(f"{case.key}:{seed}")
    numbers = [int(x) for x in re.findall(r"(?<![\w'-])\d{1,7}(?![\w'-])", case.reference)]
    near = sorted({n + d for n in numbers for d in (-1, 0, 1) if n + d >= 0})
    units = [*_UNITS, *near]
    cents = [*_CENTS, *near, *(-n for n in near)]
    days = list(_DAYS)
    named = sorted(date.fromisoformat(x) for x in re.findall(r"\d{4}-\d{2}-\d{2}", case.reference))
    for found in named:
        days += [found + timedelta(days=d) for d in (-1, 0, 1)]
    if len(named) > 1:
        # Days inside the window the query names, on every weekday.
        length = (named[-1] - named[0]).days
        step = max(1, length // 40)
        step += step % 7 == 0
        days += [named[0] + timedelta(days=d) for d in range(0, length + 1, step)]
    codes = [code for _, code in event.states]
    areas = list(event.permitted_areas)
    if seed % 3 == 1:
        codes = rng.sample(codes, 2)
        areas = rng.sample(areas, max(1, len(areas) - 2))
    size = (0, 3, 6, 10, 14, 18, 24, 30)[seed]
    details: list[dict] = []
    parents: list[dict] | None = [] if isinstance(r, RelatedRelease) else None
    for entity in range(1, size + 1):
        count = rng.choice((0, 1, 1, 2, 3, 5, 8)) if parents is not None else rng.choice((1, 1, 2, 3, 5, 8))
        home = rng.choice(areas)
        own: list[dict] = []
        for _ in range(count):
            place = home if rng.random() < 0.6 else rng.choice(areas)
            if rng.random() < 0.08:
                place = "Elsewhere"
            own.append(
                detail(
                    entity,
                    rng.choice(days).isoformat(),
                    rng.choice(codes),
                    place,
                    rng.choice(units),
                    rng.choice(cents),
                    rng.random() < 0.3,
                )
            )
        details += own
        if parents is not None and isinstance(r, RelatedRelease):
            first = min((x["day"] for x in own), default=rng.choice(days).isoformat())
            opened = date.fromisoformat(first) - timedelta(days=rng.choice((0, 0, 1, 3, 9)))
            region = rng.choice(r.permitted_zones) if rng.random() > 0.1 else "Nowhere"
            parents.append(parent(entity, opened.isoformat(), rng.choice(cents), region))
    rng.shuffle(details)
    return details, parents


@cache
def judged(case: Case) -> tuple[str, str]:
    """(stage, verdict) of one question: the verdict is "exact", "wrong", "vacuous" (the
    populations give one figure only) or "" when nothing is offered."""
    r = RELEASES[case.release]
    found = span_evidence.read(case.question, r)
    if found.stage not in ("single", "several"):
        return found.stage, ""
    assert case.reference, f"{case.key} is offered and has no reference query"
    truth = []
    agree = [True] * len(found.options)
    for seed in SEEDS:
        details, parents = population(case, seed)
        value = run(case.reference, r, details, parents)
        want = int(value)  # type: ignore[call-overload]
        truth.append(want)
        for i, option in enumerate(found.options):
            agree[i] = agree[i] and execute(option.sql, r, details, parents) == want
    if len(set(truth)) < 2:
        return found.stage, "vacuous"
    return found.stage, "exact" if any(agree) and (found.stage == "several" or all(agree)) else "wrong"


@pytest.mark.parametrize("case", CASES, ids=[c.key for c in CASES])
def test_a_question_is_exact_or_offers_no_calculation(case: Case) -> None:
    stage, verdict = judged(case)
    assert verdict in ("exact", ""), (case.key, stage, verdict)
    if case.kind == "absent":
        assert stage in ("refused", "none")
    assert stage == case.outcome, (case.key, span_evidence.read(case.question, RELEASES[case.release]).reason)


@pytest.mark.parametrize("name", sorted(REACH))
def test_the_reach_of_a_set_is_as_recorded(name: str) -> None:
    reach = dict(single=0, several=0, refused=0, wrong=0)
    for case in SETS[name]:
        stage, verdict = judged(case)
        if case.kind == "absent":
            assert stage in ("refused", "none")
        elif verdict not in ("exact", ""):
            reach["wrong"] += 1
        else:
            reach[stage if stage in ("single", "several") else "refused"] += 1
    assert reach == REACH[name]


@pytest.mark.parametrize("case", CASES, ids=[c.key for c in CASES])
def test_the_span_path_alone_offers_none_of_these_as_a_checked_plan(case: Case) -> None:
    r = RELEASES[case.release]
    assert span_path.kind(case.question, r) != "span"


@pytest.mark.parametrize("case", [c for c in CASES if c.outcome != "refused"], ids=lambda c: c.key)
def test_an_offered_question_is_a_bounded_choice_on_the_opt_in_path(case: Case) -> None:
    r = RELEASES[case.release]
    found = span_evidence.read(case.question, r)
    body = span_evidence_path.request(case.question, r)
    forms = body["response_schema"]["oneOf"]
    assert [sorted(f["properties"]) for f in forms] == [["choice"], ["skip"]]
    assert len(forms[0]["properties"]["choice"]["enum"]) == len(found.options)
    assert span_evidence_path.kind(case.question, r) == "span"

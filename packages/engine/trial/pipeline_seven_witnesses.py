"""Hand-written witness populations for businesses 51, 52 and 53.

Each population is small enough to compute by hand. It holds the raw rows before the release leaves out
the places it does not list, so every business carries rows in an unlisted place: the dye house Indigo
(51), the region Fen and the workshop Anvil (52), and the network Tundra (53).
"""


def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    """Return the parent rows and the detail rows of the witness population of one business."""
    if domain == 51:
        return [], _dye_treatments()
    if domain == 52:
        return _work_orders(), _maintenance_operations()
    if domain == 53:
        return [], _instrument_checks()
    raise ValueError(f"unknown domain: {domain}")


def _hold_instruction(note: str | None) -> bool:
    """True when one line of the note, lines split on a line feed, is exactly the marker."""
    if note is None:
        return False
    return any(line == "HOLD" for line in note.split("\n"))


def _undocumented(note: str | None) -> bool:
    """True when the note is absent, empty, or made only of spaces and tabs."""
    if note is None:
        return True
    return note.strip(" \t") == ""


def _exact_hold(note: str | None) -> bool:
    """True when the whole note is exactly the marker."""
    return note == "HOLD"


def _dye_treatments() -> list[tuple]:
    # (treatment_id, batch_id, treatment_day, process_code, fabric_metres, dye_cost_cents, colour_note,
    #  dye_house)
    rows = [
        # Fixed treatments around the Flax spring window and the 120-metre boundary.
        (101, 10, "2026-03-01", "X", 121, 1500, None, "Flax"),
        (102, 10, "2026-05-31", "X", 200, 1800, "batch ok", "Flax"),
        (103, 11, "2026-04-10", "X", 120, 1200, None, "Flax"),
        (104, 12, "2026-06-01", "X", 300, 2000, None, "Flax"),
        (105, 13, "2026-04-15", "X", 500, 3000, None, "Indigo"),
        (106, 14, "2026-04-20", "R", 400, 900, None, "Flax"),
        (107, 15, "2026-05-05", "X", 150, 1600, None, "Flax"),
        (108, 16, "2026-02-28", "X", 130, 1300, None, "Flax"),
        (109, 17, "2026-04-01", "X", -200, 1000, None, "Flax"),
        # Tinted treatments per house across 2024 to 2027.
        (201, 30, "2025-02-10", "T", 100, 500, None, "Amber"),
        (202, 30, "2026-02-10", "T", 130, 500, None, "Amber"),
        (203, 31, "2027-01-01", "T", 500, 500, None, "Amber"),
        (204, 31, "2024-12-31", "T", 400, 500, None, "Amber"),
        (205, 32, "2025-01-05", "T", 60, 500, None, "Madder"),
        (206, 32, "2026-01-20", "T", 40, 500, None, "Madder"),
        (207, 33, "2026-07-07", "T", 25, 500, None, "Lichen"),
        (208, 34, "2025-08-08", "T", 100, 500, None, "Flax"),
        (209, 34, "2026-08-08", "T", 150, 500, None, "Flax"),
        (210, 34, "2026-09-09", "T", -30, 500, None, "Flax"),
        (211, 35, "2026-03-03", "T", 1000, 500, None, "Indigo"),
        # Madder treatment days around 2025.
        (301, 40, "2025-03-03", "B", 80, 400, None, "Madder"),
        (302, 40, "2025-03-05", "R", 80, 400, None, "Madder"),
        (303, 41, "2025-03-05", "B", 70, 400, None, "Madder"),
        (304, 41, "2025-06-10", "R", 90, 400, None, "Madder"),
        (305, 42, "2025-06-30", "B", 60, 400, None, "Madder"),
        (306, 42, "2025-12-31", "R", 60, 400, None, "Madder"),
        (307, 43, "2024-06-01", "B", 50, 400, None, "Madder"),
        # Scoured totals per batch and notes near the hold marker.
        (401, 20, "2024-04-01", "S", 100, 300, None, "Amber"),
        (402, 20, "2024-04-02", "S", 50, 2500, "HOLD", "Lichen"),
        (403, 20, "2024-05-01", "R", 0, -400, "rinse done\nHOLD", "Amber"),
        (404, 20, "2024-05-02", "B", 10, 700, "hold", "Amber"),
        (405, 20, "2024-05-03", "B", 10, 650, " HOLD", "Lichen"),
        (406, 20, "2024-05-04", "B", 10, 9999, "HOLD", "Indigo"),
        (407, 21, "2024-04-01", "S", 150, 5000, "HOLD", "Amber"),
        (408, 22, "2024-04-01", "S", 200, 8000, "HOLD", "Lichen"),
        (409, 22, "2024-04-03", "S", -60, 100, None, "Lichen"),
        (410, 23, "2024-04-04", "S", 1000, 7000, "HOLD", "Indigo"),
        (411, 20, "2024-05-05", "R", 5, 1100, "HOLD \nnext", "Amber"),
    ]
    return [row + (_hold_instruction(row[6]),) for row in rows]


def _work_orders() -> list[tuple]:
    # (work_order_id, request_day, authorised_cents, service_region)
    return [
        (1, "2026-02-01", 20000, "Heath"),
        (2, "2025-11-15", 10000, "Basin"),
        (3, "2026-03-10", 10000, "Orchard"),
        (4, "2026-01-01", -5000, "Iron Valley"),
        (5, "2025-12-31", 50000, "Iron Valley"),
        (6, "2026-05-05", 5000, "Heath"),
        (7, "2026-04-04", 25000, "Basin"),
        (8, "2027-01-01", 40000, "Orchard"),
        (9, "2026-06-01", 90000, "Fen"),
    ]


def _maintenance_operations() -> list[tuple]:
    # (operation_id, work_order_id, operation_day, outcome_code, labour_minutes, charge_cents,
    #  technician_note, workshop)
    rows = [
        # Paused operations around the Piston second-half window and the 15,000-cent boundary.
        (501, 1, "2026-07-01", "P", 90, 15000, None, "Piston"),
        (502, 1, "2026-12-31", "P", 75, -500, "", "Piston"),
        (503, 1, "2026-08-01", "P", 200, 15001, "belt worn", "Piston"),
        (504, 1, "2026-06-30", "P", 300, 100, " \t ", "Piston"),
        (505, 1, "2026-09-01", "A", 250, 100, "started", "Piston"),
        (506, 2, "2026-09-02", "P", 400, 100, None, "Anvil"),
        (507, 9, "2026-09-03", "P", 500, 100, None, "Piston"),
        (508, 1, "2027-01-01", "P", 350, 100, " ok ", "Piston"),
        # Operations of the Basin region.
        (601, 2, "2025-12-01", "Q", 100, 1000, None, "Spindle"),
        (602, 2, "2026-01-10", "P", 60, 2000, "waiting part", "Pulley"),
        (603, 7, "2026-04-10", "C", 20, 3000, "done", "Pulley"),
        (604, 7, "2026-04-11", "Q", 40, 500, "", "Spindle"),
        (605, 7, "2026-04-12", "K", 30, 0, None, "Spindle"),
        (606, 7, "2026-04-13", "P", 50, 100, "\t", "Piston"),
        # Completed operations of Heath, Iron Valley, Orchard and Fen.
        (701, 1, "2026-02-01", "C", 30, 15000, "done", "Spindle"),
        (702, 1, "2026-03-03", "C", 30, 11000, None, "Pulley"),
        (703, 1, "2026-01-20", "C", 30, -1000, "credit", "Spindle"),
        (704, 1, "2026-05-01", "C", 30, 500, None, "Anvil"),
        (711, 5, "2026-01-15", "C", 45, 46000, "replaced pump", "Piston"),
        (721, 3, "2026-03-20", "C", 10, 60000, None, "Spindle"),
        (722, 8, "2027-01-05", "C", 10, -15000, "refund", "Pulley"),
        (731, 9, "2026-07-07", "C", 10, 99000, None, "Spindle"),
    ]
    return [row + (_undocumented(row[6]),) for row in rows]


def _instrument_checks() -> list[tuple]:
    # (check_id, station_id, check_day, diagnosis_code, reading_count, adjustment_cents, observer_note,
    #  network_name)
    rows = [
        # Passed checks in Estuary around the -2,500-cent boundary.
        (801, 7, "2025-01-01", "V", 10, -2500, None, "Estuary"),
        (802, 6, "2025-01-02", "V", 10, -3000, None, "Estuary"),
        (803, 2, "2025-01-03", "V", 10, -2499, None, "Estuary"),
        (804, 3, "2025-01-04", "V", 10, 2500, None, "Estuary"),
        (805, 4, "2025-01-05", "L", 10, -5000, None, "Estuary"),
        (806, 5, "2025-01-06", "V", 10, -9000, None, "Tundra"),
        (807, 6, "2025-01-07", "V", 10, -4000, None, "Estuary"),
        # Power fault checks in Marsh and Dune.
        (811, 10, "2025-02-01", "E", 5, 1200, None, "Marsh"),
        (812, 10, "2025-02-02", "E", 5, -300, None, "Marsh"),
        (813, 11, "2025-02-03", "E", 5, 2000, None, "Dune"),
        (814, 11, "2025-02-04", "E", 5, -700, None, "Dune"),
        (815, 12, "2025-02-05", "E", 5, 5000, None, "Tundra"),
        (816, 10, "2025-02-06", "W", 5, 800, None, "Marsh"),
        # Drift checks in Prairie around the last quarter of 2025 and its weekends.
        (821, 20, "2025-10-01", "D", 3, 0, None, "Prairie"),
        (822, 21, "2025-10-01", "D", 3, 0, None, "Prairie"),
        (823, 20, "2025-10-04", "D", 3, 0, None, "Prairie"),
        (824, 20, "2025-10-05", "D", 3, 0, None, "Prairie"),
        (825, 20, "2025-12-31", "D", 3, 0, None, "Prairie"),
        (826, 20, "2025-09-30", "D", 3, 0, None, "Prairie"),
        (827, 20, "2025-11-03", "L", 3, 0, None, "Prairie"),
        (828, 22, "2025-11-04", "D", 3, 0, None, "Tundra"),
        (829, 21, "2025-11-05", "D", 3, 0, None, "Prairie"),
        (830, 22, "2025-10-03", "D", 3, 0, None, "Prairie"),
        # Stations with hold markers and notes near the marker.
        (841, 30, "2026-01-10", "V", 7, 0, "HOLD", "Ridge"),
        (842, 30, "2026-01-11", "L", 8, 0, "HOLD", "Dune"),
        (843, 31, "2026-01-12", "V", 9, 0, "HOLD", "Ridge"),
        (844, 31, "2026-01-13", "V", 9, 0, "HOLD", "Marsh"),
        (845, 31, "2026-01-14", "V", 9, 0, "hold", "Marsh"),
        (846, 32, "2026-01-15", "V", 1, 0, "HOLD", "Tundra"),
        (847, 32, "2026-01-16", "V", 1, 0, "HOLD", "Ridge"),
        (848, 32, "2026-01-17", "V", 1, 0, "HOLD", "Ridge"),
        (849, 30, "2026-01-18", "V", 40, 0, None, "Ridge"),
        (850, 30, "2026-01-19", "W", -15, 0, "HOLD ", "Ridge"),
        (851, 30, "2026-01-20", "V", 100, 0, None, "Tundra"),
        (852, 30, "2026-01-21", "D", 12, 0, "checked\nHOLD", "Marsh"),
    ]
    return [row + (_exact_hold(row[6]),) for row in rows]

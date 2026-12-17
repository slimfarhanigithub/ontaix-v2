"""Fixed parameters of the reference data: calendar, plants and the figures the first-day screens show."""

from datetime import date, datetime

DEFAULT_SEED = 20261125
GENERATOR_VERSION = "1.0.0"

# The generator's calendar: the first order and the moment the data is read ("as of").
FIRST_DAY = date(2025, 1, 2)
CUTOFF = datetime(2026, 11, 25, 6, 0, 0)

# Windows whose figures are planted exactly.
NOV_FROM = date(2026, 11, 1)
NOV_TO = date(2026, 11, 26)  # exclusive: 1-25 Nov 2026
OCT_FROM = date(2026, 10, 1)
OCT_TO = date(2026, 11, 1)
SEP_FROM = date(2026, 9, 1)
SEP_TO = date(2026, 10, 1)

# The three periods of the process figures, end exclusive.
PROCESS_PERIODS = {
    "2026-09": (datetime(2026, 9, 1), datetime(2026, 10, 1)),
    "2026-10": (datetime(2026, 10, 1), datetime(2026, 11, 1)),
    "2026-11-01..25": (datetime(2026, 11, 1), CUTOFF),
}

# Plants: code, name, country, city. The reference company itself stays unnamed.
PLANTS = [
    ("P100", "Brno", "CZ", "Brno"),
    ("P200", "Ulm", "DE", "Ulm"),
    ("P300", "Lyon", "FR", "Lyon"),
    ("P400", "Gdansk", "PL", "Gdansk"),
    ("P500", "Tilburg", "NL", "Tilburg"),
    ("P600", "Porto", "PT", "Porto"),
]
# Share of order volume per plant (Porto is the small plant of the planted noise).
PLANT_WEIGHTS = {"P100": 0.24, "P200": 0.22, "P300": 0.18, "P400": 0.15, "P500": 0.15, "P600": 0.06}

# Row counts of the first-day screens (discovery proposals, concept states).
N_VENDORS = 1284
N_MATERIALS = 8940
N_PURCHASING_GROUPS = 23
N_ORDERS = 48210
N_CONFIRMATIONS = 44870
N_DELIVERIES = 61930
N_GOODS_RECEIPTS = 60480

PO_STATES = ["CR", "AP", "SE", "CF", "RC", "CL"]
PO_STATE_NAMES = {
    "CR": "Created",
    "AP": "Approved",
    "SE": "Sent",
    "CF": "Confirmed",
    "RC": "Received",
    "CL": "Closed",
}
PO_STATE_TARGETS = {"CR": 130, "AP": 290, "SE": 212, "CF": 1780, "RC": 510, "CL": 45288}

DELIVERY_STATES = ["AN", "SH", "AR"]
DELIVERY_STATE_NAMES = {"AN": "Announced", "SH": "Shipped", "AR": "Arrived"}
DELIVERY_STATE_TARGETS = {"AN": 720, "SH": 480, "AR": 60730}

# Late delivery and On-time delivery rate, 1-25 Nov 2026 (screens S20, S22) and October 2026.
NOV_DELIVERIES = 2480
NOV_NOT_EVALUATED = 74
NOV_LATE = 130
OCT_ON_TIME_RATE = 93.9

# Missing promised dates: 3.0% of purchase orders.
MISSING_PROMISED_SHARE = 0.030

# Process deviations planted in 1-25 Nov 2026 (process map).
NOV_REWORK = 82
NOV_SKIPPED = 37

# Defects.
N_DUPLICATE_VENDOR_GROUPS = 19
N_ORPHAN_INVOICE_LINES = 317
N_DUPLICATE_RECEIPT_NUMBERS = 17
N_BLOCKED_SUPPLIERS_WITH_OPEN_ORDERS = 14

# Value above which an order needs a second approval (P6 pattern 2).
SECOND_APPROVAL_LIMIT_EUR = 25000.0

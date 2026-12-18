"""The material of the knowledge item "Purchase-to-pay workshop": two workshop transcripts and three
documents, every sentence with the result it must get, and the statements they must produce.

The text is the material as a person uploads it; nothing here is read by the generator's data. The
figures a statement is checked against are computed in `refdata.knowledge` from the generated files.

Sentence results: "Used" (the evidence of at least one statement), "No fact" (on the topic, no
statement uses it), "Off topic" (side talk). Every off-topic sentence belongs to one planted segment.

Part origins: "Said" (the words of `said_as`, or of the value, are in the quotes), "Inferred" (taken
from the sentence named in `source`, or from the speaker), "Not said". A required part that is not
said raises a question and stays empty.
"""

from __future__ import annotations

SAID = "Said"
INFERRED = "Inferred"
NOT_SAID = "Not said"

USED = "Used"
NO_FACT = "No fact"
OFF_TOPIC = "Off topic"

KNOWLEDGE_ITEM = {
    "name": "Purchase-to-pay workshop",
    "workspace": "Operations",
    "folder": "Procurement",
    "topic": "How we buy from suppliers: purchase orders from creation to delivery, the receipt and quality "
    "check of goods, supplier contracts, and supplier invoices until they are paid.",
}

# What each connected ontology describes, typed when the ontology is created.
ONTOLOGY_DESCRIPTIONS = {
    "Operations": "How we buy from suppliers and receive goods: suppliers, contracts, purchase orders, deliveries, "
    "goods receipts, warehouses, stock and quality.",
    "Finance": "How supplier invoices are checked, charged to cost centres against their budgets, corrected and paid.",
}

SPEAKERS = [
    {
        "id": "NORA",
        "name": "Nora",
        "role": "Facilitator",
        "team": "Data team",
        "voice": {"gender": "female", "age_band": "40-49", "accent": "Irish English"},
    },
    {
        "id": "TOMAS",
        "name": "Tomas",
        "role": "Purchasing lead",
        "team": "Operations",
        "voice": {"gender": "male", "age_band": "50-59", "accent": "Czech-accented English"},
    },
    {
        "id": "INES",
        "name": "Ines",
        "role": "Logistics planner",
        "team": "Operations",
        "voice": {"gender": "female", "age_band": "30-39", "accent": "Portuguese-accented English"},
    },
    {
        "id": "MAREK",
        "name": "Marek",
        "role": "Quality engineer",
        "team": "Operations",
        "voice": {"gender": "male", "age_band": "20-29", "accent": "Polish-accented English"},
    },
    {
        "id": "CLAIRE",
        "name": "Claire",
        "role": "Accounts payable lead",
        "team": "Finance",
        "voice": {"gender": "female", "age_band": "50-59", "accent": "French-accented English"},
    },
    {
        "id": "HENRIK",
        "name": "Henrik",
        "role": "Controller",
        "team": "Finance",
        "voice": {"gender": "male", "age_band": "30-39", "accent": "Dutch-accented English"},
    },
]


def F(key: str, text: str) -> dict:
    """A sentence that is the evidence of at least one statement."""
    return {"key": key, "text": text, "result": USED}


def N(text: str) -> dict:
    """A sentence on the topic that no statement uses."""
    return {"key": None, "text": text, "result": NO_FACT}


def O(segment: str, text: str) -> dict:  # noqa: E743
    """A sentence of side talk, in one planted segment."""
    return {"key": None, "text": text, "result": OFF_TOPIC, "segment": segment}


# A transcript is a list of turns: (speaker, sentences), or a pause in seconds. Times are computed.
WORKSHOP_1 = [
    ("NORA", [O("start", "Good morning, everyone."), O("start", "Henrik, are you on the line?")]),
    (
        "HENRIK",
        [O("start", "Yes, I can hear you."), O("start", "The video froze for a moment, but the sound is fine.")],
    ),
    ("MAREK", [O("start", "Someone has an open microphone, I can hear typing.")]),
    ("TOMAS", [O("start", "Sorry, that was me, it is muted now.")]),
    (
        "NORA",
        [
            N("Today we describe how we buy, from the purchase order to the payment of the invoice."),
            N("Each of you says how it works in your own words, and I only ask questions."),
            N("We start with purchasing, then the warehouse and quality, then finance."),
        ],
    ),
    ("NORA", [N("Tomas, who do we buy from?")]),
    (
        "TOMAS",
        [
            F("sup_def", "A supplier is a company we buy materials from."),
            F("sup_num", "Each supplier has a supplier number."),
            F("sup_props", "For every supplier we keep the name, the country, the VAT number and the payment terms."),
            F("sup_blk", "A supplier can be blocked."),
        ],
    ),
    ("NORA", [N("What happens when a supplier is blocked?")]),
    (
        "TOMAS",
        [
            F(
                "rule_blk",
                "A purchase order that is not yet received and is placed with a blocked supplier is critical.",
            ),
            N("We look at those every morning."),
        ],
    ),
    ("NORA", [N("And what is a purchase order exactly?")]),
    (
        "TOMAS",
        [
            F("po_def", "A purchase order is our order to a supplier for one or more materials."),
            F("po_props", "A purchase order has a number, a net value and a promised date."),
            F("po_prom", "The promised date is the date by which the supplier must deliver."),
        ],
    ),
    (
        "TOMAS",
        [
            F("pol_def", "A purchase order line is one material on the order, with a quantity and a net price."),
            F("pol_rel", "A purchase order has one or more purchase order lines."),
            F("mat_rel", "Each purchase order line orders one material."),
        ],
    ),
    ("NORA", [N("What is a material for you?")]),
    (
        "TOMAS",
        [
            F("mat_def", "A material is anything we buy and keep under a material number, from screws to packaging."),
            F("mat_grp", "Materials are grouped in material groups."),
        ],
    ),
    ("NORA", [N("Who places the orders?")]),
    (
        "TOMAS",
        [
            F("buy_def", "A buyer is the purchasing group that looks after a set of materials."),
            F("buy_rel", "The buyer places the purchase order."),
            F("buy_code", "Each buyer has a code and a name."),
        ],
    ),
    ("NORA", [N("And for which site?")]),
    (
        "TOMAS",
        [
            F("plant_def", "A plant is one of our factories."),
            F("plant_code", "Each plant has a plant code and a name."),
        ],
    ),
    ("NORA", [N("Walk me through the life of a purchase order.")]),
    (
        "TOMAS",
        [
            F("ps_create", "The buyer creates the purchase order, and it is in the state Created."),
            F(
                "ps_appr",
                "When the buyer submits it, the purchasing manager approves the purchase order, and it becomes "
                "Approved.",
            ),
        ],
    ),
    (
        "TOMAS",
        [
            F("ps_send", "An order is approved before it is sent."),
            F(
                "ps_send2",
                "Once the purchase order is approved, the buyer sends it to the supplier, and it becomes Sent.",
            ),
        ],
    ),
    (
        "TOMAS",
        [
            F("ps_conf", "The supplier then confirms the purchase order, and it becomes Confirmed."),
            F(
                "oc_def",
                "An order confirmation is the answer of the supplier that accepts the order and gives a confirmed "
                "delivery date.",
            ),
            F("oc_rel", "Each order confirmation confirms one purchase order."),
        ],
    ),
    ("NORA", [N("And when the supplier does not confirm?")]),
    (
        "TOMAS",
        [
            F("rule_unc", "An order is unconfirmed when the supplier has not confirmed it within two working days."),
            F("rule_unc_str", "Then we chase the supplier, it is a warning, not a crisis."),
        ],
    ),
    ("NORA", [N("Do you measure that?")]),
    (
        "TOMAS",
        [
            F(
                "met_conf",
                "We follow the confirmation rate: the share of the purchase orders sent in a month that the "
                "supplier confirms.",
            )
        ],
    ),
    (
        "TOMAS",
        [
            F(
                "ps_recv",
                "When the delivery arrives at the plant, the warehouse receives the purchase order, and it becomes "
                "Received.",
            ),
            F(
                "ps_close",
                "When everything is received and the invoice is posted, the buyer closes the purchase order, and "
                "it becomes Closed.",
            ),
        ],
    ),
    ("NORA", [N("Is that the same for every order?")]),
    ("TOMAS", [N("Mostly, yes."), N("There are always exceptions, but that is the normal path.")]),
    ("NORA", [N("You use the words open order a lot."), N("What does it mean for you?")]),
    (
        "TOMAS",
        [
            F(
                "oo_ops",
                "For us an open order is a purchase order that is not yet received: Created, Approved, Sent or "
                "Confirmed.",
            )
        ],
    ),
    (
        "TOMAS",
        [
            F(
                "one_sup",
                "A supplier supplies our purchase orders, and a purchase order always goes to exactly one supplier.",
            ),
            F("con_def", "A supplier contract binds a supplier to our prices and penalties for a period."),
            N("The details are in the contract document, I will share it."),
        ],
    ),
    ("NORA", [N("Ines, what happens on your side when goods come in?")]),
    (
        "INES",
        [
            F(
                "del_def",
                "An inbound delivery is the goods that the supplier announces for an order and that arrive at one "
                "of our plants.",
            ),
            F("del_rel", "One purchase order can be delivered by several inbound deliveries."),
            F("del_props", "We record when the delivery was announced and the date it was received."),
            F("po_alias", "On the shop floor we just say PO for a purchase order."),
        ],
    ),
    ("NORA", [N("When is a delivery late?")]),
    (
        "INES",
        [
            F("rule_late", "A delivery is late when it is received after the promised date of its purchase order."),
            F("rule_late_str", "That is a warning for us."),
            F(
                "met_otd",
                "We measure the on-time delivery rate every month: the share of deliveries received on or before "
                "the promised date.",
            ),
        ],
    ),
    (
        "INES",
        [
            F(
                "gr_def",
                "A goods receipt is the posting in the warehouse system when the goods are counted in at the dock.",
            ),
            F("gr_po", "The goods receipt carries the number of the purchase order it receives."),
            F("gr_dn", "It also carries the number of the delivery note of the supplier."),
        ],
    ),
    ("NORA", [N("Marek, what does quality check?")]),
    (
        "MAREK",
        [
            F("grl_rel", "Each goods receipt has goods receipt lines."),
            F(
                "grl_def",
                "A goods receipt line is one material with its ordered quantity, its delivered quantity and its "
                "rejected quantity.",
            ),
            F("gr_alias", "In quality we just say GR for a goods receipt."),
        ],
    ),
    (
        "MAREK",
        [
            F(
                "met_rej",
                "Every month we report the rejection rate, the rejected quantity as a share of the delivered quantity.",
            ),
        ],
    ),
    (
        "MAREK",
        [
            F("cert", "Every supplier has a quality certificate with an expiry date."),
            F("rule_cert", "When the certificate of an active supplier has expired, that is a warning as well."),
        ],
    ),
    ("NORA", [N("Is there anything else about deliveries before we move on?")]),
    ("INES", [N("I think that covers it.")]),
    ("MAREK", [O("off_topic_1", "Before we move on, did anyone watch the match last night?")]),
    ("TOMAS", [O("off_topic_1", "Only the second half."), O("off_topic_1", "The referee was terrible.")]),
    ("INES", [O("off_topic_1", "I fell asleep before the end.")]),
    ("NORA", [N("Claire, how does an invoice reach you?")]),
    (
        "CLAIRE",
        [
            F("sup_fin", "For us a supplier is also a company we buy materials from, with the same supplier number."),
            F("vendor", "In the finance system suppliers are called vendors."),
            F("inv_def", "An invoice is the bill a supplier sends us for a purchase order."),
            F("inv_rel", "Each invoice bills one purchase order."),
            F(
                "inv_props",
                "An invoice has an invoice number, an invoice date, a due date, a net amount and a tax amount.",
            ),
        ],
    ),
    (
        "CLAIRE",
        [
            F("invl_def", "An invoice line is one quantity at one unit price."),
            F("invl_has", "An invoice has invoice lines."),
            F("invl_never", "There is never an invoice line without its invoice."),
            F("item_alias", "What you call a purchase order line is an order item for us."),
        ],
    ),
    (
        "CLAIRE",
        [
            F("cn_def", "A credit note is a document from the supplier that corrects an invoice."),
        ],
    ),
    ("NORA", [N("What do you check before you pay?")]),
    (
        "CLAIRE",
        [
            F(
                "ps_post",
                "When a purchase order is received, we expect its invoice, and when the invoice arrives we post the "
                "invoice, and it is Posted.",
            ),
            F(
                "rule_inv",
                "An invoice that is more than two percent above the value of its purchase order is blocked, and the "
                "buyer gets a warning.",
            ),
        ],
    ),
    (
        "CLAIRE",
        [
            F(
                "ps_follow",
                "When an invoice is blocked, the buyer of the order follows up with the supplier, and once the price "
                "is cleared the invoice goes back to Posted.",
            ),
            F("ps_pay", "On the due date we pay the invoice, and it is Paid."),
            F("pay_def", "A payment is the transfer that settles an invoice."),
            F("bank", "We also keep the bank account of each supplier."),
        ],
    ),
    ("NORA", [N("Claire, what is an open order for finance?")]),
    (
        "CLAIRE",
        [
            F(
                "oo_fin",
                "For us an open order is a purchase order whose goods are received but for which no invoice has "
                "been posted yet.",
            ),
            N("So we probably mean different things."),
        ],
    ),
    ("TOMAS", [N("That is not what we mean in purchasing.")]),
    ("NORA", [N("I will note both meanings.")]),
    ("NORA", [O("break", "Let us take a ten-minute break."), O("break", "The coffee is in the room next door.")]),
    ("HENRIK", [O("break", "I will stay on the line, just muted.")]),
    600,
    ("NORA", [O("break", "Is everyone back?")]),
    (
        "HENRIK",
        [
            O("break", "Yes, back."),
            O("break", "My brother's firm pays all its suppliers within a week, by the way, imagine that."),
        ],
    ),
    ("CLAIRE", [O("break", "Lucky them.")]),
    ("NORA", [N("Henrik, what does controlling look at?")]),
    (
        "HENRIK",
        [
            F("cc_def", "A cost centre is a part of our organisation that carries costs."),
            F("cc_rel", "Every invoice is charged to one cost centre."),
            F("cc_props", "Each cost centre has a code, a name and the plant it belongs to."),
            F("bud_def", "A budget is the amount a cost centre may spend in a month."),
            F("bud_rel", "The budget is set for each cost centre and each month."),
        ],
    ),
    (
        "HENRIK",
        [
            F(
                "met_bud",
                "Budget consumption is the invoiced amount as a share of the budget of the cost centre, by month.",
            ),
            N("The rest of our reporting is in the invoice checking procedure."),
        ],
    ),
    ("INES", [N("Can I ask a question about the promised date?"), N("Who changes it when the supplier is late?")]),
    ("TOMAS", [N("Good question, I am not sure."), N("I will check and come back to you.")]),
    ("HENRIK", [O("off_topic_2", "By the way, the car park at the east gate is closed from Monday.")]),
    ("CLAIRE", [O("off_topic_2", "Again?"), O("off_topic_2", "Where are we supposed to park?")]),
    ("HENRIK", [O("off_topic_2", "Behind the canteen, they said.")]),
    ("CLAIRE", [O("off_topic_2", "Then I am taking the bus.")]),
    ("NORA", [O("end", "That is all for today."), O("end", "Thank you all, I will send the notes tomorrow.")]),
    ("TOMAS", [O("end", "Thanks, Nora.")]),
    ("CLAIRE", [O("end", "Have a good weekend, everyone.")]),
    ("INES", [O("end", "Bye.")]),
]

WORKSHOP_2 = [
    ("NORA", [O("start", "Hello again, everyone."), O("start", "Can you all hear me?")]),
    ("INES", [O("start", "Yes, loud and clear.")]),
    ("NORA", [N("Today we add the warehouse and the supplier contacts that we did not cover last time.")]),
    (
        "TOMAS",
        [
            F("sup_again", "As we said last time, a supplier is a company we buy materials from."),
            F(
                "late_again",
                "And a delivery is late when it is received after the promised date of its purchase order.",
            ),
        ],
    ),
    (
        "TOMAS",
        [
            F("contact_def", "A supplier contact is a person at the supplier we talk to, with a name and a role."),
            F("contact_rel", "Each supplier has one or more supplier contacts."),
            F("contact_props", "We keep the email address and the phone number of each contact."),
        ],
    ),
    (
        "INES",
        [
            F("wh_def", "A warehouse is a store in one of our plants."),
            F("stock_def", "A stock level is the quantity of one material we hold in one warehouse."),
            F("stock_rel", "Every stock level is held in a warehouse."),
            F("stock_min", "Each stock level has a minimum stock."),
            F("rule_min", "When the stock is below the minimum stock, the planner gets a warning."),
            F("out_def", "An outbound delivery is the goods we send out of a warehouse."),
        ],
    ),
    (
        "CLAIRE",
        [
            F("cn_reason", "Every credit note carries a reason."),
            F("inv_again", "And as I said, each invoice bills one purchase order."),
        ],
    ),
    ("NORA", [O("end", "That is all, thank you."), O("end", "Talk to you next week.")]),
    ("CLAIRE", [O("end", "Bye.")]),
]

# A document is a list of pages; a page is a list of paragraphs; a paragraph is a list of sentences.
# A paragraph marked heading=True is rendered as a Markdown heading.
DOC_CONTRACTS = [
    [
        {"heading": True, "sentences": [N("Supplier contracts and penalties")]},
        {"sentences": [N("Owner: purchasing."), N("Last review: March 2026.")]},
        {
            "sentences": [
                F(
                    "d1_def",
                    "A supplier contract binds one supplier to agreed prices and penalties from its valid-from date "
                    "to its valid-to date.",
                )
            ]
        },
        {
            "sentences": [
                F("d1_pen", "Each contract sets a penalty rate per week of delay and a penalty cap."),
                F(
                    "d1_consign",
                    "A penalty applies to each late consignment: the goods that the supplier announces for an order "
                    "and that arrive at one of our plants.",
                ),
                F(
                    "d1_claim",
                    "A penalty claim is the amount we claim from a supplier for a late delivery under its contract.",
                ),
            ]
        },
    ],
    [
        {"heading": True, "sentences": [N("Prices")]},
        {
            "sentences": [
                F("d1_pl", "A price list entry is the unit price of one material from one supplier for one month."),
            ]
        },
        {
            "sentences": [
                F(
                    "d1_rule",
                    "The net price on a purchase order line must not be more than two percent above the price list "
                    "of the supplier for the month of the order.",
                ),
                F("d1_rule_str", "A higher price is reported to the buyer as a warning."),
            ]
        },
        {"sentences": [N("Questions about this document go to the purchasing team.")]},
    ],
]

DOC_RECEIPT_FR = [
    [
        {"heading": True, "sentences": [N("Procédure de réception des marchandises")]},
        {"sentences": [N("Usine de Lyon, version 4.")]},
        {
            "sentences": [
                F(
                    "fr_gr",
                    "Une réception est l'enregistrement dans le système de l'entrepôt lorsque les marchandises sont "
                    "comptées au quai.",
                )
            ]
        },
        {
            "sentences": [
                F("fr_dn", "Chaque réception doit porter le numéro du bon de livraison du fournisseur."),
                F("fr_dn_rule", "Une réception sans ce numéro est signalée comme un avertissement."),
            ]
        },
        {
            "sentences": [
                F(
                    "fr_part",
                    "Lorsqu'une ligne de réception livre moins que la quantité commandée, il s'agit d'une livraison "
                    "partielle, notée pour information.",
                )
            ]
        },
        {
            "sentences": [
                F("fr_rej", "La quantité refusée est saisie sur chaque ligne de réception."),
                F(
                    "fr_rej_rule",
                    "Quand une trop grande quantité est refusée sur une ligne de réception, le fournisseur reçoit un "
                    "avertissement.",
                ),
            ]
        },
        {"sentences": [N("Le responsable qualité valide cette procédure chaque année.")]},
    ]
]

DOC_INVOICES = [
    [
        {"heading": True, "sentences": [N("Invoice checking")]},
        {
            "sentences": [
                F("d3_match", "Every invoice is checked against the purchase order it bills before it is posted.")
            ]
        },
        {"sentences": [F("d3_due", "The due date of an invoice follows from the payment terms of the supplier.")]},
        {
            "sentences": [
                F(
                    "d3_met",
                    "Each month finance reports the credit note amount: the net amount of the credit notes dated in "
                    "the month.",
                )
            ]
        },
        {"sentences": [F("d3_cc", "Every invoice is charged to one cost centre.")]},
        {
            "sentences": [
                F(
                    "d3_inv_amount",
                    "Finance also reports the invoiced amount, the net amount of the invoices, for each plant.",
                ),
                F(
                    "d3_two_sup",
                    "One purchase order can be shared between several suppliers, and each of them sends its own "
                    "invoice.",
                ),
            ]
        },
        {"sentences": [N("This procedure applies from January 2026.")]},
    ]
]

# id, kind, file name, language, upload batch, title or date, content.
FILES = [
    {
        "id": "W1",
        "kind": "transcript",
        "file": "purchase-to-pay-workshop-1",
        "language": "en",
        "batch": 1,
        "title": "Purchase-to-pay workshop, session 1",
        "date": "2026-11-12",
        "content": WORKSHOP_1,
    },
    {
        "id": "D1",
        "kind": "document",
        "file": "supplier-contracts-and-penalties",
        "language": "en",
        "batch": 1,
        "title": "Supplier contracts and penalties",
        "content": DOC_CONTRACTS,
    },
    {
        "id": "D2",
        "kind": "document",
        "file": "procedure-reception-marchandises",
        "language": "fr",
        "batch": 1,
        "title": "Procédure de réception des marchandises",
        "content": DOC_RECEIPT_FR,
    },
    {
        "id": "D3",
        "kind": "document",
        "file": "invoice-checking",
        "language": "en",
        "batch": 1,
        "title": "Invoice checking",
        "content": DOC_INVOICES,
    },
    {
        "id": "W2",
        "kind": "transcript",
        "file": "purchase-to-pay-workshop-2",
        "language": "en",
        "batch": 2,
        "title": "Purchase-to-pay workshop, session 2",
        "date": "2026-11-26",
        "content": WORKSHOP_2,
    },
]


def said(value: str, said_as: str | None = None) -> dict:
    return {"value": value, "origin": SAID, "said_as": said_as or value}


def inferred(value: str, source: str) -> dict:
    """source: the key of the sentence it is taken from, or "speaker"."""
    return {"value": value, "origin": INFERRED, "source": source}


def not_said(question: str | None = None) -> dict:
    """A part nobody said. With a question it is required and raises that question; without one it is not
    required for this statement (a limit that is not a duration needs no "counted from")."""
    return {"value": None, "origin": NOT_SAID, "required": question is not None, "question": question}


# Each statement: id, type, wording (English), parts, evidence (FILE:key), check (what the data is asked).
# check kinds: concept, property, relationship, relationship_contradicted, rule, metric, transition,
# skipped_state, query, no_column, no_data, open_question, same_as.
STATEMENTS = [
    # Concepts
    {
        "id": "ST01",
        "type": "concept",
        "wording": "A supplier is a company we buy materials from.",
        "parts": {"name": said("Supplier"), "definition": said("a company we buy materials from")},
        "evidence": ["W1:sup_def", "W1:sup_fin", "W2:sup_again"],
        "check": {"kind": "concept", "concept": "Supplier"},
    },
    {
        "id": "ST02",
        "type": "concept",
        "wording": "A purchase order is our order to a supplier for one or more materials.",
        "parts": {
            "name": said("Purchase order"),
            "definition": said("our order to a supplier for one or more materials"),
        },
        "evidence": ["W1:po_def"],
        "check": {"kind": "concept", "concept": "Purchase order"},
    },
    {
        "id": "ST03",
        "type": "concept",
        "wording": "A purchase order line is one material on the order, with a quantity and a net price.",
        "parts": {
            "name": said("Purchase order line"),
            "definition": said("one material on the order, with a quantity and a net price"),
        },
        "evidence": ["W1:pol_def"],
        "check": {"kind": "concept", "concept": "Purchase order line"},
    },
    {
        "id": "ST04",
        "type": "concept",
        "wording": "A material is anything we buy and keep under a material number.",
        "parts": {"name": said("Material"), "definition": said("anything we buy and keep under a material number")},
        "evidence": ["W1:mat_def"],
        "check": {"kind": "concept", "concept": "Material"},
    },
    {
        "id": "ST05",
        "type": "concept",
        "wording": "A buyer is the purchasing group that looks after a set of materials.",
        "parts": {
            "name": said("Buyer"),
            "definition": said("the purchasing group that looks after a set of materials"),
        },
        "evidence": ["W1:buy_def"],
        "check": {"kind": "concept", "concept": "Buyer"},
    },
    {
        "id": "ST06",
        "type": "concept",
        "wording": "A plant is one of our factories.",
        "parts": {"name": said("Plant"), "definition": said("one of our factories")},
        "evidence": ["W1:plant_def"],
        "check": {"kind": "concept", "concept": "Plant"},
    },
    {
        "id": "ST07",
        "type": "concept",
        "wording": "An order confirmation is the answer of the supplier that accepts the order and gives a confirmed "
        "delivery date.",
        "parts": {
            "name": said("Order confirmation"),
            "definition": said("the answer of the supplier that accepts the order and gives a confirmed delivery date"),
        },
        "evidence": ["W1:oc_def"],
        "check": {"kind": "concept", "concept": "Order confirmation"},
    },
    {
        "id": "ST08",
        "type": "concept",
        "wording": "An inbound delivery is the goods that the supplier announces for an order and that arrive at one "
        "of our plants.",
        "parts": {
            "name": said("Inbound delivery"),
            "definition": said(
                "the goods that the supplier announces for an order and that arrive at one of our plants"
            ),
        },
        "evidence": ["W1:del_def"],
        "check": {"kind": "concept", "concept": "Inbound delivery"},
    },
    {
        "id": "ST09",
        "type": "concept",
        "wording": "A goods receipt is the posting in the warehouse system when the goods are counted in at the dock.",
        "parts": {
            "name": said("Goods receipt"),
            "definition": said(
                "the posting in the warehouse system when the goods are counted in at the dock",
            ),
        },
        "evidence": ["W1:gr_def", "D2:fr_gr"],
        "check": {"kind": "concept", "concept": "Goods receipt"},
    },
    {
        "id": "ST10",
        "type": "concept",
        "wording": "A goods receipt line is one material with its ordered, delivered and rejected quantity.",
        "parts": {
            "name": said("Goods receipt line"),
            "definition": said(
                "one material with its ordered quantity, its delivered quantity and its rejected quantity"
            ),
        },
        "evidence": ["W1:grl_def"],
        "check": {"kind": "concept", "concept": "Goods receipt line"},
    },
    {
        "id": "ST11",
        "type": "concept",
        "wording": "A supplier contract binds a supplier to agreed prices and penalties for a period.",
        "parts": {
            "name": said("Supplier contract"),
            "definition": said("binds a supplier to our prices and penalties for a period"),
        },
        "evidence": ["W1:con_def", "D1:d1_def"],
        "check": {"kind": "concept", "concept": "Supplier contract"},
    },
    {
        "id": "ST12",
        "type": "concept",
        "wording": "An invoice is the bill a supplier sends us for a purchase order.",
        "parts": {"name": said("Invoice"), "definition": said("the bill a supplier sends us for a purchase order")},
        "evidence": ["W1:inv_def"],
        "check": {"kind": "concept", "concept": "Invoice"},
    },
    {
        "id": "ST13",
        "type": "concept",
        "wording": "An invoice line is one quantity at one unit price.",
        "parts": {"name": said("Invoice line"), "definition": said("one quantity at one unit price")},
        "evidence": ["W1:invl_def"],
        "check": {"kind": "concept", "concept": "Invoice line"},
    },
    {
        "id": "ST14",
        "type": "concept",
        "wording": "A credit note is a document from the supplier that corrects an invoice.",
        "parts": {
            "name": said("Credit note"),
            "definition": said("a document from the supplier that corrects an invoice"),
        },
        "evidence": ["W1:cn_def"],
        "check": {"kind": "concept", "concept": "Credit note"},
    },
    {
        "id": "ST15",
        "type": "concept",
        "wording": "A cost centre is a part of our organisation that carries costs.",
        "parts": {"name": said("Cost centre"), "definition": said("a part of our organisation that carries costs")},
        "evidence": ["W1:cc_def"],
        "check": {"kind": "concept", "concept": "Cost centre"},
    },
    {
        "id": "ST16",
        "type": "concept",
        "wording": "A budget is the amount a cost centre may spend in a month.",
        "parts": {"name": said("Budget"), "definition": said("the amount a cost centre may spend in a month")},
        "evidence": ["W1:bud_def"],
        "check": {"kind": "concept", "concept": "Budget"},
    },
    {
        "id": "ST17",
        "type": "concept",
        "wording": "A payment is the transfer that settles an invoice.",
        "parts": {"name": said("Payment"), "definition": said("the transfer that settles an invoice")},
        "evidence": ["W1:pay_def"],
        "check": {"kind": "concept", "concept": "Payment"},
    },
    {
        "id": "ST18",
        "type": "concept",
        "wording": "A penalty claim is the amount we claim from a supplier for a late delivery under its contract.",
        "parts": {
            "name": said("Penalty claim"),
            "definition": said("the amount we claim from a supplier for a late delivery under its contract"),
        },
        "evidence": ["D1:d1_claim"],
        "check": {"kind": "concept", "concept": "Penalty claim"},
    },
    {
        "id": "ST19",
        "type": "concept",
        "wording": "A price list entry is the unit price of one material from one supplier for one month.",
        "parts": {
            "name": said("Price list entry"),
            "definition": said("the unit price of one material from one supplier for one month"),
        },
        "evidence": ["D1:d1_pl"],
        "check": {"kind": "concept", "concept": "Price list entry"},
    },
    # The two meanings of Open order (conflict C1).
    {
        "id": "ST20",
        "type": "concept",
        "wording": "An open order is a purchase order that is not yet received: Created, Approved, Sent or Confirmed.",
        "parts": {
            "name": said("Open order"),
            "definition": said("a purchase order that is not yet received"),
        },
        "evidence": ["W1:oo_ops"],
        "check": {"kind": "query", "query": "open_order_operations"},
    },
    {
        "id": "ST21",
        "type": "concept",
        "wording": "An open order is a purchase order whose goods are received but for which no invoice has been "
        "posted yet.",
        "parts": {
            "name": said("Open order"),
            "definition": said(
                "a purchase order whose goods are received but for which no invoice has been posted yet"
            ),
        },
        "evidence": ["W1:oo_fin"],
        "check": {"kind": "query", "query": "open_order_finance"},
    },
    # One definition under two labels (conflict C2): the other side is ST08.
    {
        "id": "ST22",
        "type": "concept",
        "wording": "A consignment is the goods that the supplier announces for an order and that arrive at one of our "
        "plants.",
        "parts": {
            "name": said("Consignment"),
            "definition": said(
                "the goods that the supplier announces for an order and that arrive at one of our plants"
            ),
        },
        "evidence": ["D1:d1_consign"],
        "check": {"kind": "concept", "concept": "Inbound delivery"},
    },
    # Four duplicates: another word for a concept already stated.
    {
        "id": "ST23",
        "type": "concept",
        "wording": "Vendor is what the finance system calls a supplier.",
        "parts": {
            "name": said("Vendor", "vendors"),
            "definition": said(
                "what the finance system calls a supplier", "in the finance system suppliers are called"
            ),
        },
        "evidence": ["W1:vendor"],
        "check": {"kind": "concept", "concept": "Supplier"},
    },
    {
        "id": "ST24",
        "type": "concept",
        "wording": "PO is the word of the shop floor for a purchase order.",
        "parts": {"name": said("PO"), "definition": said("a purchase order")},
        "evidence": ["W1:po_alias"],
        "check": {"kind": "concept", "concept": "Purchase order"},
    },
    {
        "id": "ST25",
        "type": "concept",
        "wording": "GR is the word of quality for a goods receipt.",
        "parts": {"name": said("GR"), "definition": said("a goods receipt")},
        "evidence": ["W1:gr_alias"],
        "check": {"kind": "concept", "concept": "Goods receipt"},
    },
    {
        "id": "ST26",
        "type": "concept",
        "wording": "An order item is what finance calls a purchase order line.",
        "parts": {"name": said("Order item"), "definition": said("a purchase order line")},
        "evidence": ["W1:item_alias"],
        "check": {"kind": "concept", "concept": "Purchase order line"},
    },
    # Properties
    {
        "id": "ST27",
        "type": "property",
        "wording": "A supplier has a supplier number.",
        "parts": {"concept": said("Supplier"), "name": said("Number", "supplier number")},
        "evidence": ["W1:sup_num"],
        "check": {"kind": "property", "concept": "Supplier", "property": "Number"},
    },
    {
        "id": "ST28",
        "type": "property",
        "wording": "A supplier has a name.",
        "parts": {"concept": said("Supplier"), "name": said("Name")},
        "evidence": ["W1:sup_props"],
        "check": {"kind": "property", "concept": "Supplier", "property": "Name"},
    },
    {
        "id": "ST29",
        "type": "property",
        "wording": "A supplier has a country.",
        "parts": {"concept": said("Supplier"), "name": said("Country")},
        "evidence": ["W1:sup_props"],
        "check": {"kind": "property", "concept": "Supplier", "property": "Country"},
    },
    {
        "id": "ST30",
        "type": "property",
        "wording": "A supplier has a VAT number.",
        "parts": {"concept": said("Supplier"), "name": said("VAT number")},
        "evidence": ["W1:sup_props"],
        "check": {"kind": "property", "concept": "Supplier", "property": "VAT number"},
    },
    {
        "id": "ST31",
        "type": "property",
        "wording": "A supplier has payment terms.",
        "parts": {"concept": said("Supplier"), "name": said("Payment terms")},
        "evidence": ["W1:sup_props", "D3:d3_due"],
        "check": {"kind": "property", "concept": "Supplier", "property": "Payment terms"},
    },
    {
        "id": "ST32",
        "type": "property",
        "wording": "A supplier can be blocked.",
        "parts": {"concept": said("Supplier"), "name": said("Blocked")},
        "evidence": ["W1:sup_blk"],
        "check": {"kind": "property", "concept": "Supplier", "property": "Blocked"},
    },
    {
        "id": "ST33",
        "type": "property",
        "wording": "A supplier has a certificate expiry date.",
        "parts": {"concept": said("Supplier"), "name": said("Certificate expiry", "certificate with an expiry")},
        "evidence": ["W1:cert"],
        "check": {"kind": "property", "concept": "Supplier", "property": "Certificate expiry"},
    },
    {
        "id": "ST34",
        "type": "property",
        "wording": "A supplier has a bank account.",
        "parts": {"concept": said("Supplier"), "name": said("Bank account")},
        "evidence": ["W1:bank"],
        "check": {
            "kind": "no_column",
            "words": ["bank", "iban"],
            "why": "no column of any data source holds a bank account",
        },
    },
    {
        "id": "ST35",
        "type": "property",
        "wording": "A purchase order has a number.",
        "parts": {"concept": said("Purchase order"), "name": said("Number")},
        "evidence": ["W1:po_props"],
        "check": {"kind": "property", "concept": "Purchase order", "property": "Number"},
    },
    {
        "id": "ST36",
        "type": "property",
        "wording": "A purchase order has a net value.",
        "parts": {"concept": said("Purchase order"), "name": said("Net value")},
        "evidence": ["W1:po_props"],
        "check": {"kind": "property", "concept": "Purchase order", "property": "Net value"},
    },
    {
        "id": "ST37",
        "type": "property",
        "wording": "A purchase order has a promised date, the date by which the supplier must deliver.",
        "parts": {"concept": said("Purchase order"), "name": said("Promised date")},
        "evidence": ["W1:po_props", "W1:po_prom"],
        "check": {"kind": "property", "concept": "Purchase order", "property": "Promised date"},
    },
    {
        "id": "ST38",
        "type": "property",
        "wording": "A purchase order line has a quantity.",
        "parts": {"concept": said("Purchase order line"), "name": said("Quantity")},
        "evidence": ["W1:pol_def"],
        "check": {"kind": "property", "concept": "Purchase order line", "property": "Quantity"},
    },
    {
        "id": "ST39",
        "type": "property",
        "wording": "A purchase order line has a net price.",
        "parts": {"concept": said("Purchase order line"), "name": said("Net price")},
        "evidence": ["W1:pol_def"],
        "check": {"kind": "property", "concept": "Purchase order line", "property": "Net price"},
    },
    {
        "id": "ST40",
        "type": "property",
        "wording": "A material has a material number.",
        "parts": {"concept": said("Material"), "name": said("Number", "material number")},
        "evidence": ["W1:mat_def"],
        "check": {"kind": "property", "concept": "Material", "property": "Number"},
    },
    {
        "id": "ST41",
        "type": "property",
        "wording": "A material belongs to a material group.",
        "parts": {"concept": said("Material"), "name": said("Material group", "material groups")},
        "evidence": ["W1:mat_grp"],
        "check": {"kind": "property", "concept": "Material", "property": "Material group"},
    },
    {
        "id": "ST42",
        "type": "property",
        "wording": "A buyer has a code.",
        "parts": {"concept": said("Buyer"), "name": said("Code")},
        "evidence": ["W1:buy_code"],
        "check": {"kind": "property", "concept": "Buyer", "property": "Code"},
    },
    {
        "id": "ST43",
        "type": "property",
        "wording": "A buyer has a name.",
        "parts": {"concept": said("Buyer"), "name": said("Name")},
        "evidence": ["W1:buy_code"],
        "check": {"kind": "property", "concept": "Buyer", "property": "Name"},
    },
    {
        "id": "ST44",
        "type": "property",
        "wording": "A plant has a plant code.",
        "parts": {"concept": said("Plant"), "name": said("Code", "plant code")},
        "evidence": ["W1:plant_code"],
        "check": {"kind": "property", "concept": "Plant", "property": "Code"},
    },
    {
        "id": "ST45",
        "type": "property",
        "wording": "A plant has a name.",
        "parts": {"concept": said("Plant"), "name": said("Name")},
        "evidence": ["W1:plant_code"],
        "check": {"kind": "property", "concept": "Plant", "property": "Name"},
    },
    {
        "id": "ST46",
        "type": "property",
        "wording": "An order confirmation has a confirmed delivery date.",
        "parts": {"concept": said("Order confirmation"), "name": said("Confirmed delivery date")},
        "evidence": ["W1:oc_def"],
        "check": {"kind": "property", "concept": "Order confirmation", "property": "Confirmed delivery date"},
    },
    {
        "id": "ST47",
        "type": "property",
        "wording": "An inbound delivery records when it was announced.",
        "parts": {"concept": inferred("Inbound delivery", "W1:del_def"), "name": said("Announced on", "announced")},
        "evidence": ["W1:del_props"],
        "check": {"kind": "property", "concept": "Inbound delivery", "property": "Announced on"},
    },
    {
        "id": "ST48",
        "type": "property",
        "wording": "An inbound delivery records the date it was received.",
        "parts": {
            "concept": inferred("Inbound delivery", "W1:del_def"),
            "name": said("Received date", "the date it was received"),
        },
        "evidence": ["W1:del_props"],
        "check": {"kind": "property", "concept": "Inbound delivery", "property": "Received date"},
    },
    {
        "id": "ST49",
        "type": "property",
        "wording": "A goods receipt carries the number of the delivery note of the supplier.",
        "parts": {
            "concept": inferred("Goods receipt", "W1:gr_po"),
            "name": said("Delivery note", "delivery note"),
        },
        "evidence": ["W1:gr_dn", "D2:fr_dn"],
        "check": {"kind": "property", "concept": "Goods receipt", "property": "Delivery note"},
    },
    {
        "id": "ST50",
        "type": "property",
        "wording": "A goods receipt line has an ordered quantity.",
        "parts": {"concept": said("Goods receipt line"), "name": said("Ordered quantity")},
        "evidence": ["W1:grl_def"],
        "check": {"kind": "property", "concept": "Goods receipt line", "property": "Ordered quantity"},
    },
    {
        "id": "ST51",
        "type": "property",
        "wording": "A goods receipt line has a delivered quantity.",
        "parts": {"concept": said("Goods receipt line"), "name": said("Delivered quantity")},
        "evidence": ["W1:grl_def"],
        "check": {"kind": "property", "concept": "Goods receipt line", "property": "Delivered quantity"},
    },
    {
        "id": "ST52",
        "type": "property",
        "wording": "A goods receipt line has a rejected quantity.",
        "parts": {"concept": said("Goods receipt line"), "name": said("Rejected quantity")},
        "evidence": ["W1:grl_def", "D2:fr_rej"],
        "check": {"kind": "property", "concept": "Goods receipt line", "property": "Rejected quantity"},
    },
    {
        "id": "ST53",
        "type": "property",
        "wording": "A supplier contract has a valid-from date.",
        "parts": {"concept": said("Supplier contract"), "name": said("Valid from", "valid-from date")},
        "evidence": ["D1:d1_def"],
        "check": {"kind": "property", "concept": "Supplier contract", "property": "Valid from"},
    },
    {
        "id": "ST54",
        "type": "property",
        "wording": "A supplier contract has a valid-to date.",
        "parts": {"concept": said("Supplier contract"), "name": said("Valid to", "valid-to date")},
        "evidence": ["D1:d1_def"],
        "check": {"kind": "property", "concept": "Supplier contract", "property": "Valid to"},
    },
    {
        "id": "ST55",
        "type": "property",
        "wording": "A supplier contract sets a penalty rate per week of delay.",
        "parts": {"concept": said("Supplier contract", "contract"), "name": said("Penalty rate per week")},
        "evidence": ["D1:d1_pen"],
        "check": {"kind": "property", "concept": "Supplier contract", "property": "Penalty rate per week"},
    },
    {
        "id": "ST56",
        "type": "property",
        "wording": "A supplier contract sets a penalty cap.",
        "parts": {"concept": said("Supplier contract", "contract"), "name": said("Penalty cap")},
        "evidence": ["D1:d1_pen"],
        "check": {"kind": "property", "concept": "Supplier contract", "property": "Penalty cap"},
    },
    {
        "id": "ST57",
        "type": "property",
        "wording": "A price list entry gives a unit price.",
        "parts": {"concept": said("Price list entry"), "name": said("Unit price")},
        "evidence": ["D1:d1_pl"],
        "check": {"kind": "property", "concept": "Price list entry", "property": "Unit price"},
    },
    {
        "id": "ST58",
        "type": "property",
        "wording": "An invoice has an invoice number.",
        "parts": {"concept": said("Invoice"), "name": said("Invoice number")},
        "evidence": ["W1:inv_props"],
        "check": {"kind": "property", "concept": "Invoice", "property": "Invoice number"},
    },
    {
        "id": "ST59",
        "type": "property",
        "wording": "An invoice has an invoice date.",
        "parts": {"concept": said("Invoice"), "name": said("Invoice date")},
        "evidence": ["W1:inv_props"],
        "check": {"kind": "property", "concept": "Invoice", "property": "Invoice date"},
    },
    {
        "id": "ST60",
        "type": "property",
        "wording": "An invoice has a due date, which follows from the payment terms of the supplier.",
        "parts": {"concept": said("Invoice"), "name": said("Due date")},
        "evidence": ["W1:inv_props", "D3:d3_due"],
        "check": {"kind": "property", "concept": "Invoice", "property": "Due date"},
    },
    {
        "id": "ST61",
        "type": "property",
        "wording": "An invoice has a net amount.",
        "parts": {"concept": said("Invoice"), "name": said("Net amount")},
        "evidence": ["W1:inv_props"],
        "check": {"kind": "property", "concept": "Invoice", "property": "Net amount"},
    },
    {
        "id": "ST62",
        "type": "property",
        "wording": "An invoice has a tax amount.",
        "parts": {"concept": said("Invoice"), "name": said("Tax amount")},
        "evidence": ["W1:inv_props"],
        "check": {"kind": "property", "concept": "Invoice", "property": "Tax amount"},
    },
    {
        "id": "ST63",
        "type": "property",
        "wording": "An invoice line has a quantity.",
        "parts": {"concept": said("Invoice line"), "name": said("Quantity")},
        "evidence": ["W1:invl_def"],
        "check": {"kind": "property", "concept": "Invoice line", "property": "Quantity"},
    },
    {
        "id": "ST64",
        "type": "property",
        "wording": "An invoice line has a unit price.",
        "parts": {"concept": said("Invoice line"), "name": said("Unit price")},
        "evidence": ["W1:invl_def"],
        "check": {"kind": "property", "concept": "Invoice line", "property": "Unit price"},
    },
    {
        "id": "ST65",
        "type": "property",
        "wording": "A cost centre has a code.",
        "parts": {"concept": said("Cost centre"), "name": said("Code")},
        "evidence": ["W1:cc_props"],
        "check": {"kind": "property", "concept": "Cost centre", "property": "Code"},
    },
    {
        "id": "ST66",
        "type": "property",
        "wording": "A cost centre has a name.",
        "parts": {"concept": said("Cost centre"), "name": said("Name")},
        "evidence": ["W1:cc_props"],
        "check": {"kind": "property", "concept": "Cost centre", "property": "Name"},
    },
    {
        "id": "ST67",
        "type": "property",
        "wording": "A cost centre belongs to a plant.",
        "parts": {"concept": said("Cost centre"), "name": said("Plant")},
        "evidence": ["W1:cc_props"],
        "check": {"kind": "property", "concept": "Cost centre", "property": "Plant"},
    },
    {
        "id": "ST68",
        "type": "property",
        "wording": "A budget has an amount.",
        "parts": {"concept": said("Budget"), "name": said("Amount")},
        "evidence": ["W1:bud_def"],
        "check": {"kind": "property", "concept": "Budget", "property": "Amount"},
    },
    # Relationships
    {
        "id": "ST69",
        "type": "relationship",
        "wording": "A supplier supplies purchase orders; a purchase order always goes to exactly one supplier.",
        "parts": {"from": said("Supplier"), "name": said("supplies"), "to": said("Purchase order")},
        "evidence": ["W1:one_sup"],
        "check": {"kind": "relationship", "relationship": "Supplier supplies Purchase order"},
    },
    {
        "id": "ST70",
        "type": "relationship",
        "wording": "One purchase order can be shared between several suppliers.",
        "parts": {
            "from": said("Purchase order"),
            "name": said("is shared between several", "shared between several"),
            "to": said("Supplier", "suppliers"),
        },
        "evidence": ["D3:d3_two_sup"],
        "check": {
            "kind": "no_data",
            "why": "every purchase order names one supplier in one column; no join holds an order with several "
            "suppliers",
        },
    },
    {
        "id": "ST71",
        "type": "relationship",
        "wording": "The buyer places the purchase order.",
        "parts": {"from": said("Buyer"), "name": said("places"), "to": said("Purchase order")},
        "evidence": ["W1:buy_rel"],
        "check": {"kind": "relationship", "relationship": "Buyer places Purchase order"},
    },
    {
        "id": "ST72",
        "type": "relationship",
        "wording": "A purchase order has one or more purchase order lines.",
        "parts": {
            "from": said("Purchase order"),
            "name": said("has"),
            "to": said("Purchase order line", "purchase order lines"),
        },
        "evidence": ["W1:pol_rel"],
        "check": {"kind": "relationship", "relationship": "Purchase order has Purchase order line"},
    },
    {
        "id": "ST73",
        "type": "relationship",
        "wording": "Each purchase order line orders one material.",
        "parts": {"from": said("Purchase order line"), "name": said("orders"), "to": said("Material")},
        "evidence": ["W1:mat_rel"],
        "check": {"kind": "relationship", "relationship": "Purchase order line orders Material"},
    },
    {
        "id": "ST74",
        "type": "relationship",
        "wording": "Each order confirmation confirms one purchase order.",
        "parts": {"from": said("Order confirmation"), "name": said("confirms"), "to": said("Purchase order")},
        "evidence": ["W1:oc_rel"],
        "check": {"kind": "relationship", "relationship": "Order confirmation confirms Purchase order"},
    },
    {
        "id": "ST75",
        "type": "relationship",
        "wording": "One purchase order can be delivered by several inbound deliveries.",
        "parts": {
            "from": said("Purchase order"),
            "name": said("is delivered by", "delivered by"),
            "to": said("Inbound delivery", "inbound deliveries"),
        },
        "evidence": ["W1:del_rel"],
        "check": {"kind": "relationship", "relationship": "Purchase order is delivered by Inbound delivery"},
    },
    {
        "id": "ST76",
        "type": "relationship",
        "wording": "An inbound delivery arrives at one of our plants.",
        "parts": {
            "from": said("Inbound delivery"),
            "name": said("arrives at", "arrive at"),
            "to": said("Plant", "plants"),
        },
        "evidence": ["W1:del_def"],
        "check": {"kind": "relationship", "relationship": "Inbound delivery arrives at Plant"},
    },
    {
        "id": "ST77",
        "type": "relationship",
        "wording": "A goods receipt receives a purchase order.",
        "parts": {"from": said("Goods receipt"), "name": said("receives"), "to": said("Purchase order")},
        "evidence": ["W1:gr_po"],
        "check": {"kind": "relationship", "relationship": "Goods receipt receives Purchase order"},
    },
    {
        "id": "ST78",
        "type": "relationship",
        "wording": "Each goods receipt has goods receipt lines.",
        "parts": {
            "from": said("Goods receipt"),
            "name": said("has"),
            "to": said("Goods receipt line", "goods receipt lines"),
        },
        "evidence": ["W1:grl_rel"],
        "check": {"kind": "relationship", "relationship": "Goods receipt has Goods receipt line"},
    },
    {
        "id": "ST79",
        "type": "relationship",
        "wording": "A supplier contract binds a supplier.",
        "parts": {"from": said("Supplier contract"), "name": said("binds"), "to": said("Supplier")},
        "evidence": ["W1:con_def", "D1:d1_def"],
        "check": {"kind": "relationship", "relationship": "Supplier contract binds Supplier"},
    },
    {
        "id": "ST80",
        "type": "relationship",
        "wording": "Each invoice bills one purchase order.",
        "parts": {"from": said("Invoice"), "name": said("bills"), "to": said("Purchase order")},
        "evidence": ["W1:inv_rel", "D3:d3_match", "W2:inv_again"],
        "check": {"kind": "relationship", "relationship": "Invoice bills Purchase order"},
    },
    {
        "id": "ST81",
        "type": "relationship",
        "wording": "An invoice has invoice lines, and there is never an invoice line without its invoice.",
        "parts": {"from": said("Invoice"), "name": said("has"), "to": said("Invoice line", "invoice lines")},
        "evidence": ["W1:invl_has", "W1:invl_never"],
        "check": {"kind": "relationship_contradicted", "relationship": "Invoice has Invoice line"},
    },
    {
        "id": "ST82",
        "type": "relationship",
        "wording": "A credit note corrects an invoice.",
        "parts": {"from": said("Credit note"), "name": said("corrects"), "to": said("Invoice")},
        "evidence": ["W1:cn_def"],
        "check": {"kind": "relationship", "relationship": "Credit note corrects Invoice"},
    },
    {
        "id": "ST83",
        "type": "relationship",
        "wording": "Every invoice is charged to one cost centre.",
        "parts": {"from": said("Invoice"), "name": said("is charged to"), "to": said("Cost centre")},
        "evidence": ["W1:cc_rel", "D3:d3_cc"],
        "check": {"kind": "relationship", "relationship": "Invoice is charged to Cost centre"},
    },
    {
        "id": "ST84",
        "type": "relationship",
        "wording": "The budget is set for each cost centre and each month.",
        "parts": {"from": said("Budget"), "name": said("is set for"), "to": said("Cost centre")},
        "evidence": ["W1:bud_rel"],
        "check": {"kind": "relationship", "relationship": "Budget is set for Cost centre"},
    },
    # Process steps: Purchase to delivery
    {
        "id": "ST85",
        "type": "process_step",
        "process": "Purchase to delivery",
        "wording": "When the buyer submits it, the purchasing manager approves the purchase order: Created to "
        "Approved.",
        "parts": {
            "step": said("approves the purchase order"),
            "concept": said("Purchase order"),
            "from": said("Created"),
            "to": said("Approved"),
            "role": said("purchasing manager"),
            "trigger": said("the buyer submits it"),
        },
        "evidence": ["W1:ps_create", "W1:ps_appr"],
        "check": {"kind": "transition", "from": "CR", "to": "AP"},
    },
    {
        "id": "ST86",
        "type": "process_step",
        "process": "Purchase to delivery",
        "wording": "An order is approved before it is sent.",
        "parts": {
            "step": said("sends it to the supplier"),
            "concept": said("Purchase order"),
            "from": said("Approved"),
            "to": said("Sent"),
            "role": said("buyer"),
            "trigger": said("the purchase order is approved"),
        },
        "evidence": ["W1:ps_send", "W1:ps_send2"],
        "check": {"kind": "skipped_state", "from": "CR", "to": "SE", "skipped": "AP"},
    },
    {
        "id": "ST87",
        "type": "process_step",
        "process": "Purchase to delivery",
        "wording": "The supplier then confirms the purchase order: Sent to Confirmed.",
        "parts": {
            "step": said("confirms the purchase order"),
            "concept": said("Purchase order"),
            "from": inferred("Sent", "W1:ps_send2"),
            "to": said("Confirmed"),
            "role": said("supplier"),
            "trigger": inferred("the purchase order is sent", "W1:ps_send2"),
        },
        "evidence": ["W1:ps_conf"],
        "check": {"kind": "transition", "from": "SE", "to": "CF"},
    },
    {
        "id": "ST88",
        "type": "process_step",
        "process": "Purchase to delivery",
        "wording": "When the delivery arrives at the plant, the warehouse receives the purchase order: Confirmed to "
        "Received.",
        "parts": {
            "step": said("receives the purchase order"),
            "concept": said("Purchase order"),
            "from": inferred("Confirmed", "W1:ps_conf"),
            "to": said("Received"),
            "role": said("warehouse"),
            "trigger": said("the delivery arrives at the plant"),
        },
        "evidence": ["W1:ps_recv"],
        "check": {"kind": "transition", "from": "CF", "to": "RC"},
    },
    {
        "id": "ST89",
        "type": "process_step",
        "process": "Purchase to delivery",
        "wording": "When everything is received and the invoice is posted, the buyer closes the purchase order: "
        "Received to Closed.",
        "parts": {
            "step": said("closes the purchase order"),
            "concept": said("Purchase order"),
            "from": said("Received"),
            "to": said("Closed"),
            "role": said("buyer"),
            "trigger": said("everything is received and the invoice is posted"),
        },
        "evidence": ["W1:ps_close"],
        "check": {"kind": "transition", "from": "RC", "to": "CL"},
    },
    # Process steps: Invoice to payment
    {
        "id": "ST90",
        "type": "process_step",
        "process": "Invoice to payment",
        "wording": "When a purchase order is received, its invoice is expected; when it arrives it is posted.",
        "parts": {
            "step": said("post the invoice"),
            "concept": said("Invoice"),
            "from": said("Expected", "expect"),
            "to": said("Posted"),
            "role": inferred("Accounts payable", "speaker"),
            "trigger": said("a purchase order is received"),
        },
        "evidence": ["W1:ps_post"],
        "trigger_between_processes": "Purchase order reaches Received: an invoice is expected for the order",
        "check": {"kind": "no_data", "why": "fin keeps the current status of an invoice, not its changes of state"},
    },
    {
        "id": "ST91",
        "type": "process_step",
        "process": "Invoice to payment",
        "wording": "An invoice more than two percent above the value of its purchase order is blocked: Posted to "
        "Blocked.",
        "parts": {
            "step": said("is blocked"),
            "concept": said("Invoice"),
            "from": inferred("Posted", "W1:ps_post"),
            "to": said("Blocked"),
            "role": inferred("Accounts payable", "speaker"),
            "trigger": said("more than two percent above the value of its purchase order"),
        },
        "evidence": ["W1:rule_inv"],
        "check": {"kind": "no_data", "why": "fin keeps the current status of an invoice, not its changes of state"},
    },
    {
        "id": "ST92",
        "type": "process_step",
        "process": "Invoice to payment",
        "wording": "When an invoice is blocked, the buyer of the order follows up with the supplier, and the invoice "
        "goes back to Posted.",
        "parts": {
            "step": said("follows up with the supplier"),
            "concept": said("Invoice"),
            "from": said("Blocked"),
            "to": said("Posted"),
            "role": said("buyer"),
            "trigger": said("an invoice is blocked"),
        },
        "evidence": ["W1:ps_follow"],
        "trigger_between_processes": "Invoice becomes Blocked: the buyer of the order is asked to follow up",
        "check": {"kind": "no_data", "why": "fin keeps the current status of an invoice, not its changes of state"},
    },
    {
        "id": "ST93",
        "type": "process_step",
        "process": "Invoice to payment",
        "wording": "On the due date the invoice is paid: Posted to Paid.",
        "parts": {
            "step": said("pay the invoice"),
            "concept": said("Invoice"),
            "from": inferred("Posted", "W1:ps_follow"),
            "to": said("Paid"),
            "role": inferred("Accounts payable", "speaker"),
            "trigger": said("the due date"),
        },
        "evidence": ["W1:ps_pay"],
        "check": {"kind": "no_data", "why": "fin holds no payment table; no source records a payment"},
    },
    # Rules
    {
        "id": "ST94",
        "type": "rule",
        "wording": "A purchase order that is not yet received and is placed with a blocked supplier is critical.",
        "parts": {
            "applies_to": said("Purchase order"),
            "condition": said("placed with a blocked supplier"),
            "limit": said("not yet received"),
            "counted_from": not_said(),
            "strength": said("Critical"),
        },
        "evidence": ["W1:rule_blk"],
        "check": {"kind": "rule", "rule": "R03"},
    },
    {
        "id": "ST95",
        "type": "rule",
        "wording": "An order is unconfirmed when the supplier has not confirmed it within two working days.",
        "parts": {
            "applies_to": inferred("Purchase order", "W1:ps_conf"),
            "condition": said("the supplier has not confirmed it"),
            "limit": said("2 working days", "two working days"),
            "counted_from": not_said("From which state or moment are the two working days counted?"),
            "strength": said("Warning"),
        },
        "evidence": ["W1:rule_unc", "W1:rule_unc_str"],
        "check": {"kind": "open_question", "rule": "R02"},
    },
    {
        "id": "ST96",
        "type": "rule",
        "wording": "A delivery is late when it is received after the promised date of its purchase order.",
        "parts": {
            "applies_to": said("Inbound delivery", "delivery"),
            "condition": said("received after the promised date"),
            "limit": said("the promised date"),
            "counted_from": said("the promised date of its purchase order"),
            "strength": said("Warning"),
        },
        "evidence": ["W1:rule_late", "W1:rule_late_str", "W2:late_again"],
        "check": {"kind": "rule", "rule": "R01"},
    },
    {
        "id": "ST97",
        "type": "rule",
        "wording": "When too much of the quantity of a goods receipt line is rejected, the supplier gets a warning.",
        "parts": {
            "applies_to": said("Goods receipt line", "ligne de réception"),
            "condition": said("rejected", "refusée"),
            "limit": not_said("What share of the delivered quantity is too much to reject?"),
            "counted_from": not_said(),
            "strength": said("Warning", "avertissement"),
        },
        "evidence": ["D2:fr_rej_rule"],
        "check": {"kind": "open_question", "rule": "R10"},
    },
    {
        "id": "ST98",
        "type": "rule",
        "wording": "When the certificate of an active supplier has expired, that is a warning.",
        "parts": {
            "applies_to": said("Supplier"),
            "condition": said("the certificate of an active supplier has expired"),
            "limit": inferred("the expiry date", "W1:cert"),
            "counted_from": not_said(),
            "strength": said("Warning"),
        },
        "evidence": ["W1:rule_cert"],
        "check": {"kind": "rule", "rule": "R11"},
    },
    {
        "id": "ST99",
        "type": "rule",
        "wording": "An invoice more than two percent above the value of its purchase order is blocked, with a warning "
        "to the buyer.",
        "parts": {
            "applies_to": said("Invoice"),
            "condition": said("above the value of its purchase order"),
            "limit": said("more than 2 percent", "more than two percent"),
            "counted_from": said("the value of its purchase order"),
            "strength": said("Warning"),
        },
        "evidence": ["W1:rule_inv"],
        "check": {"kind": "rule", "rule": "R12"},
    },
    {
        "id": "ST100",
        "type": "rule",
        "wording": "The net price on a purchase order line must not be more than two percent above the price list of "
        "the supplier for the month of the order.",
        "parts": {
            "applies_to": said("Purchase order line"),
            "condition": said("net price"),
            "limit": said("more than 2 percent", "more than two percent"),
            "counted_from": said("the price list of the supplier for the month of the order"),
            "strength": said("Warning"),
        },
        "evidence": ["D1:d1_rule", "D1:d1_rule_str"],
        "check": {"kind": "rule", "rule": "R05"},
    },
    {
        "id": "ST101",
        "type": "rule",
        "wording": "A goods receipt without the number of the delivery note of the supplier is a warning.",
        "parts": {
            "applies_to": said("Goods receipt", "réception"),
            "condition": said("without the number of the delivery note", "sans ce numéro"),
            "limit": not_said(),
            "counted_from": not_said(),
            "strength": said("Warning", "avertissement"),
        },
        "evidence": ["D2:fr_dn", "D2:fr_dn_rule"],
        "check": {"kind": "rule", "rule": "R09"},
    },
    {
        "id": "ST102",
        "type": "rule",
        "wording": "A goods receipt line that delivers less than the ordered quantity is a partial delivery, noted for "
        "information.",
        "parts": {
            "applies_to": said("Goods receipt line", "ligne de réception"),
            "condition": said("delivers less than the ordered quantity", "livre moins que la quantité commandée"),
            "limit": said("the ordered quantity", "la quantité commandée"),
            "counted_from": not_said(),
            "strength": said("Information", "pour information"),
        },
        "evidence": ["D2:fr_part"],
        "check": {"kind": "rule", "rule": "R07"},
    },
    {
        "id": "ST103",
        "type": "rule",
        "wording": "When the stock is below the minimum stock, the planner gets a warning.",
        "parts": {
            "applies_to": said("Stock level", "stock"),
            "condition": said("below the minimum stock"),
            "limit": said("the minimum stock"),
            "counted_from": not_said(),
            "strength": said("Warning"),
        },
        "evidence": ["W2:rule_min"],
        "check": {"kind": "rule", "rule": "R08"},
    },
    # Metrics
    {
        "id": "ST104",
        "type": "metric",
        "wording": "The confirmation rate is the share of the purchase orders sent in a month that the supplier "
        "confirms.",
        "parts": {
            "name": said("Confirmation rate"),
            "applies_to": said("Purchase order", "purchase orders"),
            "what_is_counted": said("that the supplier confirms"),
            "over_what": said("sent in a month"),
        },
        "evidence": ["W1:met_conf"],
        "check": {"kind": "metric", "metric": "M02"},
    },
    {
        "id": "ST105",
        "type": "metric",
        "wording": "The on-time delivery rate is the share of deliveries received on or before the promised date, "
        "every month.",
        "parts": {
            "name": said("On-time delivery rate"),
            "applies_to": said("Inbound delivery", "deliveries"),
            "what_is_counted": said("received on or before the promised date"),
            "over_what": said("every month"),
        },
        "evidence": ["W1:met_otd"],
        "check": {"kind": "metric", "metric": "M01"},
    },
    {
        "id": "ST106",
        "type": "metric",
        "wording": "The rejection rate is the rejected quantity as a share of the delivered quantity, every month.",
        "parts": {
            "name": said("Rejection rate"),
            "applies_to": inferred("Goods receipt line", "W1:grl_def"),
            "what_is_counted": said("the rejected quantity as a share of the delivered quantity"),
            "over_what": said("every month"),
        },
        "evidence": ["W1:met_rej"],
        "check": {"kind": "metric", "metric": "M07"},
    },
    {
        "id": "ST107",
        "type": "metric",
        "wording": "Budget consumption is the invoiced amount as a share of the budget of the cost centre, by month.",
        "parts": {
            "name": said("Budget consumption"),
            "applies_to": said("Cost centre"),
            "what_is_counted": said("the invoiced amount as a share of the budget"),
            "over_what": said("by month"),
        },
        "evidence": ["W1:met_bud"],
        "check": {"kind": "metric", "metric": "M10"},
    },
    {
        "id": "ST108",
        "type": "metric",
        "wording": "The invoiced amount is the net amount of the invoices, for each plant.",
        "parts": {
            "name": said("Invoiced amount"),
            "applies_to": said("Invoice", "invoices"),
            "what_is_counted": said("the net amount of the invoices"),
            "over_what": not_said("Over what period is the invoiced amount counted?"),
        },
        "evidence": ["D3:d3_inv_amount"],
        "check": {"kind": "open_question", "metric": "M08"},
    },
    {
        "id": "ST109",
        "type": "metric",
        "wording": "The credit note amount is the net amount of the credit notes dated in the month, every month.",
        "parts": {
            "name": said("Credit note amount"),
            "applies_to": said("Credit note", "credit notes"),
            "what_is_counted": said("the net amount of the credit notes"),
            "over_what": said("dated in the month"),
        },
        "evidence": ["D3:d3_met"],
        "check": {"kind": "metric", "metric": "M09"},
    },
    # Added by the second transcript.
    {
        "id": "ST110",
        "type": "concept",
        "wording": "A supplier contact is a person at the supplier we talk to.",
        "parts": {"name": said("Supplier contact"), "definition": said("a person at the supplier we talk to")},
        "evidence": ["W2:contact_def"],
        "check": {"kind": "concept", "concept": "Supplier contact"},
    },
    {
        "id": "ST111",
        "type": "property",
        "wording": "A supplier contact has a name.",
        "parts": {"concept": said("Supplier contact"), "name": said("Name")},
        "evidence": ["W2:contact_def"],
        "check": {"kind": "property", "concept": "Supplier contact", "property": "Name"},
    },
    {
        "id": "ST112",
        "type": "property",
        "wording": "A supplier contact has a role.",
        "parts": {"concept": said("Supplier contact"), "name": said("Role")},
        "evidence": ["W2:contact_def"],
        "check": {"kind": "property", "concept": "Supplier contact", "property": "Role"},
    },
    {
        "id": "ST113",
        "type": "property",
        "wording": "A supplier contact has an email address.",
        "parts": {"concept": inferred("Supplier contact", "W2:contact_def"), "name": said("Email address")},
        "evidence": ["W2:contact_props"],
        "check": {"kind": "property", "concept": "Supplier contact", "property": "Email address"},
    },
    {
        "id": "ST114",
        "type": "property",
        "wording": "A supplier contact has a phone number.",
        "parts": {"concept": inferred("Supplier contact", "W2:contact_def"), "name": said("Phone number")},
        "evidence": ["W2:contact_props"],
        "check": {"kind": "property", "concept": "Supplier contact", "property": "Phone number"},
    },
    {
        "id": "ST115",
        "type": "relationship",
        "wording": "Each supplier has one or more supplier contacts.",
        "parts": {"from": said("Supplier"), "name": said("has"), "to": said("Supplier contact", "supplier contacts")},
        "evidence": ["W2:contact_rel"],
        "check": {"kind": "relationship", "relationship": "Supplier has Supplier contact"},
    },
    {
        "id": "ST116",
        "type": "concept",
        "wording": "A warehouse is a store in one of our plants.",
        "parts": {"name": said("Warehouse"), "definition": said("a store in one of our plants")},
        "evidence": ["W2:wh_def"],
        "check": {"kind": "concept", "concept": "Warehouse"},
    },
    {
        "id": "ST117",
        "type": "concept",
        "wording": "A stock level is the quantity of one material we hold in one warehouse.",
        "parts": {
            "name": said("Stock level"),
            "definition": said("the quantity of one material we hold in one warehouse"),
        },
        "evidence": ["W2:stock_def"],
        "check": {"kind": "concept", "concept": "Stock level"},
    },
    {
        "id": "ST118",
        "type": "property",
        "wording": "A stock level has a quantity.",
        "parts": {"concept": said("Stock level"), "name": said("Quantity")},
        "evidence": ["W2:stock_def"],
        "check": {"kind": "property", "concept": "Stock level", "property": "Quantity"},
    },
    {
        "id": "ST119",
        "type": "property",
        "wording": "A stock level has a minimum stock.",
        "parts": {"concept": said("Stock level"), "name": said("Minimum stock")},
        "evidence": ["W2:stock_min"],
        "check": {"kind": "property", "concept": "Stock level", "property": "Minimum stock"},
    },
    {
        "id": "ST120",
        "type": "relationship",
        "wording": "Every stock level is held in a warehouse.",
        "parts": {"from": said("Stock level"), "name": said("is held in"), "to": said("Warehouse")},
        "evidence": ["W2:stock_rel"],
        "check": {"kind": "relationship", "relationship": "Stock level is held in Warehouse"},
    },
    {
        "id": "ST121",
        "type": "concept",
        "wording": "An outbound delivery is the goods we send out of a warehouse.",
        "parts": {"name": said("Outbound delivery"), "definition": said("the goods we send out of a warehouse")},
        "evidence": ["W2:out_def"],
        "check": {"kind": "concept", "concept": "Outbound delivery"},
    },
    {
        "id": "ST122",
        "type": "property",
        "wording": "A credit note carries a reason.",
        "parts": {"concept": said("Credit note"), "name": said("Reason")},
        "evidence": ["W2:cn_reason"],
        "check": {"kind": "property", "concept": "Credit note", "property": "Reason"},
    },
]

# kind: one label with two definitions; one definition under two labels; two relationships that cannot both hold.
CONFLICTS = [
    {
        "id": "C1",
        "kind": "one label with two definitions",
        "label": "Open order",
        "statements": ["ST20", "ST21"],
        "ontologies": ["Operations", "Finance"],
    },
    {
        "id": "C2",
        "kind": "one definition under two labels",
        "label": "Inbound delivery / Consignment",
        "statements": ["ST08", "ST22"],
        "ontologies": ["Operations"],
    },
    {
        "id": "C3",
        "kind": "two relationships that cannot both hold",
        "label": "Supplier of a purchase order",
        "statements": ["ST69", "ST70"],
        "ontologies": ["Operations"],
    },
]

# A duplicate is another word for a concept already stated; it is offered as "same as", never as a new concept.
DUPLICATES = [
    {"id": "DU1", "statement": "ST23", "same_as": "Supplier", "of_statement": "ST01", "kind": "synonym"},
    {"id": "DU2", "statement": "ST24", "same_as": "Purchase order", "of_statement": "ST02", "kind": "abbreviation"},
    {"id": "DU3", "statement": "ST25", "same_as": "Goods receipt", "of_statement": "ST09", "kind": "abbreviation"},
    {"id": "DU4", "statement": "ST26", "same_as": "Purchase order line", "of_statement": "ST03", "kind": "alias"},
]

# Facts the data holds that nobody said: each must become a question from the data in Conformance.
QUESTIONS_FROM_DATA = [
    {"id": "QD1", "kind": "a state value nobody named", "concept": "Inbound delivery", "state": "SH"},
    {"id": "QD2", "kind": "a transition that is not designed", "concept": "Purchase order", "from": "SE", "to": "AP"},
    {"id": "QD3", "kind": "one metric computed in two ways", "metric": "M01", "rule": "R01"},
]

# Words no sentence of the material may hold, so that the facts of QUESTIONS_FROM_DATA stay unsaid.
UNSAID_WORDS = ["shipped", "ships", "rework", "back to approved", "confirmed delivery date is passed"]

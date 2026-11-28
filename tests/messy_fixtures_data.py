"""Thirty fictional messy free-text orders the rule parser cannot fully read. Expected JSON is ground truth."""

from __future__ import annotations

MESSY_SENDER = "messy.buyer@fictional.test"


def _line(code: str, qty: float, unit: str = "pcs", price: float | None = 12.5, serials: list | None = None):
    row = {"product_code": code, "qty": qty, "unit": unit, "price": price}
    if serials:
        row["serials"] = serials
    return row


def _order(name: str, text: str, partner: str, lines: list, ref: str = "", kind: str = "order"):
    expected = {"partner": partner, "lines": lines}
    if ref:
        expected["reference"] = ref
    return {
        "name": name,
        "kind": kind,
        "sender": MESSY_SENDER,
        "attachments": [f"{name}.txt"],
        "body_text": "",
        "text": text.strip() + "\n",
        "expected": expected,
    }


MESSY_FIXTURES = [
    _order(
        "messy_01",
        """Hi team — plese send ASAP

Customer: Harbor Traders
P.O ref MSY-01

Blu Wdget  INT-100  qty two @ 12.50 EUR each

thnks""",
        "Harbor Traders",
        [_line("INT-100", 2, price=12.5)],
        ref="MSY-01",
    ),
    _order(
        "messy_02",
        """ORDER (also second request below — use first block only)

Customer: Harbor Traders | PO MSY-02-A
INT-100 Blue Widget x 3

---SECOND ORDER---
Customer: Other Co
BAR-200 x 99""",
        "Harbor Traders",
        [_line("INT-100", 3)],
        ref="MSY-02-A",
    ),
    _order(
        "messy_03",
        """Purchase order MSY-03
Customer - Sand Dune Supplies

Code | Desc | Qty | Price
-----|------|-----|------
INT-100 | Blue Widget | 4 | 12.50
SER-300 | Serial Sensor | one | 45.00""",
        "Sand Dune Supplies",
        [_line("INT-100", 4), _line("SER-300", 1, price=45.0)],
        ref="MSY-03",
    ),
    _order(
        "messy_04",
        """PO MSY-04
Customer: Harbor Traders

need five (5) of the Blue Widget — cat code INT-100
unit price twelve point five""",
        "Harbor Traders",
        [_line("INT-100", 5)],
        ref="MSY-04",
    ),
    _order(
        "messy_05",
        """Tax Invoice style but its an order MSY-05
Customer: Sand Dune Supplies

1x BAR-200  Barcode Sample Part  @ 8.75
2 boxes SER-300  (2 each) """,
        "Sand Dune Supplies",
        [_line("BAR-200", 1, price=8.75), _line("SER-300", 2, unit="box")],
        ref="MSY-05",
    ),
    _order(
        "messy_06",
        """Customer: Harbor Traders
Order # MSY-06

नीला विजेट / Blue Widget INT-100 — qty इक (1) @ 12.5""",
        "Harbor Traders",
        [_line("INT-100", 1)],
        ref="MSY-06",
    ),
    _order(
        "messy_07",
        """PO MSY-07
Customer: Sand Dune Supplies

مستشعر Serial Sensor SER-300  qty: ثلاثة (3)  سعر 45""",
        "Sand Dune Supplies",
        [_line("SER-300", 3, price=45.0)],
        ref="MSY-07",
    ),
    _order(
        "messy_08",
        """MSY-08
Customer: Harbor Traders

INT-10O Blue Widget qty 2   (letter O not zero in code line — correct SKU INT-100)""",
        "Harbor Traders",
        [_line("INT-100", 2)],
        ref="MSY-08",
    ),
    _order(
        "messy_09",
        """Customer: Sand Dune Supplies
Reference MSY-09

* INT-100  x2  Blue Widget
* SER-300  serial sensor  quantity: three""",
        "Sand Dune Supplies",
        [_line("INT-100", 2), _line("SER-300", 3, price=45.0)],
        ref="MSY-09",
    ),
    _order(
        "messy_10",
        """Dispatch note MSY-10
Customer: Harbor Traders

SER-300  2 pcs  serials SN-Alpha SN-Beta""",
        "Harbor Traders",
        [_line("SER-300", 2, price=45.0, serials=["SN-Alpha", "SN-Beta"])],
        ref="MSY-10",
        kind="dispatch",
    ),
    _order(
        "messy_11",
        """PO MSY-11
bill to: Harbor Traders

six blue widgets (INT-100) total 75.00""",
        "Harbor Traders",
        [_line("INT-100", 6, price=12.5)],
        ref="MSY-11",
    ),
    _order(
        "messy_12",
        """Customer: Sand Dune Supplies — order MSY-12

BAR200 barcode sample  qty 3  (missing dash in code)
price 8.75 ea""",
        "Sand Dune Supplies",
        [_line("BAR-200", 3, price=8.75)],
        ref="MSY-12",
    ),
    _order(
        "messy_13",
        """MSY-13
Customer: Harbor Traders

Line1: 2× INT-100 @12.50
Line2: 1× BAR-200 @8.75""",
        "Harbor Traders",
        [_line("INT-100", 2), _line("BAR-200", 1, price=8.75)],
        ref="MSY-13",
    ),
    _order(
        "messy_14",
        """Customer: Sand Dune Supplies
PO MSY-14

0.5 dozen INT-100  (treat as 6 pcs) @ 12.5""",
        "Sand Dune Supplies",
        [_line("INT-100", 6)],
        ref="MSY-14",
    ),
    _order(
        "messy_15",
        """MSY-15 order
customer: Harbor Traders

Blue Widget  qty four  code INT-100""",
        "Harbor Traders",
        [_line("INT-100", 4)],
        ref="MSY-15",
    ),
    _order(
        "messy_16",
        """Customer: Sand Dune Supplies
Order ref MSY-16

INT-100    2    pcs    12,50 EUR
SER-300    1    each   45,00""",
        "Sand Dune Supplies",
        [_line("INT-100", 2), _line("SER-300", 1, price=45.0)],
        ref="MSY-16",
    ),
    _order(
        "messy_17",
        """PO#MSY-17
Customer: Harbor Traders

Please ship 3 units of serial sensor SER-300""",
        "Harbor Traders",
        [_line("SER-300", 3, price=45.0)],
        ref="MSY-17",
    ),
    _order(
        "messy_18",
        """MSY-18
Customer — Harbor Traders

part: Blue Widget (INT-100)
amount: two pieces
net: 25.00""",
        "Harbor Traders",
        [_line("INT-100", 2, price=12.5)],
        ref="MSY-18",
    ),
    _order(
        "messy_19",
        """Customer: Sand Dune Supplies
MSY-19

TAB as spaces:
INT-100\tBlue Widget\t2\t12.50
BAR-200\tBarcode Sample\t1\t8.75""",
        "Sand Dune Supplies",
        [_line("INT-100", 2), _line("BAR-200", 1, price=8.75)],
        ref="MSY-19",
    ),
    _order(
        "messy_20",
        """order MSY-20
Customer: Harbor Traders

ALL CAPS BLUE WIDGET INT-100 QTY 1""",
        "Harbor Traders",
        [_line("INT-100", 1)],
        ref="MSY-20",
    ),
    _order(
        "messy_21",
        """MSY-21
Customer: Sand Dune Supplies

1 pallet = 10 pcs INT-100  (qty 10) @ 12.5""",
        "Sand Dune Supplies",
        [_line("INT-100", 10)],
        ref="MSY-21",
    ),
    _order(
        "messy_22",
        """Customer: Harbor Traders PO MSY-22

widget blue INT-100 2nr @12.50""",
        "Harbor Traders",
        [_line("INT-100", 2)],
        ref="MSY-22",
    ),
    _order(
        "messy_23",
        """MSY-23
Customer: Sand Dune Supplies

SER-300  qty: 2 (two)  price forty-five""",
        "Sand Dune Supplies",
        [_line("SER-300", 2, price=45.0)],
        ref="MSY-23",
    ),
    _order(
        "messy_24",
        """Customer: Harbor Traders
Order MSY-24

- one (1) × BAR-200 barcode sample @ 8.75""",
        "Harbor Traders",
        [_line("BAR-200", 1, price=8.75)],
        ref="MSY-24",
    ),
    _order(
        "messy_25",
        """PO MSY-25
Customer: Sand Dune Supplies

INT-100 Blue Widget  quantity eight 8 @ 12.5""",
        "Sand Dune Supplies",
        [_line("INT-100", 8)],
        ref="MSY-25",
    ),
    _order(
        "messy_26",
        """MSY-26
Customer: Harbor Traders

Mixed: 2 INT-100 and three SER-300 sensors""",
        "Harbor Traders",
        [_line("INT-100", 2), _line("SER-300", 3, price=45.0)],
        ref="MSY-26",
    ),
    _order(
        "messy_27",
        """Customer: Sand Dune Supplies ref MSY-27

لون أزرق / Blue Widget
INT-100  qty 2  USD 12.50""",
        "Sand Dune Supplies",
        [_line("INT-100", 2)],
        ref="MSY-27",
    ),
    _order(
        "messy_28",
        """MSY-28 customer Harbor Traders

Item 7731 blue widget code INT-100 qty II (roman 2)""",
        "Harbor Traders",
        [_line("INT-100", 2)],
        ref="MSY-28",
    ),
    _order(
        "messy_29",
        """Customer: Sand Dune Supplies — MSY-29

BAR-200 ×1 @8.75
INT-100 ×2 @12.50
(extra noise line without qty: mystery gadget ZZZ-9)""",
        "Sand Dune Supplies",
        [_line("BAR-200", 1, price=8.75), _line("INT-100", 2)],
        ref="MSY-29",
    ),
    _order(
        "messy_30",
        """Final messy PO MSY-30
Customer: Harbor Traders

0901234123457  barcode order  qty 2  (maps to INT-100 in catalogue)
@ 12.50""",
        "Harbor Traders",
        [_line("INT-100", 2)],
        ref="MSY-30",
    ),
]


def all_messy_fixtures():
    return list(MESSY_FIXTURES)


def materialize_messy_fixtures(root):
    """Write all messy .txt files under root (fixtures/messy layout)."""
    from pathlib import Path

    root = Path(root)
    for fixture in MESSY_FIXTURES:
        folder = root / fixture["name"]
        folder.mkdir(parents=True, exist_ok=True)
        attachment = fixture["attachments"][0]
        (folder / attachment).write_text(fixture["text"], encoding="utf-8")

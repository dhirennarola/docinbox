"""Fictional document definitions (no real company names). Adapted for DocInbox file fixtures."""

import csv
import io

from lxml import etree


def _csv_bytes(rows):
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerows(rows)
    return stream.getvalue().encode()


def _xlsx_bytes(rows):
    import openpyxl

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    for row in rows:
        sheet.append(row)
    data = io.BytesIO()
    workbook.save(data)
    return data.getvalue()


def _ubl_order(reference, customer_name, customer_vat, lines):
    ns = "urn:oasis:names:specification:ubl:schema:xsd:Order-2"
    root = etree.Element(f"{{{ns}}}Order")
    etree.SubElement(root, f"{{{ns}}}ID").text = reference
    party = etree.SubElement(root, f"{{{ns}}}BuyerCustomerParty")
    party_inner = etree.SubElement(party, f"{{{ns}}}Party")
    name_node = etree.SubElement(etree.SubElement(party_inner, f"{{{ns}}}PartyName"), f"{{{ns}}}Name")
    name_node.text = customer_name
    vat = etree.SubElement(etree.SubElement(party_inner, f"{{{ns}}}PartyTaxScheme"), f"{{{ns}}}CompanyID")
    vat.text = customer_vat
    for idx, line in enumerate(lines, start=1):
        line_node = etree.SubElement(root, f"{{{ns}}}OrderLine")
        etree.SubElement(line_node, f"{{{ns}}}ID").text = str(idx)
        item_line = etree.SubElement(line_node, f"{{{ns}}}LineItem")
        qty_node = etree.SubElement(item_line, f"{{{ns}}}Quantity", unitCode=line.get("unit_code", "C62"))
        qty_node.text = str(line["qty"])
        item = etree.SubElement(item_line, f"{{{ns}}}Item")
        etree.SubElement(item, f"{{{ns}}}Name").text = line.get("name", "")
        if line.get("buyer_code"):
            buyer = etree.SubElement(item, f"{{{ns}}}BuyersItemIdentification")
            etree.SubElement(buyer, f"{{{ns}}}ID").text = line["buyer_code"]
        if line.get("seller_code"):
            seller = etree.SubElement(item, f"{{{ns}}}SellersItemIdentification")
            etree.SubElement(seller, f"{{{ns}}}ID").text = line["seller_code"]
        if line.get("price") is not None:
            price_node = etree.SubElement(item_line, f"{{{ns}}}Price")
            etree.SubElement(price_node, f"{{{ns}}}PriceAmount").text = str(line["price"])
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


def _ubl_invoice(reference, supplier_name, supplier_vat, lines):
    ns = "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
    root = etree.Element(f"{{{ns}}}Invoice")
    etree.SubElement(root, f"{{{ns}}}ID").text = reference
    party = etree.SubElement(root, f"{{{ns}}}AccountingSupplierParty")
    party_inner = etree.SubElement(party, f"{{{ns}}}Party")
    name_node = etree.SubElement(etree.SubElement(party_inner, f"{{{ns}}}PartyName"), f"{{{ns}}}Name")
    name_node.text = supplier_name
    vat = etree.SubElement(etree.SubElement(party_inner, f"{{{ns}}}PartyTaxScheme"), f"{{{ns}}}CompanyID")
    vat.text = supplier_vat
    for idx, line in enumerate(lines, start=1):
        line_node = etree.SubElement(root, f"{{{ns}}}InvoiceLine")
        etree.SubElement(line_node, f"{{{ns}}}ID").text = str(idx)
        qty_node = etree.SubElement(line_node, f"{{{ns}}}InvoicedQuantity", unitCode=line.get("unit_code", "C62"))
        qty_node.text = str(line["qty"])
        item = etree.SubElement(line_node, f"{{{ns}}}Item")
        etree.SubElement(item, f"{{{ns}}}Name").text = line.get("name", "")
        if line.get("seller_code"):
            seller = etree.SubElement(item, f"{{{ns}}}SellersItemIdentification")
            etree.SubElement(seller, f"{{{ns}}}ID").text = line["seller_code"]
        if line.get("price") is not None:
            price_node = etree.SubElement(line_node, f"{{{ns}}}Price")
            etree.SubElement(price_node, f"{{{ns}}}PriceAmount").text = str(line["price"])
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


def _ubl_dispatch(reference, supplier_name, supplier_vat, lines):
    ns = "urn:oasis:names:specification:ubl:schema:xsd:DespatchAdvice-2"
    root = etree.Element(f"{{{ns}}}DespatchAdvice")
    etree.SubElement(root, f"{{{ns}}}ID").text = reference
    party = etree.SubElement(root, f"{{{ns}}}DespatchSupplierParty")
    party_inner = etree.SubElement(party, f"{{{ns}}}Party")
    name_node = etree.SubElement(etree.SubElement(party_inner, f"{{{ns}}}PartyName"), f"{{{ns}}}Name")
    name_node.text = supplier_name
    vat = etree.SubElement(etree.SubElement(party_inner, f"{{{ns}}}PartyTaxScheme"), f"{{{ns}}}CompanyID")
    vat.text = supplier_vat
    for idx, line in enumerate(lines, start=1):
        line_node = etree.SubElement(root, f"{{{ns}}}DespatchLine")
        etree.SubElement(line_node, f"{{{ns}}}ID").text = str(idx)
        qty_node = etree.SubElement(line_node, f"{{{ns}}}DeliveredQuantity", unitCode=line.get("unit_code", "C62"))
        qty_node.text = str(line["qty"])
        item = etree.SubElement(line_node, f"{{{ns}}}Item")
        etree.SubElement(item, f"{{{ns}}}Name").text = line.get("name", "")
        if line.get("seller_code"):
            seller = etree.SubElement(item, f"{{{ns}}}SellersItemIdentification")
            etree.SubElement(seller, f"{{{ns}}}ID").text = line["seller_code"]
        for serial in line.get("serials", []):
            instance = etree.SubElement(item, f"{{{ns}}}ItemInstance")
            etree.SubElement(instance, f"{{{ns}}}SerialID").text = serial
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


def _expected_line(line, product_code="INT-100", serials=None, include_price=True):
    values = {
        "product_code": product_code,
        "qty": line["qty"],
        "unit": line.get("unit", "pcs"),
        "serials": list(serials or []),
    }
    if include_price:
        values["price"] = line.get("price", 12.5)
    return values


def order_fixtures():
    fixtures = []
    layouts = ("text", "pdf", "csv", "xlsx", "ubl")
    for layout in layouts:
        for index in range(1, 7):
            key = f"{layout}_{index}"
            sender = f"{layout}.buyer@alpine.test"
            reference = f"ALP-{layout.upper()}-{index:02d}"
            qty = index + 1
            line = {"code": "A-CODE-100", "description": "Item 7731", "qty": qty, "unit": "pcs", "price": 12.5}
            expected = {
                "partner": "Alpine Retail",
                "reference": reference,
                "line_count": 1,
                "layout": layout,
                "lines": [_expected_line(line)],
            }
            kind = "order"
            pdf_plaintext = ""
            if layout == "text":
                body = (
                    f"Customer: Alpine Retail\n"
                    f"VAT: ALP123456\n"
                    f"Order No: {reference}\n"
                    f"{qty} pcs {line['code']} {line['description']} @ {line['price']}\n"
                )
                attachments = []
            elif layout == "pdf":
                body = f"Order No: {reference}\n"
                pdf_plaintext = (
                    f"Customer: Alpine Retail\nVAT: ALP123456\nOrder No: {reference}\n"
                    f"{qty} pcs {line['code']} {line['description']} @ {line['price']}\n"
                )
                attachments = [f"{key}.pdf"]
            elif layout == "csv":
                body = f"Customer: Alpine Retail\nOrder No: {reference}\n"
                attachments = [
                    (
                        f"{key}.csv",
                        _csv_bytes(
                            [
                                ["Code", "Description", "Qty", "Unit", "Price"],
                                [line["code"], line["description"], line["qty"], line["unit"], line["price"]],
                            ]
                        ),
                    )
                ]
            elif layout == "xlsx":
                body = f"Customer: Alpine Retail\nOrder No: {reference}\n"
                attachments = [
                    (
                        f"{key}.xlsx",
                        _xlsx_bytes(
                            [
                                ["Code", "Description", "Qty", "Unit", "Price"],
                                [line["code"], line["description"], line["qty"], line["unit"], line["price"]],
                            ]
                        ),
                    )
                ]
            else:
                body = ""
                attachments = [
                    (
                        f"{key}.xml",
                        _ubl_order(
                            reference,
                            "Alpine Retail",
                            "ALP123456",
                            [
                                {
                                    "qty": qty,
                                    "buyer_code": line["code"],
                                    "name": line["description"],
                                    "price": line["price"],
                                }
                            ],
                        ),
                    )
                ]
            planted = None
            if index == 5:
                planted = "unknown_product"
                if layout in ("text", "pdf"):
                    bad = "2 pcs UNKNOWN-999 Mystery Item @ 1.00\n"
                    if layout == "text":
                        body += bad
                    else:
                        pdf_plaintext += bad
                    expected["line_count"] = 2
                elif layout == "csv":
                    rows = [
                        ["Code", "Description", "Qty", "Unit", "Price"],
                        [line["code"], line["description"], line["qty"], line["unit"], line["price"]],
                        ["UNKNOWN-999", "Mystery Item", 2, "pcs", 1.0],
                    ]
                    attachments = [(f"{key}.csv", _csv_bytes(rows))]
                    expected["line_count"] = 2
                elif layout == "xlsx":
                    rows = [
                        ["Code", "Description", "Qty", "Unit", "Price"],
                        [line["code"], line["description"], line["qty"], line["unit"], line["price"]],
                        ["UNKNOWN-999", "Mystery Item", 2, "pcs", 1.0],
                    ]
                    attachments = [(f"{key}.xlsx", _xlsx_bytes(rows))]
                    expected["line_count"] = 2
                else:
                    attachments = [
                        (
                            f"{key}.xml",
                            _ubl_order(
                                reference,
                                "Alpine Retail",
                                "ALP123456",
                                [
                                    {
                                        "qty": qty,
                                        "buyer_code": line["code"],
                                        "name": line["description"],
                                        "price": line["price"],
                                    },
                                    {"qty": 2, "buyer_code": "UNKNOWN-999", "name": "Mystery Item", "price": 1.0},
                                ],
                            ),
                        )
                    ]
                    expected["line_count"] = 2
                expected["lines"] = [
                    _expected_line(line),
                    _expected_line({"qty": 2, "unit": "pcs", "price": 1.0}, product_code=None),
                ]
            if index == 6:
                planted = "wrong_unit"
                wrong_line = {
                    "code": line["code"],
                    "description": line["description"],
                    "qty": 2,
                    "unit": "box",
                    "price": 12.5,
                }
                expected["lines"] = [_expected_line(wrong_line)]
                if layout == "text":
                    body = (
                        f"Customer: Alpine Retail\nVAT: ALP123456\nOrder No: {reference}\n"
                        f"{wrong_line['qty']} {wrong_line['unit']} {wrong_line['code']} {wrong_line['description']} @ {wrong_line['price']}\n"
                    )
                elif layout == "pdf":
                    pdf_plaintext = (
                        f"Customer: Alpine Retail\nVAT: ALP123456\nOrder No: {reference}\n"
                        f"{wrong_line['qty']} {wrong_line['unit']} {wrong_line['code']} {wrong_line['description']} @ {wrong_line['price']}\n"
                    )
                elif layout == "csv":
                    attachments = [
                        (
                            f"{key}.csv",
                            _csv_bytes(
                                [
                                    ["Code", "Description", "Qty", "Unit", "Price"],
                                    [
                                        wrong_line["code"],
                                        wrong_line["description"],
                                        wrong_line["qty"],
                                        wrong_line["unit"],
                                        wrong_line["price"],
                                    ],
                                ]
                            ),
                        )
                    ]
                elif layout == "xlsx":
                    attachments = [
                        (
                            f"{key}.xlsx",
                            _xlsx_bytes(
                                [
                                    ["Code", "Description", "Qty", "Unit", "Price"],
                                    [
                                        wrong_line["code"],
                                        wrong_line["description"],
                                        wrong_line["qty"],
                                        wrong_line["unit"],
                                        wrong_line["price"],
                                    ],
                                ]
                            ),
                        )
                    ]
                else:
                    attachments = [
                        (
                            f"{key}.xml",
                            _ubl_order(
                                reference,
                                "Alpine Retail",
                                "ALP123456",
                                [
                                    {
                                        "qty": wrong_line["qty"],
                                        "buyer_code": wrong_line["code"],
                                        "name": wrong_line["description"],
                                        "price": wrong_line["price"],
                                        "unit_code": "XBX",
                                    }
                                ],
                            ),
                        )
                    ]
            if layout == "text" and index == 4:
                planted = "unknown_customer"
                sender = "unknown@no-match.test"
                body = body.replace("Alpine Retail", "Unknown Buyer").replace("ALP123456", "")
                expected["partner"] = ""
            if layout == "csv" and index == 3:
                planted = "duplicate_order"
                reference = "ALP-TEXT-01"
                expected["reference"] = reference
                body = f"Customer: Alpine Retail\nOrder No: {reference}\n"
                attachments = [
                    (
                        f"{key}.csv",
                        _csv_bytes(
                            [
                                ["Code", "Description", "Qty", "Unit", "Price"],
                                [line["code"], line["description"], line["qty"], line["unit"], line["price"]],
                            ]
                        ),
                    )
                ]
            fixtures.append(
                {
                    "name": key,
                    "kind": kind,
                    "sender": sender,
                    "body_text": body,
                    "attachments": attachments,
                    "pdf_plaintext": pdf_plaintext,
                    "expected": expected,
                    "planted": planted,
                }
            )
    return fixtures


def dispatch_fixtures():
    fixtures = []
    for index in range(1, 11):
        reference = f"DSP-{index:02d}"
        sender = "dispatch@supplyco.test"
        qty = 2 if index % 2 else 1
        serials = [f"S{index}A", f"S{index}B"] if qty == 2 else [f"S{index}A"]
        line = {"code": "SER-300", "description": "Serial Sensor", "qty": qty, "unit": "pcs", "serials": serials}
        if index <= 2:
            layout = "text"
        elif index <= 4:
            layout = "pdf"
        elif index <= 6:
            layout = "csv"
        elif index <= 8:
            layout = "xlsx"
        else:
            layout = "ubl"
        expected = {
            "partner": "SupplyCo Logistics",
            "reference": reference,
            "layout": layout,
            "lines": [_expected_line(line, product_code="SER-300", serials=serials, include_price=False)],
        }
        pdf_plaintext = ""
        if index <= 2:
            body = (
                f"Supplier: SupplyCo Logistics\nVAT: SUP998877\nDispatch Note No: {reference}\n"
                f"{qty} pcs {line['code']} {line['description']}\n"
                f"Serials: {', '.join(serials)}\n"
            )
            attachments = []
        elif index <= 4:
            body = f"Dispatch note {reference}\n"
            pdf_plaintext = (
                f"Supplier: SupplyCo Logistics\nVAT: SUP998877\nDispatch Note No: {reference}\n"
                f"{qty} pcs {line['code']} {line['description']}\n"
                f"Serials: {', '.join(serials)}\n"
            )
            attachments = [f"dispatch_{index}.pdf"]
        elif index <= 6:
            body = f"Dispatch Note: {reference}\nSupplier: SupplyCo Logistics\n"
            attachments = [
                (
                    f"dispatch_{index}.csv",
                    _csv_bytes(
                        [
                            ["Code", "Description", "Qty", "Unit", "Serial"],
                            [line["code"], line["description"], line["qty"], line["unit"], " ".join(serials)],
                        ]
                    ),
                )
            ]
        elif index <= 8:
            body = f"Dispatch Note: {reference}\nSupplier: SupplyCo Logistics\n"
            attachments = [
                (
                    f"dispatch_{index}.xlsx",
                    _xlsx_bytes(
                        [
                            ["Code", "Description", "Qty", "Unit", "Serial"],
                            [line["code"], line["description"], line["qty"], line["unit"], " ".join(serials)],
                        ]
                    ),
                )
            ]
        else:
            body = ""
            attachments = [
                (
                    f"dispatch_{index}.xml",
                    _ubl_dispatch(
                        reference,
                        "SupplyCo Logistics",
                        "SUP998877",
                        [
                            {
                                "qty": line["qty"],
                                "name": line["description"],
                                "seller_code": line["code"],
                                "serials": serials,
                            }
                        ],
                    ),
                )
            ]
        planted = None
        if index == 9:
            planted = "duplicate_serial"
            dup_serials = ["S1A", "S1A"]
            attachments = [
                (
                    f"dispatch_{index}.xml",
                    _ubl_dispatch(
                        reference,
                        "SupplyCo Logistics",
                        "SUP998877",
                        [
                            {
                                "qty": 2,
                                "name": line["description"],
                                "seller_code": line["code"],
                                "serials": dup_serials,
                            }
                        ],
                    ),
                )
            ]
            expected["lines"] = [
                _expected_line(
                    {"qty": 2, "unit": "pcs"},
                    product_code="SER-300",
                    serials=dup_serials,
                    include_price=False,
                )
            ]
        if index == 10:
            planted = "unknown_product"
            attachments = [
                (
                    f"dispatch_{index}.xml",
                    _ubl_dispatch(
                        reference,
                        "SupplyCo Logistics",
                        "SUP998877",
                        [
                            {
                                "qty": 1,
                                "name": "Unknown Item",
                                "seller_code": "UNK-777",
                                "serials": ["X100"],
                            }
                        ],
                    ),
                )
            ]
            expected["lines"] = [
                _expected_line(
                    {"qty": 1, "unit": "pcs"},
                    product_code=None,
                    serials=["X100"],
                    include_price=False,
                )
            ]
        fixtures.append(
            {
                "name": f"dispatch_{index}",
                "kind": "dispatch",
                "sender": sender,
                "body_text": body,
                "attachments": attachments,
                "pdf_plaintext": pdf_plaintext,
                "expected": expected,
                "planted": planted,
            }
        )
    return fixtures


def invoice_fixtures():
    fixtures = []
    for index in range(1, 11):
        reference = f"INV-{index:02d}"
        sender = "invoice@vendorco.test"
        qty = index % 3 + 1
        line = {"code": "A-CODE-100", "description": "Item 7731", "qty": qty, "unit": "pcs", "price": 12.5}
        if index <= 2:
            layout = "text"
        elif index <= 4:
            layout = "pdf"
        elif index <= 6:
            layout = "csv"
        elif index <= 8:
            layout = "xlsx"
        else:
            layout = "ubl"
        expected = {
            "partner": "VendorCo Ltd",
            "reference": reference,
            "layout": layout,
            "lines": [_expected_line(line)],
        }
        pdf_plaintext = ""
        if index <= 2:
            body = (
                f"Supplier: VendorCo Ltd\nVAT: VEN123456\nTax Invoice No: {reference}\n"
                f"{qty} pcs {line['code']} {line['description']} @ {line['price']}\n"
            )
            attachments = []
        elif index <= 4:
            body = f"Supplier invoice {reference}\n"
            pdf_plaintext = (
                f"Supplier: VendorCo Ltd\nVAT: VEN123456\nTax Invoice No: {reference}\n"
                f"{qty} pcs {line['code']} {line['description']} @ {line['price']}\n"
            )
            attachments = [f"invoice_{index}.pdf"]
        elif index <= 6:
            body = f"Tax Invoice: {reference}\nSupplier: VendorCo Ltd\n"
            attachments = [
                (
                    f"invoice_{index}.csv",
                    _csv_bytes(
                        [
                            ["Code", "Description", "Qty", "Unit", "Price"],
                            [line["code"], line["description"], line["qty"], line["unit"], line["price"]],
                        ]
                    ),
                )
            ]
        elif index <= 8:
            body = f"Tax Invoice: {reference}\nSupplier: VendorCo Ltd\n"
            attachments = [
                (
                    f"invoice_{index}.xlsx",
                    _xlsx_bytes(
                        [
                            ["Code", "Description", "Qty", "Unit", "Price"],
                            [line["code"], line["description"], line["qty"], line["unit"], line["price"]],
                        ]
                    ),
                )
            ]
        else:
            body = ""
            attachments = [
                (
                    f"invoice_{index}.xml",
                    _ubl_invoice(
                        reference,
                        "VendorCo Ltd",
                        "VEN123456",
                        [
                            {
                                "qty": line["qty"],
                                "name": line["description"],
                                "seller_code": line["code"],
                                "price": line["price"],
                            }
                        ],
                    ),
                )
            ]
        fixtures.append(
            {
                "name": f"invoice_{index}",
                "kind": "invoice",
                "sender": sender,
                "body_text": body,
                "attachments": attachments,
                "pdf_plaintext": pdf_plaintext,
                "expected": expected,
                "planted": None,
            }
        )
    return fixtures


def all_fixtures():
    return order_fixtures() + dispatch_fixtures() + invoice_fixtures()

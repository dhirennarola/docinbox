"""Turn internal structures into the public JSON schema with confidence and reason per field."""


def field(value, confidence, reason):
    return {"value": value, "confidence": int(confidence), "reason": str(reason or "")}


def document_to_json(raw, matched, totals_info, meta):
    """Build the output document dict."""
    kind = raw.get("kind") or "order"
    doc_type = (
        "supplier_invoice" if kind == "invoice" else ("dispatch_note" if kind == "dispatch" else "customer_order")
    )
    ref_conf = 92 if raw.get("customer_ref") else 0
    ref_reason = "Reference read from document" if raw.get("customer_ref") else "No reference found"
    vat_conf = 90 if raw.get("customer_vat") else 0
    vat_reason = "Tax number read from document" if raw.get("customer_vat") else "No tax number found"

    lines_out = []
    for src, m in zip(raw.get("lines") or [], matched.get("lines") or [], strict=False):
        read_conf = src.get("conf", 75)
        lines_out.append(
            {
                "product_code": field(
                    m.get("catalogue_code") or "", m.get("match_confidence", 0), m.get("match_reason", "")
                ),
                "source_code": field(m.get("source_code") or "", read_conf, "Code as written on the document"),
                "description": field(m.get("description") or "", read_conf, "Description read from document"),
                "quantity": field(m.get("quantity"), read_conf, "Quantity read from document"),
                "unit": field(m.get("unit") or "", m.get("unit_confidence", 0), m.get("unit_reason", "")),
                "price": field(
                    m.get("price"), read_conf if m.get("price") is not None else 0, "Unit price read from document"
                ),
                "serials": field(m.get("serials") or [], read_conf, "Serial or lot numbers read from document"),
            }
        )
    # If matching produced extra structure without raw lines (AI), zip may be short
    if not lines_out and matched.get("lines"):
        for m in matched["lines"]:
            lines_out.append(
                {
                    "product_code": field(
                        m.get("catalogue_code") or "", m.get("match_confidence", 0), m.get("match_reason", "")
                    ),
                    "source_code": field(m.get("source_code") or "", 70, "From AI extraction"),
                    "description": field(m.get("description") or "", 70, "From AI extraction"),
                    "quantity": field(m.get("quantity"), 70, "From AI extraction"),
                    "unit": field(m.get("unit") or "", 70, "From AI extraction"),
                    "price": field(m.get("price"), 70, "From AI extraction"),
                    "serials": field(m.get("serials") or [], 70, "From AI extraction"),
                }
            )

    return {
        "document_type": doc_type,
        "reference": field(raw.get("customer_ref") or "", ref_conf, ref_reason),
        "party": {
            "name": field(
                matched.get("party_name") or "", matched.get("party_confidence", 0), matched.get("party_reason", "")
            ),
            "vat": field(raw.get("customer_vat") or "", vat_conf, vat_reason),
        },
        "lines": lines_out,
        "totals": {
            "document_total": field(
                totals_info.get("document_total"), totals_info.get("confidence", 0), totals_info.get("reason", "")
            ),
            "lines_sum": field(totals_info.get("lines_sum"), totals_info.get("confidence", 0), ""),
            "check_ok": totals_info.get("check_ok", True),
        },
        "meta": meta,
    }

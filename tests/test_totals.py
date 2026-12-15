from docinbox.totals import check_totals, extract_document_total


def test_totals_ok():
    lines = [{"price": 12.5, "quantity": 2}, {"price": 1.0, "quantity": 3}]
    info = check_totals(lines, 28.0)
    assert info["check_ok"] is True


def test_totals_mismatch():
    lines = [{"price": 10.0, "quantity": 2}]
    info = check_totals(lines, 30.0)
    assert info["check_ok"] is False
    assert "does not match" in info["reason"]


def test_extract_total():
    text = "Subtotal 20.00\nGrand Total: 25.50\n"
    assert extract_document_total(text) == 25.5


def test_no_total_when_the_document_states_none():
    assert extract_document_total("2 pcs A-CODE-100 Item 7731 @ 12.5\n") is None

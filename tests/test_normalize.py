from docinbox.lib.normalize import find_amounts, find_dates, find_vats, same_text


def test_find_amounts_and_vats():
    amounts = find_amounts("Total 1,234.50 EUR")
    assert amounts[0][0] == 1234.5
    assert find_vats("VAT GB123456789") == ["GB123456789"]


def test_find_vats_named_on_the_document():
    assert find_vats("VAT: VEN123456") == ["VEN123456"]
    assert find_vats("GST No. 123456789") == []
    assert find_vats("GST No: 123456789") == ["123456789"]
    assert find_vats("VAT: 12500.00\nVAT: 125000") == []


def test_find_dates_dmy():
    found = find_dates("Dated 25/03/2026", order="dmy")
    assert found[0][0] == "2026-03-25"


def test_same_text():
    assert same_text("Foo-Bar", "foo bar")
    assert not same_text("abc", "xyz")

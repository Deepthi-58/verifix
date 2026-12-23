from textlines import camel2under, indent, iter_splitlines, under2camel


def test_case():
    assert camel2under("HTTPServer") == "http_server"
    assert camel2under("Simple") == "simple"
    assert under2camel("one_two_three") == "OneTwoThree"


def test_splitlines():
    assert list(iter_splitlines("")) == []
    assert list(iter_splitlines("\r\nhi\rbye\r\n")) == ["", "hi", "bye", ""]
    assert list(iter_splitlines("x\n\ny z")) == ["x", "", "y z"]


def test_indent():
    assert indent("x\n\n\ny", "> ") == "> x\n\n\n> y"
    assert indent("x\ny", "-", newline="|") == "-x|-y"
    assert indent("x\n\ny", "-", key=lambda line: True) == "-x\n-\n-y"

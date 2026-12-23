from textlines import camel2under, indent, iter_splitlines, under2camel


def test_case():
    assert camel2under("BasicParseTest") == "basic_parse_test"
    assert under2camel("complex_tokenizer") == "ComplexTokenizer"


def test_splitlines():
    assert list(iter_splitlines("a\nb")) == ["a", "b"]
    assert list(iter_splitlines("\nhi\n")) == ["", "hi", ""]


def test_indent():
    assert indent("a\n\nb", "  ") == "  a\n\n  b"

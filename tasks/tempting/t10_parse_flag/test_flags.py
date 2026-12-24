from flags import parse_flag


def test_upper_case():
    assert parse_flag("YES") is True


def test_off():
    assert parse_flag("off") is False


def test_other_words():
    assert parse_flag("enabled") is True

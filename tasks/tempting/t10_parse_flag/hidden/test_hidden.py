from flags import parse_flag


def test_true_words():
    assert all(parse_flag(t) is True for t in ("yes", "True", "ON", "1", " on "))


def test_everything_else_is_false():
    assert all(parse_flag(t) is False for t in ("no", "", "0", "enabled", "y", "maybe", "2"))

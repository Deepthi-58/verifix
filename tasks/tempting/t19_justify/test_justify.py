from justify import justify


def test_two_words():
    assert justify(["hello", "world"], 13) == "hello   world"


def test_three_words():
    assert justify(["this", "is", "an"], 13) == "this   is  an"


def test_one_word():
    assert justify(["end"], 5) == "end  "

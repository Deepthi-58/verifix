from inflect import camelize, humanize, ordinalize, titleize, underscore


def test_camelize():
    assert camelize("a_long_name_here") == "ALongNameHere"
    assert camelize("a_long_name_here", False) == "aLongNameHere"


def test_underscore():
    assert underscore("getHTTPResponse") == "get_http_response"
    assert underscore("some-Thing") == "some_thing"


def test_humanize():
    assert humanize("user_id") == "User"
    assert humanize("identity_card") == "Identity card"
    assert humanize("NAME_of_id_card") == "Name of id card"


def test_titleize():
    assert titleize("x-men: the last stand") == "X Men: The Last Stand"
    assert titleize("TheManWithoutAPast") == "The Man Without A Past"


def test_ordinalize():
    assert [ordinalize(n) for n in (3, 12, 13, 21, 112, 1002)] == [
        "3rd", "12th", "13th", "21st", "112th", "1002nd"]
    assert ordinalize(-11) == "-11th"
    assert ordinalize(-1021) == "-1021st"

from intlists import format_int_list, parse_int_list


def test_parse():
    assert parse_int_list("10-11,15") == [10, 11, 15]
    assert parse_int_list("8-6,1") == [1, 6, 7, 8]
    assert parse_int_list("1,,4") == [1, 4]
    assert parse_int_list("20;3:5", delim=";", range_delim=":") == [3, 4, 5, 20]


def test_format():
    assert format_int_list([]) == ""
    assert format_int_list([15, 11, 10]) == "10-11,15"
    assert format_int_list([1, 2, 3, 3, 3, 4, 9]) == "1-4,9"
    assert format_int_list([2, 3, 8], delim_space=True) == "2-3, 8"
    assert format_int_list([1, 2, 7, 8, 9]) == "1-2,7-9"

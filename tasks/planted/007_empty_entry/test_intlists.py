from intlists import format_int_list, parse_int_list


def test_parse():
    assert parse_int_list("1,3,5-8") == [1, 3, 5, 6, 7, 8]
    assert parse_int_list("9,2-3") == [2, 3, 9]
    assert parse_int_list("") == []


def test_format():
    assert format_int_list([1, 3, 5, 6, 7]) == "1,3,5-7"
    assert format_int_list([4, 5, 5, 6]) == "4-6"
    assert format_int_list([1, 3], delim_space=True) == "1, 3"

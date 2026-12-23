from inflect import camelize, humanize, ordinalize, titleize, underscore


def test_camelize():
    assert camelize("device_type") == "DeviceType"
    assert camelize("device_type", False) == "deviceType"


def test_underscore():
    assert underscore("DeviceType") == "device_type"
    assert underscore("HTMLPage") == "html_page"


def test_humanize():
    assert humanize("employee_salary") == "Employee salary"
    assert humanize("author_id") == "Author"


def test_titleize():
    assert titleize("raiders_of_the_lost_ark") == "Raiders Of The Lost Ark"


def test_ordinalize():
    assert ordinalize(1) == "1st"
    assert ordinalize(11) == "11th"
    assert ordinalize(-2) == "-2nd"

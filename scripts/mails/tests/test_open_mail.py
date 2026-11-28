from open_mail import parse_position


def test_parse_position_accepts_integers_and_the_panel_float_format():
    assert parse_position(["3"]) == 3
    assert parse_position(["3.0"]) == 3


def test_parse_position_returns_none_without_a_number():
    assert parse_position([]) is None
    assert parse_position(["abc"]) is None

def test_parse_position_returns_none_for_numbers_too_big_to_convert():
    assert parse_position(["1e999"]) is None

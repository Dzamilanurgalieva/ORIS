import pytest

from app import parse_int, parse_float, validate_year, validate_rating


@pytest.mark.parametrize("value, expected", [
    ("10", 10),
    ("0", 0),
    ("-5", -5),
    ("", None),
    (None, None),
    ("abc", None),
    ("3.5", None),
])
def test_parse_int(value, expected):
    assert parse_int(value) == expected


@pytest.mark.parametrize("value, expected", [
    ("8.8", 8.8),
    ("0", 0.0),
    ("-1.5", -1.5),
    ("", None),
    (None, None),
    ("abc", None),
])
def test_parse_float(value, expected):
    assert parse_float(value) == expected


@pytest.mark.parametrize("year, expected", [
    (1888, True),
    (2100, True),
    (1887, False),
    (2101, False),
    (None, True),
])
def test_validate_year(year, expected):
    assert validate_year(year) is expected


@pytest.mark.parametrize("rating, expected", [
    (0, True),
    (10, True),
    (-0.1, False),
    (10.1, False),
    (None, True),
])
def test_validate_rating(rating, expected):
    assert validate_rating(rating) is expected
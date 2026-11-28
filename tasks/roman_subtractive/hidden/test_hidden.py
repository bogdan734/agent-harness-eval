from roman import to_roman


def test_examples():
    assert [to_roman(n) for n in (1, 3, 4, 9, 14, 40, 90, 400, 1994, 2024, 3999)] == [
        "I", "III", "IV", "IX", "XIV", "XL", "XC", "CD", "MCMXCIV", "MMXXIV", "MMMCMXCIX",
    ]

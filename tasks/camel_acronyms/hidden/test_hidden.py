from case import camel_to_snake


def test_plain():
    assert camel_to_snake("userName") == "user_name"


def test_pascal():
    assert camel_to_snake("UserAccountId") == "user_account_id"


def test_acronym_at_end():
    assert camel_to_snake("parseJSON") == "parse_json"


def test_digits():
    assert camel_to_snake("version2Update") == "version2_update"

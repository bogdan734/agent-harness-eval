from case import camel_to_snake


def test_acronym():
    assert camel_to_snake("HTTPServerError") == "http_server_error"

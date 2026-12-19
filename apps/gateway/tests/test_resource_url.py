"""The gateway accepts one absolute HTTP(S) resource identifier."""

import pytest

from app.utilities.resource_url import canonical_resource


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("HTTP://Gateway.Example:80/", "http://gateway.example"),
        ("https://Gateway.Example:443/API/?key=A%2Fb", "https://gateway.example/API?key=A%2Fb"),
        ("http://gateway.example:443/", "http://gateway.example:443"),
        ("http://[::1]:8100/", "http://[::1]:8100"),
        ("https://[2001:DB8::1]:443/", "https://[2001:db8::1]"),
    ],
)
def test_gateway_resource_preserves_address_and_query(url: str, expected: str) -> None:
    assert canonical_resource(url) == expected
    assert canonical_resource(expected) == expected


@pytest.mark.parametrize(
    "url",
    [
        "",
        "/gateway",
        "ftp://gateway.example",
        "https:///path",
        "https://user@gateway.example",
        "https://@gateway.example",
        "https://gateway.example:",
        "https://gateway.example:abc",
        "https://gateway.example:65536",
        "https://[::1",
        "https://[::1]extra:443",
        " https://gateway.example",
        "https://gate\nway.example",
        "https://gateway.example/\x00",
        "https://gateway.example/\x7f",
        "https://gateway.example\\path",
        "https://gateway.example#",
        "https://gateway.example/path#fragment",
        "https://gateway.example/%ZZ",
    ],
)
def test_malformed_resource_is_rejected(url: str) -> None:
    with pytest.raises(ValueError):
        canonical_resource(url)

import pytest

from app.core.etag import etag_matches, version_etag


def test_version_etag_is_quoted() -> None:
    assert version_etag(7) == '"7"'


@pytest.mark.parametrize(
    ("if_none_match", "expected"),
    [
        ('"7"', True),
        ('W/"7"', True),  # weak comparison
        ('"6", "7"', True),  # a list of ETags
        ("*", True),
        ('"6"', False),
        ('"77"', False),
        ("7", False),  # unquoted is not the same ETag
        ("", False),
        (None, False),
    ],
)
def test_etag_matches(if_none_match: str | None, expected: bool) -> None:
    assert etag_matches(if_none_match, '"7"') is expected

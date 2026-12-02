import pytest

from app.crawler.parsers.cs_parser import CSParser

parser = CSParser()


@pytest.mark.parametrize(
    "email",
    [
        "jane@gmail.com",
        "someone@google.com",
        "x@bcchr.ca",
        "x@notubc.ca",
        "ah-ugrad@cs.ubc.ca",
        "info@cs.ubc.ca",
        "datascience.director@ubc.ca",
        "cs-head@cs.ubc.ca",
    ],
)
def test_filter_drops_non_ubc_and_role_inboxes(email):
    assert parser.filter_ubc_emails([email]) == []


def test_filter_keeps_personal_ubc_emails_once():
    raw = ["jdoe@cs.ubc.ca", " jdoe@cs.ubc.ca", "jane.doe@ubc.ca", "JDOE@cs.ubc.ca"]
    assert parser.filter_ubc_emails(raw) == ["jdoe@cs.ubc.ca", "jane.doe@ubc.ca"]


@pytest.mark.parametrize(
    "url,slug",
    [
        ("/people/meghan-allen", "meghan-allen"),
        ("/people/meghan-allen/", "meghan-allen"),
        ("https://www.cs.ubc.ca/people/meghan-allen?x=1", "meghan-allen"),
    ],
)
def test_extract_slug(url, slug):
    assert parser.extract_slug(url) == slug

from mopidy_beets.actor import BeetsBackend


def test_invalid_uri(backend: BeetsBackend):
    refs = backend.library.lookup("beets:invalid_uri")
    assert refs == []

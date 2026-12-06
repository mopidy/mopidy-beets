import logging
from collections.abc import Iterator
from typing import Any

import pytest

from mopidy_beets.actor import BeetsBackend

from .helper_beets import BeetsAlbum, BeetsLibrary, BeetsTrack, populate_beets_library

BEETS_ALBUMS = [
    BeetsAlbum(
        "Album-1", "Artist-1/Artist-2", [BeetsTrack("Title-1")], "Genre-1/Genre-2"
    ),
    # Matches each part of the names above, but not the names.
    BeetsAlbum("Album-2", "Artist-1", [BeetsTrack("Artist-2")], "Genre-1"),
]


@pytest.fixture
def config(config: dict[str, Any]) -> Iterator[dict[str, Any]]:
    logging.getLogger("beets").disabled = True
    logging.getLogger("werkzeug").disabled = True
    library = BeetsLibrary()
    library.start()
    try:
        populate_beets_library(library, BEETS_ALBUMS)
        host, port = library.get_connection_pair()
        config["beets"]["hostname"] = host
        config["beets"]["port"] = port
        yield config
    finally:
        library.stop()


def browse_names(backend: BeetsBackend, uri: str) -> dict[str, list[str]]:
    return {
        ref.name: [child.name for child in backend.library.browse(ref.uri)]
        for ref in backend.library.browse(uri)
    }


def test_browse_albums_by_artist_with_slash(backend: BeetsBackend):
    assert browse_names(backend, "beets:library:albums-by-artist") == {
        "Artist-1": ["Album-2"],
        "Artist-1/Artist-2": ["Album-1"],
    }


def test_browse_albums_by_genre_with_slash(backend: BeetsBackend):
    result = browse_names(backend, "beets:library:albums-by-genre")
    assert {name: len(albums) for name, albums in result.items()} == {
        "Genre-1": 1,
        "Genre-1/Genre-2": 1,
    }
    assert "Album-1" in result["Genre-1/Genre-2"][0]


@pytest.mark.parametrize("exact", [True, False])
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("artist", "Artist-1/Artist-2"),
        ("albumartist", "Artist-1/Artist-2"),
        ("genre", "Genre-1/Genre-2"),
        ("any", "Artist-1/Artist-2"),
    ],
)
def test_search_with_slash(
    backend: BeetsBackend, *, field: str, value: str, exact: bool
):
    result = backend.library.search({field: [value]}, exact=exact)
    assert [track.name for track in result.tracks] == ["Title-1"]

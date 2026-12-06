import logging
from collections.abc import Iterator
from typing import Any

import pytest

from mopidy_beets.actor import BeetsBackend

from .helper_beets import BeetsAlbum, BeetsLibrary, BeetsTrack, populate_beets_library

BEETS_ALBUMS = [
    BeetsAlbum(
        "Album-Title-1",
        "Album-Artist-1",
        [
            BeetsTrack("Title-1"),
            BeetsTrack("Title-2"),
            BeetsTrack("Title-3"),
        ],
        "Genre-1",
        2012,
    ),
    BeetsAlbum(
        "Album-Title-2",
        "Album-Artist-2",
        [BeetsTrack("Title-1")],
    ),
]

BROWSE_CATEGORIES = (
    "albums-by-artist",
    "albums-by-genre",
    "albums-by-year",
)


@pytest.fixture
def beets_library() -> Iterator[BeetsLibrary]:
    logging.getLogger("beets").disabled = True
    logging.getLogger("werkzeug").disabled = True
    library = BeetsLibrary()
    library.start()
    try:
        populate_beets_library(library, BEETS_ALBUMS)
        yield library
    finally:
        library.stop()


@pytest.fixture
def config(config: dict[str, Any], beets_library: BeetsLibrary) -> dict[str, Any]:
    host, port = beets_library.get_connection_pair()
    config["beets"]["hostname"] = host
    config["beets"]["port"] = port
    return config


def get_uri(*components: str) -> str:
    return ":".join(("beets", "library", *components))


@pytest.mark.parametrize("category", BROWSE_CATEGORIES)
def test_categories(backend: BeetsBackend, category: str):
    response = backend.library.browse("beets:library")
    assert len(response) == len(BROWSE_CATEGORIES)
    assert get_uri(category) in (item.uri for item in response)


def test_browse_albums_by_artist(backend: BeetsBackend):
    response = backend.library.browse("beets:library:albums-by-artist")
    expected_album_artists = sorted(album.artist for album in BEETS_ALBUMS)
    received_album_artists = [item.name for item in response]
    assert received_album_artists == expected_album_artists


def test_browse_albums_by_genre(backend: BeetsBackend):
    response = backend.library.browse("beets:library:albums-by-genre")
    expected_album_genres = sorted(album.genre for album in BEETS_ALBUMS)
    received_album_genres = [item.name for item in response]
    assert received_album_genres == expected_album_genres


def test_browse_albums_by_year(backend: BeetsBackend):
    response = backend.library.browse("beets:library:albums-by-year")
    expected_album_years = sorted(str(album.year) for album in BEETS_ALBUMS)
    received_album_years = [item.name for item in response]
    assert received_album_years == expected_album_years


# Mopidy 4.x gives the track name field to backends as "track", and
# Mopidy 5.0 gives it as "track_name".
@pytest.mark.parametrize("field", ["track", "track_name"])
def test_distinct_track_name_returns_titles(backend: BeetsBackend, field: str):
    result = backend.library.get_distinct(field)
    assert result == {"Title-1", "Title-2", "Title-3"}


def test_search_any_with_int_value(backend: BeetsBackend):
    result = backend.library.search({"any": [2]})
    assert result.uri == "beets:search-2"


def test_search_with_iterator_values(backend: BeetsBackend):
    result = backend.library.search({"any": iter(["x"])})
    assert result.uri == "beets:search-x"

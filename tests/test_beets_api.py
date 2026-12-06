import logging
from collections.abc import Iterator
from typing import Any
from unittest import mock

import pytest

from mopidy_beets.actor import BeetsBackend

from . import TEST_DATA_DIRECTORY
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
        TEST_DATA_DIRECTORY / "cover.png",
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


def get_album_ids(beets_library: BeetsLibrary) -> dict[str, int]:
    return {album.album: album.id for album in beets_library.lib.albums()}


def get_track_ids(beets_library: BeetsLibrary, album_id: int) -> list[int]:
    return [item.id for item in beets_library.lib.items(f"album_id:{album_id}")]


def get_art_url(backend: BeetsBackend, album_id: int) -> str:
    return f"{backend.beets_api.api_endpoint}/album/{album_id}/art"


def test_get_images_for_album(backend: BeetsBackend, beets_library: BeetsLibrary):
    album_id = get_album_ids(beets_library)["Album-Title-1"]
    uri = get_uri(f"album;{album_id}")

    result = backend.library.get_images([uri])

    assert [image.uri for image in result[uri]] == [get_art_url(backend, album_id)]


def test_get_images_for_track(backend: BeetsBackend, beets_library: BeetsLibrary):
    album_id = get_album_ids(beets_library)["Album-Title-1"]
    track_id = get_track_ids(beets_library, album_id)[0]
    uri = get_uri(f"track;{track_id}")

    result = backend.library.get_images([uri])

    assert [image.uri for image in result[uri]] == [get_art_url(backend, album_id)]


def test_get_images_for_album_without_art(
    backend: BeetsBackend, beets_library: BeetsLibrary
):
    album_id = get_album_ids(beets_library)["Album-Title-2"]
    track_id = get_track_ids(beets_library, album_id)[0]
    uris = [get_uri(f"album;{album_id}"), get_uri(f"track;{track_id}")]

    assert backend.library.get_images(uris) == {}


@pytest.mark.parametrize(
    "uri",
    [
        get_uri("album;abc"),
        get_uri("album;../1"),
        get_uri("track;1%2F..%2Fart"),
        get_uri("track;999"),
        get_uri("artist;Album-Artist-1"),
        get_uri("albums-by-artist"),
        "beets:library",
        "other:album;1",
    ],
)
def test_get_images_ignores_other_uris(backend: BeetsBackend, uri: str):
    assert backend.library.get_images([uri]) == {}


def test_get_images_checks_album_art_once(
    backend: BeetsBackend, beets_library: BeetsLibrary
):
    album_id = get_album_ids(beets_library)["Album-Title-1"]
    uris = [
        get_uri(f"track;{track_id}")
        for track_id in get_track_ids(beets_library, album_id)
    ]
    client = backend.beets_api._client  # noqa: SLF001

    with mock.patch.object(client, "head", wraps=client.head) as head:
        result = backend.library.get_images(uris)

    assert len(result) == len(uris)
    head.assert_called_once()

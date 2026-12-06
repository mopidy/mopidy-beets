import logging
from collections.abc import Iterator
from typing import Any

import httpx
import pytest
from mopidy.config import ProxyConfig
from pytest_httpx import HTTPXMock

from mopidy_beets.actor import BeetsBackend
from mopidy_beets.client import BeetsRemoteClient

from .helper_beets import BeetsAlbum, BeetsLibrary, BeetsTrack, populate_beets_library

BEETS_ALBUMS = [
    BeetsAlbum(
        "Album-1", "Artist-1/Artist-2", [BeetsTrack("Title-1")], "Genre-1/Genre-2"
    ),
    # Matches each part of the names above, but not the names.
    BeetsAlbum("Album-2", "Artist-1", [BeetsTrack("Artist-2")], "Genre-1"),
    BeetsAlbum(
        "Album-3", "Artist-3: Artist-4", [BeetsTrack("Title-3")], "Genre-3: Genre-4"
    ),
    # Matches each part of the names above, but not the names.
    BeetsAlbum("Album-4", "Artist-3", [BeetsTrack("Artist-4")], "Genre-3"),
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
    result = browse_names(backend, "beets:library:albums-by-artist")
    assert result["Artist-1/Artist-2"] == ["Album-1"]
    assert result["Artist-1"] == ["Album-2"]


def test_browse_albums_by_genre_with_slash(backend: BeetsBackend):
    result = browse_names(backend, "beets:library:albums-by-genre")
    assert len(result["Genre-1/Genre-2"]) == 1
    assert "Album-1" in result["Genre-1/Genre-2"][0]
    assert len(result["Genre-1"]) == 1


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


def test_browse_albums_by_artist_with_colon(backend: BeetsBackend):
    result = browse_names(backend, "beets:library:albums-by-artist")
    assert result["Artist-3: Artist-4"] == ["Album-3"]
    assert result["Artist-3"] == ["Album-4"]


def test_browse_albums_by_genre_with_colon(backend: BeetsBackend):
    result = browse_names(backend, "beets:library:albums-by-genre")
    assert len(result["Genre-3: Genre-4"]) == 1
    assert "Album-3" in result["Genre-3: Genre-4"][0]
    assert len(result["Genre-3"]) == 1


@pytest.mark.parametrize("exact", [True, False])
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("artist", "Artist-3: Artist-4"),
        ("albumartist", "Artist-3: Artist-4"),
        ("genre", "Genre-3: Genre-4"),
        ("any", "Artist-3: Artist-4"),
    ],
)
def test_search_with_colon(
    backend: BeetsBackend, *, field: str, value: str, exact: bool
):
    result = backend.library.search({field: [value]}, exact=exact)
    assert [track.name for track in result.tracks] == ["Title-3"]


def test_get_album_art_url_with_connection_error(httpx_mock: HTTPXMock):
    httpx_mock.add_exception(httpx.ConnectError("Connection refused"))
    proxy_config = ProxyConfig(
        scheme=None, hostname=None, port=None, username=None, password=None
    )
    client = BeetsRemoteClient("http://beets.example", proxy_config)

    assert client.get_album_art_url(1) is None

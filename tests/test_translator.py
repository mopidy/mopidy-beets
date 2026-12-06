from typing import Any
from unittest import mock

import pytest
from mopidy.models import Artist

from mopidy_beets import translator


@pytest.fixture
def api() -> mock.Mock:
    return mock.Mock()


def make_item(**fields: Any) -> dict[str, Any]:
    return {"id": 1, "title": "Title", "artist": "Artist", **fields}


def test_parse_track_reads_composers_list(api: mock.Mock):
    track = translator.parse_track(
        make_item(composers=["Composer-1", "Composer-2"]), api
    )

    assert {composer.name for composer in track.composers} == {
        "Composer-1",
        "Composer-2",
    }
    assert (
        Artist(
            uri=translator.assemble_uri("beets:library:artist", id_value="Composer-1"),
            name="Composer-1",
        )
        in track.composers
    )


def test_parse_track_reads_composer_from_older_beets(api: mock.Mock):
    track = translator.parse_track(make_item(composer="Composer-1"), api)

    assert {composer.name for composer in track.composers} == {"Composer-1"}


def test_parse_track_without_composers(api: mock.Mock):
    track = translator.parse_track(make_item(composers=[]), api)

    assert track.composers == frozenset()


def test_parse_track_reads_first_genre_of_genres_list(api: mock.Mock):
    track = translator.parse_track(make_item(genres=["Genre-1", "Genre-2"]), api)

    assert track.genre == "Genre-1"


def test_parse_track_reads_genre_from_older_beets(api: mock.Mock):
    track = translator.parse_track(make_item(genre="Genre-1"), api)

    assert track.genre == "Genre-1"


def test_parse_track_without_genres(api: mock.Mock):
    track = translator.parse_track(make_item(genres=[]), api)

    assert track.genre is None


@pytest.mark.parametrize("name", [None, ""])
def test_parse_track_without_artist_name(api: mock.Mock, name: str | None):
    track = translator.parse_track(make_item(artist=name), api)

    assert track.artists == frozenset()


def test_parse_track_without_artist_key(api: mock.Mock):
    item = make_item()
    del item["artist"]

    track = translator.parse_track(item, api)

    assert track.artists == frozenset()


def test_parse_track_without_id(api: mock.Mock):
    item = make_item()
    del item["id"]

    assert translator.parse_track(item, api) is None


def test_parse_album_without_albumartist(api: mock.Mock):
    album = translator.parse_album({"id": 1, "album": "Album"}, api)

    assert album is not None
    assert album.artists == frozenset()


def test_parse_album_without_id(api: mock.Mock):
    assert translator.parse_album({"album": "Album"}, api) is None


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({}, None),
        ({"year": 0, "month": 0, "day": 0}, None),
        ({"year": None, "month": None, "day": None}, None),
        ({"year": 2001, "month": 0, "day": 0}, "2001"),
        ({"year": 2001, "month": 2, "day": 0}, "2001-02"),
        ({"year": 2001, "month": 2, "day": None}, "2001-02"),
        ({"year": 2001, "month": 0, "day": 3}, "2001"),
        ({"year": 2001, "month": None, "day": None}, "2001"),
        ({"year": 2001, "month": 2, "day": 3}, "2001-02-03"),
        (
            {"original_year": 0, "year": 2001, "month": 2, "day": 3},
            "2001-02-03",
        ),
        (
            {
                "original_year": 1999,
                "original_month": 4,
                "original_day": 0,
                "year": 2001,
                "month": 2,
                "day": 3,
            },
            "1999-04",
        ),
        (
            {
                "original_year": 1999,
                "original_month": 4,
                "original_day": 5,
                "year": 2001,
                "month": 2,
                "day": 3,
            },
            "1999-04-05",
        ),
    ],
)
def test_parse_date(fields: dict[str, Any], expected: str | None):
    assert translator.parse_date(fields) == expected


@pytest.mark.parametrize(
    ("field", "value", "attribute", "expected"),
    [
        ("length", 123.4567, "length", 123456),
        ("bitrate", 320000, "bitrate", 320),
        ("mtime", 1700000000.5, "last_modified", 1700000000),
    ],
)
def test_parse_track_converts_numbers(
    api: mock.Mock, field: str, value: float, attribute: str, expected: int
):
    track = translator.parse_track(make_item(**{field: value}), api)

    assert getattr(track, attribute) == expected


def test_parse_track_with_null_numbers(api: mock.Mock):
    track = translator.parse_track(
        make_item(length=None, bitrate=None, mtime=None), api
    )

    assert track.length is None
    assert track.bitrate is None
    assert track.last_modified is None

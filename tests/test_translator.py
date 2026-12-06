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

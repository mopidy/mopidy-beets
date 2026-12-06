import os
import random
import threading
import time
from pathlib import Path
from typing import NamedTuple

import beets.test._common
import werkzeug.serving
from beets.test.helper import PluginMixin as BeetsPluginMixin
from beets.test.helper import TestHelper as BeetsTestHelper
from beetsplug.web import app as beets_web_app

from . import TEST_DATA_DIRECTORY


class BeetsTrack(NamedTuple):
    title: str
    artist: str | None = None
    track: int | None = None


class BeetsAlbum(NamedTuple):
    title: str
    artist: str
    tracks: list
    genre: str = ""
    year: int = 0
    artpath: Path | None = None


# Manipulate beets's ressource path before any action wants to access these files.
beets.test._common.RSRC = TEST_DATA_DIRECTORY / "beets-rsrc"  # noqa: SLF001


class BeetsLibrary(BeetsPluginMixin, BeetsTestHelper):
    """Provide a temporary Beets library for testing against a real Beets web plugin."""

    db_on_disk = True

    def __init__(
        self,
        bind_host: str = "127.0.0.1",
        bind_port: int | None = None,
    ) -> None:
        self._app = beets_web_app
        # allow exceptions to propagate to the caller of the test client
        self._app.testing = True
        self._bind_host = bind_host
        if bind_port is None:
            self._bind_port = random.randint(10000, 32767)  # noqa: S311
        else:
            self._bind_port = bind_port
        self._server = None

        self.setup_beets()
        self._app.config["lib"] = self.lib
        self.load_plugins("web")
        # prepare the server instance
        self._server = werkzeug.serving.make_server(
            self._bind_host, self._bind_port, self._app
        )
        self._server_thread = threading.Thread(target=self._server.serve_forever)

    def start(self):
        self._server_thread.start()
        # wait for the server to be ready
        while self._server is None:
            time.sleep(0.1)

    def stop(self):
        if self._server_thread is not None:
            self._server.shutdown()
            self._server_thread.join()
            self._server_thread = None
        self.teardown_beets()

    def get_connection_pair(self):
        return (self._bind_host, self._bind_port)


def populate_beets_library(library: BeetsLibrary, albums: list[BeetsAlbum]) -> None:
    """Import the given albums into the Beets library."""
    for album in albums:
        album_items = []
        for track_index, track_data in enumerate(album.tracks):
            args = {
                "album": album.title,
                "albumartist": album.artist,
                "genre": album.genre,
                "artist": track_data.artist,
                "title": track_data.title,
                "track": track_data.track,
                "year": album.year,
            }
            for key, fallback_value in {
                "artist": album.artist,
                "track": track_index,
            }.items():
                if args[key] is None:
                    args[key] = fallback_value
            new_item = library.add_item_fixture(**args)
            album_items.append(new_item)
        beets_album = library.lib.add_album(album_items)
        if album.genre:
            # Modern Beets tracks genres on albums as a multi-valued list;
            # populate it so browsing by genre finds the album.
            beets_album["genres"] = [album.genre]
            beets_album.store()
        if album.artpath:
            beets_album.artpath = os.fsencode(album.artpath)
            beets_album.store()

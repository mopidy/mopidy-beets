from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mopidy.models import Ref

    from mopidy_beets.client import BeetsRemoteClient


class GenericBrowserBase:
    def __init__(self, ref: Ref, api: BeetsRemoteClient) -> None:
        self.ref = ref
        self.api = api

    def get_toplevel(self) -> list[Ref]:
        """Return the categories of this browser, for example one per genre."""
        raise NotImplementedError

    def get_directory(self, key: str) -> list[Ref]:
        """Return the content of a category, for example the albums of a genre.

        Args:
            key: The category from the URI, for example the genre name.
        """
        raise NotImplementedError

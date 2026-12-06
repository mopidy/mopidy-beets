import logging
from typing import Any

import pytest

from mopidy_beets.actor import BeetsBackend


@pytest.fixture
def config() -> dict[str, Any]:
    return {
        "beets": {
            "enabled": True,
            "hostname": "example.org",
            "port": 8337,
        },
        "proxy": {},
    }


@pytest.fixture
def backend(config: dict[str, Any]) -> BeetsBackend:
    logging.getLogger("mopidy_beets.library").disabled = True
    return BeetsBackend(config=config, audio=None)  # ty:ignore[invalid-argument-type]

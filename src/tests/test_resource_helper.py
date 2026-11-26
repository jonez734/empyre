"""resource_stub() builds the getresource() result the real Player returns for a defined resource.

Combat and ship code format counts with util.pluralize(**res), which needs singular and plural. A stub that
omits them raises TypeError, so the helper takes them from the game's RESOURCES definition.
"""

import pytest

from bbsengine6 import util
from empyre.player import RESOURCES

from .helpers import resource_stub


@pytest.mark.parametrize("name", ["soldiers", "land", "dragons", "grain", "ships"])
def test_stub_carries_the_definition_nouns(name):
    res = resource_stub(name)
    assert res["singular"] == RESOURCES[name]["singular"]
    assert res["plural"] == RESOURCES[name]["plural"]


def test_stub_feeds_pluralize_without_error():
    res = resource_stub("soldiers")
    # soldiers carries the game's emoji, which pluralize prepends.
    assert util.pluralize(3, **res) == ":military-helmet: 3 soldiers"


def test_stub_keeps_caller_overrides():
    res = resource_stub("land", emoji=":evergreen_tree:")
    assert res["emoji"] == ":evergreen_tree:"

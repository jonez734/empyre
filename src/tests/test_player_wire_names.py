"""Empyre's player messages on the bed wire use the empyre_player_ prefix.

Bed's router keeps one flat table of message types, so a bare name such as ``player_info`` could be taken by
another game on the same daemon. Empyre owns the empyre_player_ prefix. Bed's own names (``auth``, ``bank_*``)
are not renamed.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from empyre.services.player import _BedPlayerClient


def _client():
    client = _BedPlayerClient.__new__(_BedPlayerClient)
    client._conn = MagicMock()
    client._conn.send = AsyncMock(return_value={"type": "empyre_player_info_result", "player": {}})
    return client


def _sent(client):
    return client._conn.send.call_args.args[0]


@pytest.mark.parametrize(
    "call, expected_type",
    [
        (lambda c: c.load("alice"), "empyre_player_load"),
        (lambda c: c.info("alice"), "empyre_player_info"),
        (lambda c: c.history("alice", 5), "empyre_player_history"),
    ],
)
def test_player_messages_use_the_empyre_prefix(call, expected_type):
    import asyncio

    client = _client()
    asyncio.run(call(client))
    assert _sent(client)["type"] == expected_type


def test_no_bare_player_message_is_sent():
    import asyncio

    client = _client()
    for call in (lambda c: c.load("alice"), lambda c: c.info("alice"), lambda c: c.history("alice", 5)):
        asyncio.run(call(client))
        assert not _sent(client)["type"].startswith("player_")

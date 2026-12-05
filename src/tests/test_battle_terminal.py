"""Terminal answer to a battle notice: a key from inputchoice, mapped to the stored option key, then sent as a reply.

- Y maps to yes (hold) and N to no (fight now). The reply sent is the option key, not the typed letter.
- Anything other than Y or N is not sent (inputchoice keeps asking, so this only happens if it returns garbage).
"""

from unittest.mock import patch

import pytest

from empyre.combat import presence


def test_the_terminal_keys_map_to_the_notice_options():
    assert presence.TERMINAL_KEYS == {"Y": "yes", "N": "no"}


def test_the_prompt_offers_only_y_and_n():
    assert presence.TERMINAL_KEY_PROMPT_OPTIONS == "YN"


def test_y_sends_yes_and_returns_held():
    sent = {}

    def fake_reply(args, message_id, text, **kw):
        sent["text"] = text
        return {"ok": True, "choice": "yes"}

    with patch.object(presence, "ask_key", return_value="Y"), patch.object(presence, "send_reply", side_effect=fake_reply):
        out = presence.answer_notice_in_terminal(None, 9)
    assert sent["text"] == "yes"
    assert out == {"reason": "answered_hold", "choice": "yes"}


def test_n_sends_no_and_returns_fight():
    sent = {}

    def fake_reply(args, message_id, text, **kw):
        sent["text"] = text
        return {"ok": True, "choice": "no"}

    with patch.object(presence, "ask_key", return_value="N"), patch.object(presence, "send_reply", side_effect=fake_reply):
        out = presence.answer_notice_in_terminal(None, 9)
    assert sent["text"] == "no"
    assert out == {"reason": "answered_fight", "choice": "no"}


def test_a_refused_reply_is_reported_not_hidden():
    with patch.object(presence, "ask_key", return_value="Y"), \
         patch.object(presence, "send_reply", return_value={"ok": False, "code": "expired"}):
        out = presence.answer_notice_in_terminal(None, 9)
    assert out == {"reason": "refused", "code": "expired"}

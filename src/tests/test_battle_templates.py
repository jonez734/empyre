"""Battle wording lives in skin/tmpl/*.tmpl files, loaded through bbsengine6's load_template.

Each notice and outcome has its own file. A missing file raises a clear error. The text the battle code sends comes
from these files, so changing a file changes new notices, not ones already sent.
"""

import pytest

from empyre.combat import presence

NAMES = [
    "battle_notice",
    "battle_answered_hold",
    "battle_answered_fight",
    "battle_timed_out",
    "battle_invalid_limit",
    "battle_offline",
    "battle_followup",
]


@pytest.mark.parametrize("name", NAMES)
def test_each_battle_template_loads(name):
    text = presence.load_battle_template(name)
    assert text.strip()


def test_a_missing_battle_template_raises_a_clear_error():
    with pytest.raises(FileNotFoundError) as e:
        presence.load_battle_template("battle_does_not_exist")
    assert "battle_does_not_exist" in str(e.value)


def test_the_notice_names_the_attacker_placeholder():
    assert "{var:empyre.attackermoniker}" in presence.load_battle_template("battle_notice")


def test_outcome_text_is_taken_from_the_template_file():
    notices = presence.outcome_notices("timed_out", attacker="ada", target="bob")
    expected = presence.load_battle_template("battle_timed_out").strip()
    assert expected in notices["attacker"]["text"] or notices["attacker"]["text"] == expected


def test_invalid_limit_text_fills_the_invalid_count():
    notices = presence.outcome_notices("invalid_limit", attacker="ada", target="bob", invalid=3)
    assert "3" in notices["attacker"]["text"]


def test_the_follow_up_is_the_followup_template():
    follow = presence.on_battle_reply(None, {"id": 1}, "bob", None, "maybe")
    assert follow["template"] == presence.load_battle_template("battle_followup").strip()

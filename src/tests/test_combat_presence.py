"""pre_battle (attackarmy) on top of the reply-based presence: held on yes, fight otherwise.

The detailed reply rules live in test_battle_reply.py. These check the attack-level outcome.
"""

import argparse

from empyre.combat import attackarmy, presence


def test_an_online_target_who_answers_yes_holds_the_battle(monkeypatch):
    monkeypatch.setattr(presence, "start_battle", lambda *a, **k: {"reason": "answered_hold", "choice": "yes"})
    assert attackarmy.pre_battle(argparse.Namespace(), "attacker", "defender", pool=None, timeout=2) == "held"


def test_an_online_target_who_answers_no_is_fought(monkeypatch):
    monkeypatch.setattr(presence, "start_battle", lambda *a, **k: {"reason": "answered_fight", "choice": "no"})
    assert attackarmy.pre_battle(argparse.Namespace(), "attacker", "defender", pool=None, timeout=2) == "fight"


def test_no_answer_in_time_is_fought(monkeypatch):
    monkeypatch.setattr(presence, "start_battle", lambda *a, **k: {"reason": "timed_out"})
    assert attackarmy.pre_battle(argparse.Namespace(), "attacker", "defender", pool=None, timeout=2) == "fight"


def test_an_offline_target_is_fought_at_once(monkeypatch):
    monkeypatch.setattr(presence, "start_battle", lambda *a, **k: {"reason": "offline"})
    assert attackarmy.pre_battle(argparse.Namespace(), "attacker", "defender", pool=None, timeout=2) == "fight"

"""Attacking an island, as the archive does it (mdl.emp.delx2.txt:50304-50375).

- The island can be attacked only with at least one fort and three cannons (50316).
- Attacker strength: rnd(50) + ships*0.05 + nobles*0.002 (50329). Defender: rnd(50) + forts*0.05 + cannons*0.002 (50330).
- The attacker wins a round when their strength exceeds the defender's (50331).
- The ratio q is 1, or 10/20/50/100 as both sides' soldiers pass 300/700/2000/4000 (50326-50327).
"""

import pytest

from empyre.combat import island as isl


def test_an_island_with_no_fort_cannot_be_attacked():
    assert isl.attackable({"forts": 0, "cannons": 5}) is False


def test_an_island_with_fewer_than_three_cannons_cannot_be_attacked():
    assert isl.attackable({"forts": 2, "cannons": 2}) is False


def test_an_island_with_a_fort_and_three_cannons_can_be_attacked():
    assert isl.attackable({"forts": 1, "cannons": 3}) is True


@pytest.mark.parametrize(
    "attacker,defender,expected",
    [(100, 100, 1), (301, 301, 10), (701, 701, 20), (2001, 2001, 50), (4001, 4001, 100), (301, 100, 1)],
)
def test_the_ratio_follows_the_archive_thresholds(attacker, defender, expected):
    assert isl.ratio(attacker, defender) == expected


def test_attacker_strength_uses_ships_and_nobles(monkeypatch):
    monkeypatch.setattr(isl, "rnd50", lambda: 0)
    assert isl.attacker_strength(ships=100, nobles=1000) == pytest.approx(100 * 0.05 + 1000 * 0.002)


def test_defender_strength_uses_forts_and_cannons(monkeypatch):
    monkeypatch.setattr(isl, "rnd50", lambda: 0)
    assert isl.defender_strength(forts=10, cannons=500) == pytest.approx(10 * 0.05 + 500 * 0.002)


def test_the_attacker_wins_a_round_when_stronger(monkeypatch):
    monkeypatch.setattr(isl, "attacker_strength", lambda **k: 60)
    monkeypatch.setattr(isl, "defender_strength", lambda **k: 50)
    assert isl.round_result(ships=1, nobles=1, forts=1, cannons=3) == "attacker"


def test_a_round_is_lost_when_the_defender_is_stronger(monkeypatch):
    monkeypatch.setattr(isl, "attacker_strength", lambda **k: 40)
    monkeypatch.setattr(isl, "defender_strength", lambda **k: 50)
    assert isl.round_result(ships=1, nobles=1, forts=1, cannons=3) == "defender"


def test_the_fight_is_won_when_the_island_runs_out_of_forts(monkeypatch):
    monkeypatch.setattr(isl, "round_result", lambda **k: "attacker")
    out = isl.fight(attacker_soldiers=1000, ships=5, nobles=10, forts=2, cannons=3)
    assert out.winner == "attacker"
    assert out.forts_left == 0


def test_the_fight_is_lost_when_the_attacker_runs_out_of_soldiers(monkeypatch):
    monkeypatch.setattr(isl, "round_result", lambda **k: "defender")
    out = isl.fight(attacker_soldiers=3, ships=5, nobles=10, forts=5, cannons=3)
    assert out.winner == "defender"
    assert out.attacker_soldiers_left == 0


def test_a_winning_round_destroys_q_forts_and_a_losing_one_costs_q_soldiers(monkeypatch):
    # Script the rounds: one win, one loss, then the attacker keeps winning until the forts run out.
    results = ["attacker", "defender"]
    monkeypatch.setattr(isl, "round_result", lambda **k: results.pop(0) if results else "attacker")
    # 500 attacker soldiers against 10 forts (100 defence): below the 300 floor, so q = 1.
    out = isl.fight(attacker_soldiers=500, ships=5, nobles=10, forts=10, cannons=3)
    assert out.winner == "attacker"
    assert out.forts_left == 0
    # Round 1 (win): 10 -> 9 forts. Round 2 (loss): 500 -> 499 soldiers. Rounds 3-11: nine more wins, 9 -> 0 forts.
    assert out.rounds == 11
    assert out.attacker_soldiers_left == 499


def test_an_island_that_cannot_be_attacked_is_refused():
    with pytest.raises(ValueError):
        isl.fight(attacker_soldiers=500, ships=5, nobles=10, forts=0, cannons=0)

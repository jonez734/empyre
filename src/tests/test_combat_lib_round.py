"""The combat round rule (combat/lib.py): rounds between an attacking and a defending force, with no knowledge of where they live.

A Force carries soldiers, training and land, and a `kind` of "player" or "island". The rule only decides the outcome;
the caller applies it. These tests fix the round rule and the outcome so mainland, island and sea combat can share it.
"""

from empyre.combat import lib


def _force(soldiers, training=0, land=0, kind="player", moniker="x"):
    return lib.Force(moniker=moniker, kind=kind, soldiers=soldiers, training=training, land=land)


def test_a_round_is_won_by_the_side_with_the_higher_total(monkeypatch):
    # The round makes four draws: attacker share, attacker bonus, defender share, defender bonus.
    # Attacker's draws are high, defender's are low, so the attacker totals more.
    rolls = iter([0.9, 0.9, 0.1, 0.1])
    monkeypatch.setattr(lib, "fraction_of_one", lambda: next(rolls))
    assert lib.round_winner(_force(100), _force(100), wz=10, ed=10) == "attacker"


def test_a_round_is_won_by_the_defender_when_their_total_is_higher(monkeypatch):
    rolls = iter([0.1, 0.1, 0.9, 0.9])
    monkeypatch.setattr(lib, "fraction_of_one", lambda: next(rolls))
    assert lib.round_winner(_force(100), _force(100), wz=10, ed=10) == "defender"


def test_the_outcome_names_the_winner_and_the_remaining_soldiers():
    result = lib.Outcome(winner="attacker", attacker_left=7, defender_left=0, land_taken=5)
    assert result.winner == "attacker"
    assert result.defender_left == 0
    assert result.land_taken == 5


def test_no_soldiers_means_the_side_loses():
    assert lib.outcome_when_out(_force(0), _force(5)) == "defender"
    assert lib.outcome_when_out(_force(5), _force(0)) == "attacker"


def test_land_is_taken_when_the_attacker_beats_a_random_floor(monkeypatch):
    # Mirrors attackarmy: the attacker conquers when their soldiers exceed fraction(defender land + 1).
    monkeypatch.setattr(lib, "fraction", lambda n: 0)
    assert lib.land_taken(_force(10), _force(0, land=4)) == 4
    assert lib.land_taken(_force(0), _force(0, land=4)) == 0


def test_the_core_round_matches_attackarmy_for_the_same_rolls(monkeypatch):
    """Parity: with the same four draws, the rule picks the same winner as attackarmy's inline rule."""
    for rolls in ([0.9, 0.2, 0.1, 0.4], [0.1, 0.8, 0.9, 0.7], [0.5, 0.5, 0.5, 0.5]):
        it = iter(rolls)
        monkeypatch.setattr(lib, "fraction_of_one", lambda it=it: next(it))
        attacker, defender = _force(80, training=2), _force(60, training=1)
        wz, ed = int(80 * 0.08), int(60 * 0.08)
        expected = (rolls[0] * wz + rolls[1] * (300 + 2 * 5)) > (rolls[2] * ed + rolls[3] * (300 + 1 * 5))
        it2 = iter(rolls)
        monkeypatch.setattr(lib, "fraction_of_one", lambda it2=it2: next(it2))
        got = lib.round_winner(attacker, defender) == "attacker"
        assert got == expected, rolls

"""Plumbing for multi-player combat: a side can be several forces, a round picks a target, and a side is out when none of
its forces can fight. A one-against-one battle must behave exactly as it does today.
"""

from empyre.combat import lib


def _f(moniker, soldiers, training=0, land=0, kind="player"):
    return lib.Force(moniker=moniker, kind=kind, soldiers=soldiers, training=training, land=land)


def test_a_side_totals_its_soldiers_across_its_forces():
    side = lib.Side([_f("a", 30), _f("b", 20)])
    assert side.soldiers == 50


def test_a_side_with_no_forces_is_empty_and_out():
    side = lib.Side([])
    assert side.soldiers == 0
    assert side.is_out()


def test_a_side_is_out_only_when_every_force_is_out():
    assert lib.Side([_f("a", 0), _f("b", 5)]).is_out() is False
    assert lib.Side([_f("a", 0), _f("b", 0)]).is_out() is True


def test_the_defender_chosen_is_the_first_force_still_standing():
    side = lib.Side([_f("a", 0), _f("b", 5), _f("c", 9)])
    assert side.target().moniker == "b"


def test_no_target_when_the_side_is_out():
    assert lib.Side([_f("a", 0)]).target() is None


def test_one_against_one_matches_round_winner():
    attacker, defender = _f("x", 80, training=2), _f("y", 60, training=1)
    draws = [0.4, 0.7, 0.2, 0.9]
    it1 = iter(draws)
    direct = lib.round_winner(attacker, defender, draw=lambda: next(it1))
    it2 = iter(draws)
    winner, target = lib.round_between_sides(lib.Side([attacker]), lib.Side([defender]), draw=lambda: next(it2))
    assert winner == direct
    assert target.moniker == "y"


def test_a_round_against_several_defenders_hits_the_first_standing_one():
    attacker = _f("x", 100)
    sides = lib.Side([attacker])
    defenders = lib.Side([_f("y", 0), _f("z", 50)])
    seen = {}

    def fake_round(a, d, draw=None):
        seen["target"] = d.moniker
        return "attacker"

    lib.round_between_sides(sides, defenders, draw=None, round_fn=fake_round)
    assert seen["target"] == "z"


def test_the_battle_ends_when_one_side_is_out():
    assert lib.battle_over(lib.Side([_f("a", 0)]), lib.Side([_f("b", 4)])) is True
    assert lib.battle_over(lib.Side([_f("a", 3)]), lib.Side([_f("b", 4)])) is False


def test_a_battle_takes_at_most_two_sides():
    import pytest

    with pytest.raises(ValueError):
        lib.Battle([lib.Side([_f("a", 5)]), lib.Side([_f("b", 5)]), lib.Side([_f("c", 5)])])


def test_a_battle_with_two_sides_is_allowed():
    battle = lib.Battle([lib.Side([_f("a", 5)]), lib.Side([_f("b", 5)])])
    assert len(battle.sides) == 2


def test_a_battle_needs_two_sides():
    import pytest

    with pytest.raises(ValueError):
        lib.Battle([lib.Side([_f("a", 5)])])


def test_a_side_may_hold_several_forces_within_a_two_party_battle():
    battle = lib.Battle([lib.Side([_f("a", 5), _f("a2", 5)]), lib.Side([_f("b", 5)])])
    assert battle.sides[0].soldiers == 10

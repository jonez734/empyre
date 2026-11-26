from unittest.mock import patch, MagicMock

import pytest

from empyre.combat.attackpalace import main
from .helpers import resource_stub


@pytest.fixture
def player():
    p = MagicMock()
    p.moniker = "attacker"
    p.soldiers = 100
    p.palaces = 1
    p.getresource.return_value = resource_stub("soldiers", emoji="")
    return p


@pytest.fixture
def otherplayer():
    op = MagicMock()
    op.moniker = "defender"
    op.soldiers = 80
    op.palaces = 2
    op.nobles = 3
    op.getresource.return_value = resource_stub("soldiers", emoji="")
    return op


class TestAttackPalace:
    def test_returns_true_when_opponent_has_no_palaces(self, test_args, player, otherplayer):
        otherplayer.palaces = 0
        with patch("empyre.combat.attackpalace.io.echo") as mock_echo:
            result = main(test_args, player=player, otherplayer=otherplayer)
        assert result is True
        echo_calls = [str(c) for c in mock_echo.call_args_list]
        assert any("no palaces" in c.lower() for c in echo_calls)

    def test_returns_true_when_player_has_no_soldiers(self, test_args, player, otherplayer):
        player.soldiers = 0
        with patch("empyre.combat.attackpalace.io.echo") as mock_echo:
            result = main(test_args, player=player, otherplayer=otherplayer)
        assert result is True
        echo_calls = [str(c) for c in mock_echo.call_args_list]
        assert any("no soldiers" in c.lower() for c in echo_calls)

    def test_guards_thwart_attack_on_failure(self, test_args, player, otherplayer):
        player.soldiers = 30
        otherplayer.soldiers = 10

        with patch("empyre.combat.attackpalace.io.echo") as mock_echo:
            # Guards thwart when r1*30 < r2*10*3; 1.0 and 1.0 sits on the boundary (30 < 30 is false).
            with patch(
                "empyre.combat.attackpalace.random.random",
                side_effect=[0.5, 1.0],
            ):
                with patch("empyre.combat.attackpalace.random.randint", return_value=2):
                    result = main(test_args, player=player, otherplayer=otherplayer)

        assert result is True
        echo_calls = [str(c) for c in mock_echo.call_args_list]
        assert any("guards" in c.lower() for c in echo_calls)
        assert player.soldiers == 28

    def test_success_destroys_palace_and_resets_soldiers(self, test_args, player, otherplayer):
        player.soldiers = 100
        otherplayer.soldiers = 50
        otherplayer.palaces = 2
        otherplayer.nobles = 3
        initial_nobles = otherplayer.nobles

        with patch("empyre.combat.attackpalace.io.echo"):
            with patch(
                "empyre.combat.attackpalace.random.random",
                # Success when r1*ps >= r2*os*3: 0.99*100 >= 0.01*os*3 holds for these soldier counts.
                side_effect=[0.99, 0.01],
            ):
                with patch("empyre.combat.attackpalace.random.randint", return_value=5):
                    result = main(test_args, player=player, otherplayer=otherplayer)

        assert result is True
        assert otherplayer.palaces == 1
        assert otherplayer.nobles == initial_nobles + 1

    def test_success_resets_soldiers_to_nobles_times_20(self, test_args, player, otherplayer):
        player.soldiers = 100
        otherplayer.soldiers = 500
        otherplayer.palaces = 1
        otherplayer.nobles = 5

        with patch("empyre.combat.attackpalace.io.echo"):
            with patch(
                "empyre.combat.attackpalace.random.random",
                # Success when r1*ps >= r2*os*3: 0.99*100 >= 0.01*os*3 holds for these soldier counts.
                side_effect=[0.99, 0.01],
            ):
                with patch("empyre.combat.attackpalace.random.randint", return_value=5):
                    result = main(test_args, player=player, otherplayer=otherplayer)

        assert result is True
        # A won palace adds a noble first, then the defender's soldiers reset to nobles*20 (5+1)*20.
        assert otherplayer.soldiers == 6 * 20

    def test_success_leaves_attacker_soldiers_unchanged(self, test_args, player, otherplayer):
        player.soldiers = 100
        otherplayer.soldiers = 50
        otherplayer.palaces = 1
        otherplayer.nobles = 1

        with patch("empyre.combat.attackpalace.io.echo"):
            with patch(
                "empyre.combat.attackpalace.random.random",
                # Success when r1*ps >= r2*os*3: 0.99*100 >= 0.01*os*3 holds for these soldier counts.
                side_effect=[0.99, 0.01],
            ):
                with patch("empyre.combat.attackpalace.random.randint", return_value=50):
                    result = main(test_args, player=player, otherplayer=otherplayer)

        assert result is True
        # The palace success resets only the defender (see the BASIC source comment); the attacker keeps soldiers.
        assert player.soldiers == 100
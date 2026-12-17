"""The shared resource selector builds real Listbox items with caller context."""

import argparse
from types import SimpleNamespace
from unittest.mock import patch

from bbsengine6.listbox import ListboxResult

from empyre import lib as empyre_lib
from empyre import player as player_module


def _capture_listbox(monkeypatch, selected="grain"):
    seen = {}
    seen["styles"] = []
    monkeypatch.setattr(empyre_lib.io, "echo", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        empyre_lib.io,
        "setvar",
        lambda name, value: seen["styles"].append((name, value)),
    )
    monkeypatch.setattr(
        empyre_lib.bottombar,
        "register_bottombar_fragment",
        lambda fragment: seen.__setitem__("fragment", fragment),
    )
    monkeypatch.setattr(
        empyre_lib.bottombar,
        "unregister_bottombar_fragment",
        lambda fragment: seen.__setitem__("unregistered", fragment),
    )
    monkeypatch.setattr(empyre_lib.bottombar, "repaint", lambda: True)

    def run(listbox, prompt):
        seen["listbox"] = listbox
        seen["prompt"] = prompt
        item = next(item for item in listbox.items if item.pk == selected)
        for visible_item in listbox.items:
            listbox._display_item(visible_item, highlighted=visible_item is item)
        return ListboxResult("selected", item)

    monkeypatch.setattr(empyre_lib.listbox.Listbox, "run", run)
    return seen


def test_ship_selector_contains_available_shippable_resources(monkeypatch):
    resources = {
        "grain": {"ship": "cargo", "value": 12, "singular": "bushel", "plural": "bushels"},
        "serfs": {"ship": "passenger", "value": 0, "singular": "serf", "plural": "serfs"},
        "coins": {"ship": None, "value": 50, "singular": "coin", "plural": "coins"},
    }
    player = SimpleNamespace(grain=12, serfs=0, coins=50)
    ship = SimpleNamespace(manifest={"grain": {"value": 3}})
    seen = _capture_listbox(monkeypatch)

    result = empyre_lib.selectresource(
        argparse.Namespace(debug=False),
        "select load resource",
        resources,
        kind="ship",
        player=player,
        ship=ship,
    )

    lb = seen["listbox"]
    assert seen["prompt"] == "select load resource: "
    assert [item.pk for item in lb.items] == ["grain", "serfs"]
    assert lb.items[0].disabled is False
    assert lb.items[0].data == {"resource": resources["grain"]}
    assert lb.items[0].label.endswith("  12/   3")
    assert lb.items[1].disabled is True
    assert ("cic", "{listbox.item.disabled}") in seen["styles"]
    assert seen["fragment"].render() == "F: shippable only"
    assert seen["unregistered"] is seen["fragment"]
    assert result.status == "selected"
    assert result.item.pk == "grain"


def test_generic_resource_editor_includes_nonshippable_and_zero_resources(monkeypatch):
    resources = {
        "coins": {"ship": None, "value": 50, "singular": "coin", "plural": "coins"},
        "grain": {"ship": "cargo", "value": 0, "singular": "bushel", "plural": "bushels"},
    }
    player = SimpleNamespace(coins=50, grain=0)
    seen = _capture_listbox(monkeypatch, selected="coins")

    result = empyre_lib.selectresource(
        argparse.Namespace(debug=False),
        "select player resource",
        resources,
        player=player,
    )

    lb = seen["listbox"]
    assert [item.pk for item in lb.items] == ["coins", "grain"]
    assert all(item.disabled is False for item in lb.items)
    assert result.item.data["resource"] is resources["coins"]


def test_f_toggles_ship_filter_and_restores_shippable_only_rows(monkeypatch):
    resources = {
        "grain": {"ship": "cargo", "value": 12, "singular": "bushel", "plural": "bushels"},
        "coins": {"ship": None, "value": 50, "singular": "coin", "plural": "coins"},
    }
    player = SimpleNamespace(grain=12, coins=50)
    ship = SimpleNamespace(manifest={})
    seen = _capture_listbox(monkeypatch)

    def run(listbox, prompt):
        assert [item.pk for item in listbox.items] == ["grain"]
        assert "shippable only" in listbox.title
        assert seen["fragment"].render() == "F: shippable only"

        result = listbox.custom_keys["F"]()
        assert result.status == "redraw"
        assert [item.pk for item in listbox.items] == ["grain", "coins"]
        assert listbox.items[1].disabled is True
        assert "all resources" in listbox.title
        assert seen["fragment"].render() == "F: all resources"

        result = listbox.custom_keys["f"]()
        assert result.status == "redraw"
        assert [item.pk for item in listbox.items] == ["grain"]
        assert "shippable only" in listbox.title
        assert seen["fragment"].render() == "F: shippable only"
        return ListboxResult("selected", listbox.items[0])

    monkeypatch.setattr(empyre_lib.listbox.Listbox, "run", run)
    result = empyre_lib.selectresource(
        argparse.Namespace(debug=False),
        "select load resource",
        resources,
        kind="ship",
        player=player,
        ship=ship,
    )

    assert result.status == "selected"
    assert result.item.pk == "grain"
    assert seen["unregistered"] is seen["fragment"]


def test_player_editor_passes_its_player_to_the_shared_selector():
    player = SimpleNamespace(
        args=argparse.Namespace(debug=False),
        moniker="test_player",
        resources={},
    )
    cancelled = ListboxResult("cancelled")
    with patch.object(player_module.libempyre, "setbottombar"), \
            patch.object(player_module.libempyre, "selectresource", return_value=cancelled) as select:
        player_module.Player.edit(player)

    assert select.call_args.kwargs["player"] is player

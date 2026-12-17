import argparse
import copy
from datetime import datetime
from typing import Any, Optional

import dateutil.tz
from bbsengine6 import bank, database, io, member, util
from bbsengine6.database import _table_identifier
from bbsengine6.io.completemoniker import completemoniker
from bbsengine6.listbox import ListboxItem, ListboxResult
from bbsengine6.listboxcursor import ListboxCursor
from bbsengine6.menu_next import MenuOption, read_menu
from psycopg import sql

from .. import lib as libempyre

MAXSHIPYARDS: int = 10
SHIPSPERSHIPYARD: int = 10


def excess_ships(ships: int, shipyards: int) -> int:
    """Ships over the shipyard cap, which must be decommissioned. The cap is SHIPSPERSHIPYARD per shipyard."""
    cap = max(shipyards, 0) * SHIPSPERSHIPYARD
    return max(ships - cap, 0)


def can_build_ship(ships: int, shipyards: int) -> bool:
    """A new ship needs a shipyard, and must keep the fleet within the cap: ships + 1 <= shipyards * SHIPSPERSHIPYARD."""
    if shipyards <= 0:
        return False
    return ships + 1 <= shipyards * SHIPSPERSHIPYARD


def ships_to_retire(ships: list, excess: int) -> list:
    """The monikers to decommission to clear ``excess`` ships. The newest ships go first (largest datecreated).

    Each item is a dict with ``moniker`` and ``datecreated``. Never returns more ships than exist.
    """
    if excess <= 0:
        return []
    newest_first = sorted(ships, key=lambda s: s["datecreated"], reverse=True)
    return [s["moniker"] for s in newest_first[:excess]]

ATTRIBUTES: dict = {
    "moniker": {"default": None},
    "navigator": {"default": False},
    "membermoniker": {"default": None},
    "datedocked": {"default": None, "type": datetime},
    "datecreated": {"default": None, "type": datetime},
    "status": {"default": None},
    "manifest": {"default": {}},
    "kind": {"default": "cargo"},
    "location": {"default": "mainland"},
    "playermoniker": {"default": None},
    "createdbymoniker": {"default": None},
    "dateupdated": {"default": None, "type": datetime},
    "updatedbymoniker": {"default": None},
}


class Ship:
    datedocked: Optional[datetime] = None
    datecreated: Optional[datetime] = None

    def __init__(self, args: argparse.Namespace, **kwargs: Any) -> None:
        self.args: argparse.Namespace = args
        self.player: Any = kwargs.get("player", None)
        self.pool: Any = kwargs.get("pool", None)

        self.attributes = copy.copy(ATTRIBUTES)
        for name, data in self.attributes.items():
            setattr(self, name, data["default"])
            self.attributes[name]["value"] = data["default"]

    def save(
        self, commit: bool = True, moniker: Optional[str] = None, conn: Any = None
    ) -> bool:
        io.echo(f"saving ship {self.moniker}", level="debug")
        if self.pool is None and conn is None:
            io.echo("pool is None", level="error")
            return False
        ship = {}
        for f in (
            "moniker",
            "kind",
            "manifest",
            "navigator",
            "location",
            "status",
            "datedocked",
            "playermoniker",
        ):
            ship[f] = getattr(self, f)
        pk = ship["moniker"]
        if moniker is not None:
            if moniker != ship["moniker"]:
                ship["moniker"] = moniker

        def _do_save(c):
            return database.update(
                self.args,
                "empyre.__ship",
                pk,
                ship,
                primarykey="moniker",
                updatepk=True,
                conn=c,
                commit=commit,
            )

        if conn is not None:
            saved = _do_save(conn)
        else:
            with database.connect(self.args, pool=self.pool) as c:
                saved = _do_save(c)
        if saved is False:
            return False
        if moniker is not None:
            self.moniker = moniker
            self.attributes["moniker"]["value"] = moniker
        return True

    def adjust(self) -> bool:
        # Nothing to sync: the ship count is read from empyre.__ship when it is needed (see count()).
        return True


def load(args: argparse.Namespace, moniker: str, **kwargs) -> Optional[Any]:

    def _work(conn: Any) -> Optional[Any]:
        with database.cursor(conn) as cur:
            query = sql.SQL("select * from {} where moniker=%s").format(
                _table_identifier("empyre.ship")
            )
            dat = (moniker,)
            cur.execute(query, dat)
            if cur.rowcount == 0:
                io.echo(f"empyre.ship.load.200: {moniker=} not found", level="info")
                return None
            rec = cur.fetchone()
            ship = Ship(args, **kwargs)
            for f in (
                "moniker",
                "kind",
                "manifest",
                "navigator",
                "location",
                "status",
                "datedocked",
                "datedockedlocal",
                "playermoniker",
            ):
                setattr(ship, f, rec.get(f))
            for f in ship.attributes:
                if f in rec:
                    v = rec[f]
                    if isinstance(v, datetime) and v is not None:
                        v = v.isoformat()
                    ship.attributes[f]["value"] = v
            return ship

    conn = kwargs.get("conn")
    if conn is None:
        pool = kwargs.get("pool", None)
        if pool is None:
            io.echo(f"empyre.ship.load.100: {pool=}", level="error")
            return None
        with database.connect(args, pool=pool) as conn:
            return _work(conn)
    return _work(conn)


def build(args: argparse.Namespace, **kwargs: Any) -> Any:
    io.echo(f"empyre.ship.lib.build.100: {kwargs=}", level="debug")
    player = kwargs.get("player", None)
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False

    pool = kwargs.get("pool", None)

    if not can_build_ship(count(args, player.moniker, pool=pool), player.shipyards):
        io.echo("You need to build a shipyard before you can build a ship.")
        shipyardres = player.getresource("shipyards")
        libempyre.trade(args, player, "shipyards", **shipyardres)
        player.adjust()
        player.save()

    ship = Ship(args, player=player, pool=pool)
    _ship = _edit(args, "build", ship, **kwargs)
    if _ship == ship:
        io.echo("no changes")
    else:
        io.echo("changes made")

    if (
        io.inputboolean(
            "{promptcolor}build ship? {optioncolor}[Yn]{promptcolor}: {inputcolor}",
            "Y",
            **kwargs,
        )
        is True
    ):
        s = {}
        s["moniker"] = ship.moniker
        s["playermoniker"] = player.moniker
        for k in ("manifest", "location", "status", "kind", "navigator"):
            s[k] = getattr(ship, k)
        s["datecreated"] = datetime.now(dateutil.tz.tzlocal())
        s["createdbymoniker"] = member.getcurrentmoniker(args, **kwargs)
        s["datedocked"] = datetime.now(dateutil.tz.tzlocal())
        res = database.insert(
            args,
            "empyre.__ship",
            s,
            mogrify=True,
            primarykey="moniker",
            pool=pool,
            **kwargs,
        )
        if res is False:
            io.echo("failed to insert ship", level="error")
            return None
        ship.adjust()
        return s
    return True


def _edit(args: argparse.Namespace, mode: str, ship: Ship, **kwargs: Any) -> Ship:
    player = kwargs.get("player", None)
    io.echo(f"empyre.ship.lib._edit.100: {kwargs=}", level="debug")
    _ship = Ship(args, player=player)
    _ship.moniker = ship.moniker
    _ship.kind = ship.kind
    _ship.manifest = ship.manifest.copy()
    _ship.navigator = ship.navigator
    _ship.location = ship.location
    _ship.status = ship.status
    _ship.playermoniker = ship.playermoniker

    done = False
    while not done:
        io.echo(
            f"{{optioncolor}}[N]{{labelcolor}}ame: {{valuecolor}}{ship.moniker}", end=""
        )
        if _ship.moniker != ship.moniker:
            io.echo(
                f" {{labelcolor}}(was: {{valuecolor}}{_ship.moniker}{{labelcolor}})"
            )
        else:
            io.echo()

        owner = ship.playermoniker if ship.playermoniker else "(none)"
        io.echo(
            f"{{optioncolor}}[O]{{labelcolor}}wner: {{valuecolor}}{owner}",
            end="",
        )
        if _ship.playermoniker != ship.playermoniker:
            was_owner = _ship.playermoniker if _ship.playermoniker else "(none)"
            io.echo(f" {{labelcolor}}(was: {{valuecolor}}{was_owner}{{labelcolor}})")
        else:
            io.echo()

        io.echo(
            f"{{optioncolor}}[A]{{labelcolor}} Navigator: {{valuecolor}}{ship.navigator}",
            end="",
        )
        if _ship.navigator != ship.navigator:
            io.echo(
                f" {{labelcolor}}(was: {{valuecolor}}{_ship.navigator}{{labelcolor}})"
            )
        else:
            io.echo()

        def name_key():
            # The lookup connection serves completion only, for the length of this prompt.
            with database.connect(args, pool=kwargs.get("pool")) as lookup:
                moniker = inputshipname(
                    args,
                    "ship's moniker:",
                    ship.moniker,
                    completer=shipnamecompleter(args, conn=lookup, player=player),
                    verify=_prompt_verify_ship_name_not_found,
                    **kwargs,
                )
            if is_blank_name(moniker):
                io.echo("aborted")
                return
            ship.moniker = moniker
            if ship.status == "build":
                ship.status = "docked"

        def navigator_key():
            io.echo("Navigator")
            nav = player.getresource("navigators")
            if nav is None:
                io.echo("'navigator' is not a valid resource.", level="error")
                return
            if player.coins < nav["price"]:
                nav_fmt = {
                    k: v for k, v in nav.items() if k not in ("singular", "plural")
                }
                io.echo(
                    f"You need {util.pluralize(nav['price'], 'coin', 'coins', **nav_fmt)} to purchase a navigator"
                )
            else:
                # Pay through the bank, so the debit survives the next load (sync_player_coins reads the bank).
                bank_service = bank.BankService(args)
                price = nav["price"]
                bank_result = bank_service.remove_funds(
                    player.moniker,
                    price,
                    transaction_type="purchase",
                    description="Bought navigator",
                )
                if not bank_result.get("success", False):
                    io.echo(f"Bank transaction failed: {bank_result.get('message', 'unknown error')}", level="error")
                    return
                player.coins = bank_service.get_balance(player.moniker)
                ship.navigator = True

        def kind_key():
            io.echo("Kind")
            k = io.inputchoice("[C]argo [P]assenger [M]ilitary", "CPM", "C", **kwargs)
            if k == "C":
                io.echo("cargo")
                ship.kind = "cargo"
            elif k == "P":
                io.echo("passenger")
                ship.kind = "passenger"
            elif k == "M":
                io.echo("military carrier")
                ship.kind = "carrier"

        def quit_edit(_state=None):
            io.echo("Quit")

        options = ship_edit_options(
            {"N": name_key, "A": navigator_key, "K": kind_key}, quit_action=quit_edit
        )
        # The prompt lists the keys the loop accepts, built from the same options, so it cannot drift.
        keys = "".join(o.letter for o in options if o.letter != "X")
        choice = read_menu(
            f"{{promptcolor}}{mode} ship [{{optioncolor}}(X){keys}{{promptcolor}}]: {{inputcolor}}",
            options,
            state=player,
            mode="key",
            default="X",
            reader=io.inputchoice,
        )
        if choice.key == "X":
            done = True
    return ship


def ship_edit_options(actions: dict, quit_action=None):
    """The ship edit loop as menu_next options. N renames, A buys a navigator, K sets the kind.

    ``actions`` maps each key to its zero-argument action. X is the exit, with Q as its alias.
    """
    return [
        MenuOption(letter="N", label="Name", action=lambda _s: actions["N"]()),
        MenuOption(letter="A", label="Navigator", action=lambda _s: actions["A"]()),
        MenuOption(letter="K", label="Kind", action=lambda _s: actions["K"]()),
        MenuOption(
            letter="X",
            label="Quit",
            aliases=("Q",),
            action=quit_action or (lambda _s: None),
        ),
    ]


def shipnamecompleter(args: argparse.Namespace, conn: Any, player: Any) -> completemoniker:
    """Tab completion of this player's ship names, for the ship name prompt.

    ``conn`` is an open connection held by the caller for the duration of the prompt, as the console does for its
    moniker prompts. Only ships owned by ``player`` are offered.
    """
    return completemoniker(conn, "empyre.ship", ["moniker"], where=("playermoniker", player.moniker))


def _generateuniqueshipname(args: argparse.Namespace, **kwargs: Any) -> str:
    pool = kwargs.get("pool")
    conn = kwargs.get("conn")

    def _work(c: Any) -> str:
        n = 1
        while True:
            name = f"Unknown Ship {n}"
            with database.cursor(c) as cur:
                query = sql.SQL("select 1 from {} where moniker=%s").format(
                    _table_identifier("empyre.ship")
                )
                cur.execute(query, (name,))
                if cur.rowcount == 0:
                    return name
                n += 1

    if conn is None:
        with database.connect(args, pool=pool) as conn:
            return _work(conn)
    return _work(conn)


def _verifyshipname(args: argparse.Namespace, moniker: str, **kwargs: Any) -> bool:
    io.echo(f"_verifyshipname.100: {kwargs=}", level="debug")

    def _work(conn: Any) -> bool:
        with database.cursor(conn) as cur:
            query = sql.SQL("select 1 from {} where moniker=%s").format(
                _table_identifier("empyre.ship")
            )
            dat = (moniker,)
            cur.execute(query, dat)
            io.echo(
                f"verifyShipNameFound.100: {database.mogrifysql(cur, query.as_string(conn), dat)=}",
                level="debug",
            )
            if cur.rowcount == 0:
                return False
            return True

    conn = kwargs.get("conn")
    if conn is None:
        pool = kwargs.get("pool")
        if pool is None:
            io.echo(f"empyre.ship.lib.verify.100: {pool=}", level="error")
            return False
        with database.connect(args, pool=pool) as conn:
            return _work(conn)
    return _work(conn)


def verifyShipNameFound(args: argparse.Namespace, moniker: str, **kwargs: Any) -> bool:
    if _verifyshipname(args, moniker, **kwargs) is True:
        return False
    return True


def is_blank_name(moniker: Any) -> bool:
    """True when a ship name prompt was aborted: no answer (None), an empty Enter, or only spaces.

    inputstring returns "" for an empty Enter, not None, so both are checked here. Rename and commissioning share this.
    """
    return moniker is None or str(moniker).strip() == ""


def verifyShipNameNotFound(
    args: argparse.Namespace, moniker: str, **kwargs: Any
) -> bool:
    if _verifyshipname(args, moniker, **kwargs) is False:
        return True
    return False


def _prompt_verify_ship_name_not_found(moniker: str, **kwargs: Any) -> bool:
    # inputstring's handle_key_enter calls verify(buffer, args=..., **kw), so the
    # buffer is the first positional argument. Adapt that to verifyShipNameNotFound(args, moniker).
    args = kwargs.pop("args")
    return verifyShipNameNotFound(args, moniker, **kwargs)


def inputshipname(
    args: argparse.Namespace, prompt: str, currentmoniker: Optional[str] = "", **kwargs: Any
) -> str:
    current_name = "" if currentmoniker is None else str(currentmoniker)

    def verify_not_taken(value: str, **verify_kwargs: Any) -> bool:
        if value.strip().casefold() == current_name.strip().casefold():
            return True
        return _prompt_verify_ship_name_not_found(value, **verify_kwargs)

    verify = kwargs.pop("verify", verify_not_taken)
    moniker = io.inputstring(prompt, currentmoniker, verify=verify, args=args, **kwargs)
    if args.debug is True:
        io.echo(f"inputshipname.100: {moniker=}", level="debug")
    return moniker


def save_player_and_ship(args, player, ship, conn=None) -> bool:
    """Persist a player's resource changes and the ship manifest together when a caller connection is available."""
    if conn is None:
        player_saved = player.save()
        ship_saved = ship.save()
        return player_saved is not False and ship_saved is not False

    if player.save(commit=False, conn=conn) is False:
        database.rollback(args, conn=conn)
        return False
    if ship.save(commit=False, conn=conn) is False:
        database.rollback(args, conn=conn)
        return False
    return database.commit(args, conn=conn)


def selectship(args: argparse.Namespace, **kwargs: Any) -> Any:
    player = kwargs.get("player", None)
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False

    pool = kwargs.get("pool", None)
    if pool is None:
        io.echo(f"empyre.ship.lib.selectship.200: {pool=}", level="error")
        return False

    class EmpyreShipListbox(ListboxCursor):
        def __init__(self, args: argparse.Namespace, title: str, **kwargs: Any) -> None:
            self.player = kwargs.get("player", None)
            self.pool = kwargs.get("pool", None)
            custom_keys = {
                "KEY_INSERT": self._add_ship,
                "e": self._edit_ship,
                "KEY_DELETE": self._decomm_ship,
                "s": self._sail_ship,
                "l": self._load_ship,
            }
            super().__init__(args, title=title, custom_keys=custom_keys, **kwargs)

        def _add_ship(self) -> Optional[ListboxResult]:
            if self.player is None:
                io.echo("You do not exist! Go Away!", level="error")
                return ListboxResult("cancelled")

            totalships = count(self.args, self.player.moniker, pool=self.pool)
            maxships = self.player.shipyards * SHIPSPERSHIPYARD

            if totalships < maxships:
                create(self.args, player=self.player, pool=self.pool)
                return ListboxResult("added")
            else:
                io.echo(
                    f"You need more shipyards to build another ship. You have {maxships} capacity ({totalships} ships)."
                )
                return ListboxResult("cancelled")

        def _edit_ship(self) -> Optional[ListboxResult]:
            if self.currentitem is None:
                return ListboxResult("cancelled")
            ship = self.currentitem.data["ship"]
            _edit(self.args, "edit", ship, player=self.player, pool=self.pool)
            ship.save()
            return ListboxResult("refresh")

        def _sail_ship(self) -> Optional[ListboxResult]:
            if self.currentitem is None:
                return ListboxResult("cancelled")
            ship = self.currentitem.data["ship"]
            if ship.status == "decommissioned":
                io.echo("That ship is decommissioned.")
                return ListboxResult("cancelled")
            runmodule(self.args, "sail", ship=ship, player=self.player, pool=self.pool)
            return ListboxResult("selected", self.currentitem)

        def _load_ship(self) -> Optional[ListboxResult]:
            if self.currentitem is None:
                return ListboxResult("cancelled")
            ship = self.currentitem.data["ship"]
            if ship.status == "decommissioned":
                io.echo("That ship is decommissioned.")
                return ListboxResult("cancelled")
            runmodule(self.args, "load", ship=ship, player=self.player, pool=self.pool)
            return ListboxResult("selected", self.currentitem)

        def _unload_ship(self) -> Optional[ListboxResult]:
            if self.currentitem is None:
                return ListboxResult("cancelled")
            ship = self.currentitem.data["ship"]
            if ship.status == "decommissioned":
                io.echo("That ship is decommissioned.")
                return ListboxResult("cancelled")
            if not ship.manifest:
                io.echo("That ship has nothing to unload.")
                return ListboxResult("cancelled")
            runmodule(
                self.args, "unload", ship=ship, player=self.player, pool=self.pool
            )
            return ListboxResult("selected", self.currentitem)

        def _decomm_ship(self) -> Optional[ListboxResult]:
            if self.currentitem is None:
                io.echo("{bell}")
                return ListboxResult("cancelled")
            ship = self.currentitem.data["ship"]
            if ship.status == "decommissioned":
                io.echo("That ship is already decommissioned.")
                return ListboxResult("cancelled")
            ship.status = "decommissioned"
            ship.save()
            self.currentitem.disabled = True
            io.echo(f"Ship {ship.moniker} has been decommissioned.")
            return ListboxResult("refresh")

    class EmpyreShipListboxItem(ListboxItem):
        pool: Any = None

        def __init__(self, rec: dict, width: int) -> None:
            super().__init__()
            pool = EmpyreShipListboxItem.pool
            self.ship = load(args, rec["moniker"], pool=pool)

            left = f"{self.ship.moniker}"
            datedocked = util.datestamp(
                self.ship.datedockedlocal, format="%m/%d @ %I%M%P"
            )
            right = f"{self.ship.location} {datedocked}"
            rightlen = len(right)
            self.content = f"{left.ljust(width - rightlen - 10)}{right}"
            self.pk = self.ship.moniker
            self.data = {"ship": self.ship, "rec": rec}
            self.width = width
            self.disabled = self.ship.status == "decommissioned"

        def help(self) -> None:
            io.echo(
                "ENT: Select | INS: Add | E: Edit | DEL: Decommission | S: Sail | L: Load | U: Unload"
            )
            return

    def _set_bottombar(totalships: int) -> None:
        maxships = player.shipyards * SHIPSPERSHIPYARD
        if totalships < maxships:
            libempyre.setbottombar(
                args,
                f"select ship | ENT: Select | INS: Add | E: Edit | DEL: Decom | S: Sail | L: Load | capacity: {totalships}/{maxships}",
                player=player,
            )
        else:
            libempyre.setbottombar(
                args,
                f"select ship | ENT: Select | INS: Add | E: Edit | DEL: Decom | S: Sail | L: Load | capacity: {totalships}/{maxships} (need shipyard)",
                player=player,
            )

    location = kwargs.get("location", "mainland")
    query = sql.SQL("select * from {} where playermoniker=%s and location=%s").format(
        _table_identifier("empyre.ship")
    )
    dat = (player.moniker, location)

    def _run(conn):
        with database.cursor(conn) as cur:
            cur.execute(query, dat)
            totalships = count(args, player.moniker, conn=conn)
            EmpyreShipListboxItem.pool = pool
            lb = EmpyreShipListbox(
                args,
                "select ship",
                totalitems=totalships,
                itemclass=EmpyreShipListboxItem,
                cur=cur,
                **kwargs,
            )
            _set_bottombar(totalships)

            while True:
                op = lb.run("select ship: ")
                if op.status == "selected" and op.item:
                    libempyre.setbottombar(args, "dock", player=player)
                    return op.item.data["ship"]
                if op.status == "cancelled":
                    libempyre.setbottombar(args, "dock", player=player)
                    return None
                if op.status in ("added", "refresh"):
                    cur.execute(query, dat)
                    lb._totalitems = count(args, player.moniker, conn=conn)
                    lb._curpage = 0
                    lb._cursor_position = 0
                    _set_bottombar(lb._totalitems)
                    continue

    conn = kwargs.get("conn", None)
    if conn is None:
        with database.connect(args, pool=pool) as conn:
            return _run(conn)
    return _run(conn)


def getship(args: argparse.Namespace, moniker: str, **kwargs: Any) -> Optional[Ship]:
    player = kwargs.get("player", None)
    if player is None:
        io.echo("You do not exist! Go Away!")
        return None

    pool = kwargs.get("pool", None)
    if pool is None:
        io.echo(f"getship.100: {pool=}", level="error")
        return None

    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            query = sql.SQL("select * from {} where moniker=%s").format(
                _table_identifier("empyre.ship")
            )
            dat = (moniker,)
            cur.execute(query, dat)
            if cur.rowcount == 0:
                return None
            ship = load(args, moniker, pool=pool)
            return ship


def runmodule(args: argparse.Namespace, modulename: str, **kwargs: Any) -> Any:
    return libempyre.runmodule(args, f"ship.{modulename}", **kwargs)


def count(
    args: argparse.Namespace, playermoniker: Optional[str] = None, **kwargs: Any
) -> int:
    def _work(conn: Any) -> int:
        with database.cursor(conn) as cur:
            # The fleet is the ships not decommissioned: a retired ship no longer counts toward the cap.
            query = sql.SQL(
                "select count(moniker) as cnt from {} where playermoniker=%s and status is distinct from 'decommissioned'"
            ).format(_table_identifier("empyre.ship"))
            dat = (playermoniker,)
            cur.execute(query, dat)
            row = cur.fetchone()
            if row is None:
                return 0
            return row["cnt"]

    conn = kwargs.get("conn")
    if conn is None:
        pool = kwargs.get("pool")
        if pool is None:
            io.echo(f"empyre.ship.count.100: {pool=}", level="error")
            return 0
        with database.connect(args, pool=pool) as conn:
            return _work(conn)
    return _work(conn)


def create(args: argparse.Namespace, **kwargs: Any) -> Optional[Ship]:
    pool = kwargs.get("pool", None)
    if pool is None:
        io.echo("empyre.ship.create.100: {pool=}", level="error")
        return None

    player = kwargs.get("player", None)
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return None

    if not can_build_ship(count(args, player.moniker, pool=pool), player.shipyards):
        io.echo("You need to build a shipyard before you can build a ship.")
        return None

    ship = Ship(args, player=player, pool=pool)
    ship.moniker = kwargs.get("moniker", _generateuniqueshipname(args, pool=pool))
    ship.playermoniker = player.moniker
    ship.kind = kwargs.get("kind", "cargo")
    ship.manifest = kwargs.get("manifest", {})
    ship.navigator = kwargs.get("navigator", False)
    ship.location = kwargs.get("location", "mainland")
    ship.status = kwargs.get("status", "build")
    ship.datedocked = datetime.now(dateutil.tz.tzlocal())
    ship.datecreated = datetime.now(dateutil.tz.tzlocal())

    s = {}
    s["moniker"] = ship.moniker
    s["playermoniker"] = player.moniker
    s["manifest"] = ship.manifest
    s["location"] = ship.location
    s["status"] = ship.status
    s["kind"] = ship.kind
    s["navigator"] = ship.navigator
    s["datecreated"] = datetime.now(dateutil.tz.tzlocal())
    s["createdbymoniker"] = member.getcurrentmoniker(args, **kwargs)
    s["datedocked"] = datetime.now(dateutil.tz.tzlocal())

    try:
        conn = kwargs.get("conn", None)
        if conn is None:
            with database.connect(args, pool=pool) as conn:
                database.insert(
                    args,
                    "empyre.__ship",
                    s,
                    mogrify=True,
                    primarykey="moniker",
                    conn=conn,
                )
        else:
            database.insert(
                args,
                "empyre.__ship",
                s,
                mogrify=True,
                primarykey="moniker",
                conn=conn,
                commit=False,
            )
    except Exception as e:
        io.echo(f"empyre.ship.create.200: exception {e}", level="error")
        raise

    ship.adjust()
    return ship


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    """The ship package adds no arguments of its own. Returns None, as the skeleton's buildargs does."""
    return None


def retire_excess(args: argparse.Namespace, playermoniker: str, shipyards: int, **kwargs: Any) -> int:
    """Decommission the player's ships over the shipyard cap. Returns how many were retired.

    Ships are never deleted: they are marked decommissioned, as the ship menu does. The newest ships go first.
    Without a pool or connection there is nothing to read, so nothing is retired.
    """
    pool = kwargs.get("pool")
    conn = kwargs.get("conn")
    if conn is None and pool is None:
        return 0

    def _work(c: Any) -> int:
        with database.cursor(c) as cur:
            cur.execute(
                sql.SQL(
                    "select moniker, datecreated from {} where playermoniker=%s and status is distinct from 'decommissioned'"
                ).format(_table_identifier("empyre.ship")),
                (playermoniker,),
            )
            live = [{"moniker": r["moniker"], "datecreated": r["datecreated"]} for r in cur.fetchall()]
            excess = excess_ships(len(live), shipyards)
            retire = ships_to_retire(live, excess)
            for moniker in retire:
                # Write to the base table: empyre.ship is a view, which is not updatable.
                cur.execute(
                    sql.SQL("update {} set status='decommissioned' where moniker=%s").format(
                        _table_identifier("empyre.__ship")
                    ),
                    (moniker,),
                )
            return len(retire)

    if conn is not None:
        return _work(conn)
    with database.connect(args, pool=pool) as c:
        return _work(c)


def fleet_at_sea(others_sailing: int) -> int:
    """Ships at sea for a voyage: the other sailing ships plus the one that has just arrived."""
    return max(others_sailing, 0) + 1


def sailing_count(args, playermoniker, exclude=None, **kwargs) -> int:
    """How many of ``playermoniker``'s ships are at sea (status sailing), not counting ``exclude``. 0 with no database."""
    pool = kwargs.get("pool")
    conn = kwargs.get("conn")
    if conn is None and pool is None:
        return 0

    def _work(c):
        with database.cursor(c) as cur:
            cur.execute(
                sql.SQL(
                    "select count(moniker) as cnt from {} where playermoniker=%s and status='sailing' and moniker is distinct from %s"
                ).format(_table_identifier("empyre.ship")),
                (playermoniker, exclude),
            )
            row = cur.fetchone()
            return int(row["cnt"]) if row else 0

    if conn is not None:
        return _work(conn)
    with database.connect(args, pool=pool) as c:
        return _work(c)

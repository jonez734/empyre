# @since 20250226
import argparse
import copy
import json
from datetime import date, datetime
from typing import Any, Optional

import dateutil.tz
from bbsengine6 import bottombar, database, io, member, util
from bbsengine6.io.completemoniker import completemoniker
from bbsengine6.listboxcursor import ListboxCursor
from bbsengine6.listbox import ListboxItem, ListboxResult

from .ship import lib as libship
from . import lib as libempyre
from .dice import fraction

TURNSPERDAY: int = 99
HORSESPERSTABLE: int = 50
SOLDIERSPERNOBLE: int = 20
SOLDIERS: int = 40
TAXRATE: int = 15
COINS: int = 250000
LAND: int = 5000
MAXLAND: int = 2500000
SERFS: int = 2000
GRAIN: int = 20000
MAXFOUNDRIES: int = 400
MAXMARKETS: int = 500
MAXMILLS: int = 500
MAXCOINS: int = 1000000
# Coins to tokens: EXCHANGE_RATIO = (tokens, coins). 2 tokens for every 1 coin.
EXCHANGE_RATIO: tuple = (2, 1)
# MAXSHIPYARDS:int = 10
# SHIPSPERSHIPYARD:int = 10

RESOURCES = {
    "coins": {
        "default": COINS,
        "price": 1,
        "singular": "coin",
        "plural": "coins",
        "emoji": ":moneybag:",
        "ship": None,
    },
    "serfs": {
        "default": SERFS + fraction(201),
        "singular": "serf",
        "plural": "serfs",
        "ship": "passenger",
        "emoji": ":person:",
    },  # sf x(19)
    "land": {
        "default": LAND,
        "singular": "acre",
        "plural": "acres",
        "determiner": "an",
        "ship": None,
        "emoji": ":farmer:",
    },  # la x(2)
    "grain": {
        "default": GRAIN,
        "singular": "bushel",
        "plural": "bushels",
        "emoji": ":crop:",
        "ship": "cargo",
        "price": 12,
        "buyprice": 6,
    },  # gr
    "soldiers": {
        "default": SOLDIERS,
        "price": 20,
        "singular": "soldier",
        "plural": "soldiers",
        "ship": "millitary passenger",
        "emoji": ":military-helmet:",
    },
    "nobles": {
        "default": 3,
        "price": 25000,
        "singular": "noble",
        "plural": "nobles",
        "ship": "passenger",
    },  # x(6)
    "palaces": {
        "default": 1,
        "price": 20,
        "singular": "palace",
        "plural": "palaces",
        "ship": None,
    },  # f%(1)
    "markets": {
        "default": 1,
        "price": 1000,
        "singular": "market",
        "plural": "markets",
        "ship": None,
    },  # f%(2) x(7)
    "mills": {
        "default": 1,
        "price": 2000,
        "singular": "mill",
        "plural": "mills",
        "ship": None,
    },  # f%(3) x(8)
    "foundries": {
        "default": 2,
        "price": 7000,
        "singular": "foundry",
        "plural": "foundries",
        "ship": None,
    },  # f%(4) x(9)
    "shipyards": {
        "default": 0,
        "price": 8000,
        "singular": "shipyard",
        "plural": "shipyards",
        "ship": None,
    },  # yc or f%(5)? x(10)
    "diplomats": {
        "default": 0,
        "price": 50000,
        "singular": "diplomat",
        "plural": "diplomats",
        "ship": "passenger millitary",
    },  # f%(6) 0
    "navigators": {
        "default": 0,
        "price": 500,
        "singular": "navigator",
        "plural": "navigators",
        "emoji": ":compass:",
    },  # @since 20220907
    "stables": {
        "default": 1,
        "price": 10000,
        "singular": "stable",
        "plural": "stables",
        "ship": None,
    },  # x(11)
    "colonies": {
        "default": 0,
        "ship": None,
        "singular": "colony",
        "plural": "colonies",
    },  # i8
    "spices": {
        "default": 0,
        "singular": "ton",
        "plural": "tons",
        "ship": "cargo",
        "price": 150,
        "buyprice": 75,
    },  # x(25)
    "cannons": {
        "default": 0,
        "singular": "cannon",
        "plural": "cannons",
        "ship": "any",
    },  # x(14)
    "cannonballs": {
        "default": 0,
        "singular": "cannonball",
        "plural": "cannonballs",
    },
    # Forts are rows in empyre.__fort, built on an island from timber. They are not a player counter.
    "dragons": {
        "default": 0,
        "singular": "dragon",
        "plural": "dragons",
        "emoji": ":dragon:",
    },
    "horses": {
        "default": 0,
        "emoji": ":horse:",
        "ship": "cargo",
        "singular": "horse",
        "plural": "horses",
        "price": 80,
        "buyprice": 40,
    },  # x(23)
    "timber": {
        "default": 0,
        "singular": "log",
        "plural": "logs",
        "emoji": ":wood:",
        "ship": "cargo",
        "price": 25,
        "buyprice": 12,
    },  # x(16)
    "lumber": {
        "default": 0,
        "singular": "board",
        "plural": "boards",
        "ship": "cargo",
        "price": 60,
        "buyprice": 30,
    },  # made by the sawmill from logs
    "rebels": {"default": 0, "singular": "rebel", "plural": "rebels", "ship": None},
    "exports": {
        "default": 0,
        "singular": "ton",
        "plural": "tons",
        "emoji": ":package:",
    },
    "islands": {
        "default": 0,
        "singular": "island",
        "plural": "islands",
        "emoji": ":palmtree:",
    },
}

# Ships are rows in empyre.__ship, not a player counter. This holds only the display names and price for messages.
SHIP_DISPLAY: dict = {
    "price": 5000,
    "singular": "ship",
    "plural": "ships",
    "emoji": ":anchor:",
}

ATTRIBUTES: dict = {
    "moniker": {"default": None},
    "membermoniker": {"default": None},
    "rank": {"default": 0},
    "previousrank": {"default": 0},
    "turncount": {"default": 0},
    # Attacks per day (combat/main.py gate): the calendar day and the attacks made on it.
    "attacksday": {"default": None, "type": date},
    "attackstoday": {"default": 0},
    "soldierpromotioncount": {"default": 0},
    "daterankchanged": {"default": None, "type": datetime},
    # Points: the archive's rating (mdl.emp.delx3.txt:50317-50319). Recomputed by adjust().
    "points": {"default": 0},
    # Set once, the first time the player meets the win test (haswon). The game does not end.
    "datewon": {"default": None, "type": datetime},
    "combatvictorycount": {"default": 0},
    "weatherconditions": {"default": 0},
    "beheaded": {"default": False},
    "datelastplayed": {"default": None, "type": datetime},
    "datelastplayedlocal": {"default": None, "type": datetime},
    # "coins":                {"default":COINS},
    "taxrate": {"default": TAXRATE},
    "training": {"default": 1},
}


class Player(object):
    args: argparse.Namespace
    pool: Any
    conn: Any
    moniker: Optional[str]
    membermoniker: Optional[str]
    debug: bool
    resources: dict
    attributes: dict
    daterankchanged: Optional[datetime] = None
    datewon: Optional[datetime] = None
    points: int = 0
    datelastplayed: Optional[datetime] = None
    datelastplayedlocal: Optional[datetime] = None
    # The player's member timezone (engine.__member.tz), used for the calendar day of the attacks-per-day gate.
    tz: Optional[str] = None

    def __init__(self, args, **kwargs):
        def _work(conn):
            ###            currentmoniker = member.getcurrentmoniker(args, conn=conn)

            # @see empire6/mdl.emp.delx2.txt#L25
            # Deep copy: each player owns its per-field dicts. A shallow copy shares them, so one player's
            # sync() writes "value" into every other player's baseline and isdirty() reports phantom changes.
            self.resources = copy.deepcopy(RESOURCES)
            for name, data in self.resources.items():
                setattr(self, name, data["default"])
                self.resources[name]["value"] = data["default"]
                # io.echo(f"Player.__init__.100: {name=} {res=} {getattr(self, name)=}", level="debug")

            self.attributes = copy.deepcopy(ATTRIBUTES)
            for name, data in self.attributes.items():
                setattr(self, name, data["default"])
                self.attributes[name]["value"] = data["default"]

            self.debug = args.debug

        self.args = args

        self.conn = kwargs.get("conn", None)
        if self.conn is None:
            self.pool = kwargs.get("pool", None)
            if self.pool is None:
                io.echo(f"empyre.Player._init.100: {self.pool=}", level="error")
                return None

            with database.connect(args, pool=self.pool) as conn:
                return _work(conn)
        else:
            return _work(self.conn)

    #        tz=0:i1=self.palaces:i2=self.markets:i3=self.mills:i4=self.foundries:i5=self.shipyards:i6=self.diplomats
    def sync(self):
        # io.echo(f"Player.sync()", level="debug")
        for name, data in self.resources.items():
            newval = getattr(self, name)
            res = self.resources[name]  # getresource(name)
            curval = res.get("value", res.get("default"))
            if newval != curval:
                ###                io.echo(f"empyre.player.sync.100: {name=} {curval=} != {newval=}", level="debug")
                res["value"] = newval

        for name in self.attributes.keys():
            self.setattributevalue(name, getattr(self, name))
        return True

    def verify_consistency(self, verbose=False) -> bool:
        consistent = True

        for name in self.resources.keys():
            attr_val = getattr(self, name, None)
            res_val = self.resources[name].get("value", None)
            if attr_val != res_val:
                consistent = False
                if verbose:
                    io.echo(
                        f"inconsistent resource: {name}: attr={attr_val} != res['value']={res_val}",
                        level="warn",
                    )

        for name in self.attributes.keys():
            attr_val = getattr(self, name, None)
            attr_dict_val = self.attributes[name].get("value", None)
            if attr_val != attr_dict_val:
                consistent = False
                if verbose:
                    io.echo(
                        f"inconsistent attribute: {name}: attr={attr_val} != attributes['value']={attr_dict_val}",
                        level="warn",
                    )

        if verbose:
            if consistent:
                io.echo("verify_consistency: all values consistent", level="info")
            else:
                io.echo("verify_consistency: inconsistencies found", level="warn")

        return consistent

    def getresource(self, name, **kwargs):
        if self.debug:
            io.echo(f"getresource.100: {name=}")
        if name in self.resources:
            _r = self.resources.get(name)
            r = copy.deepcopy(_r)
            v = getattr(self, name)
            if isinstance(v, int):
                if v is None:
                    v = 0
                else:
                    v = int(v)
            r["value"] = v
            if "emoji" not in r or r["emoji"] is None:
                r["emoji"] = ""
            elif "emoji" in kwargs:
                r["emoji"] = kwargs["emoji"]
            if "singular" in kwargs:
                r["singular"] = kwargs["singular"]
            if "plural" in kwargs:
                r["plural"] = kwargs["plural"]
            if self.debug:
                io.echo(f"{r=}", level="debug")
            return r
        return None

    def _validate_value(self, value, expected_type):
        if expected_type in (int, float) and value is not None:
            try:
                value = int(value)
            except (ValueError, TypeError):
                io.echo(f"invalid value: must be a number", level="error")
                return None, False
            if value < 0:
                io.echo("negative values not allowed", level="error")
                value = 0
        return value, True

    def _parse_datetime(self, value):
        if isinstance(value, str):
            try:
                from dateutil.parser import parse

                return parse(value)
            except Exception:
                pass
        return value

    def setresourcevalue(self, name: str, value, *, allow_new: bool = False) -> bool:
        if name not in self.resources:
            if not allow_new:
                return False
            self.resources[name] = {
                "default": 0,
                "singular": name,
                "plural": name,
                "value": 0,
            }
            setattr(self, name, 0)
        res = self.resources[name]
        if "value" in res:
            expected_type = type(res["value"])
        elif "default" in res:
            expected_type = type(res["default"])
        else:
            expected_type = int

        value, valid = self._validate_value(value, expected_type)
        if not valid:
            return False

        self.resources[name]["value"] = value
        setattr(self, name, value)
        return True

    def setattributevalue(self, name: str, value) -> bool:
        if name not in self.attributes:
            return False
        attr = self.attributes[name]
        expected_type = attr.get("type")
        if expected_type is None:
            if "value" in attr:
                expected_type = type(attr["value"])
            elif "default" in attr:
                expected_type = type(attr["default"])
            else:
                expected_type = int

        value, valid = self._validate_value(value, expected_type)
        if not valid:
            return False

        if expected_type is datetime:
            value = self._parse_datetime(value)

        self.attributes[name]["value"] = value
        setattr(self, name, value)
        return True

    # @since 20200901
    # @see https://github.com/Pinacolada64/ImageBBS/blob/master/v1.2/games/empire6/plus_emp6_maint.lbl#L22
    def edit(self):
        done = False
        while not done:
            libempyre.setbottombar(
                self.args, f"edit player resources for {self.moniker}", player=self
            )
            op = libempyre.selectresource(
                self.args, "select player resource", self.resources, player=self
            )
            io.echo(f"empyre.Player.edit.100: {op=}", level="debug")
            if op.status == "cancelled" or op.status == "noitems":
                break

            res = op.item.data.get("resource", {})
            pk = op.item.pk
            val = res.get("value", res.get("default"))
            if isinstance(val, datetime):
                f = input.date
                t = "datetime"
            elif isinstance(val, int):
                f = io.inputinteger
                t = "int"
            elif isinstance(val, bool):
                f = io.inputboolean
                t = "bool"
            elif isinstance(val, str):
                f = io.inputstring
                t = "str"
            val = f(f"{{var:promptcolor}}{pk} ({t}): {{var:inputcolor}}", val)
            if pk in self.resources:
                self.setresourcevalue(pk, val)
            elif pk in self.attributes:
                self.setattributevalue(pk, val)
            else:
                io.echo(f"invalid attribute: {pk}", level="error")
        return

    def _announce_rank_change(self, old: int, new: int) -> None:
        """Tell the player about a rank change. A promotion is also news (it reaches empyre:news); a demotion is only
        shown on screen."""
        oldtitle = getranktitle(self.args, old).title()
        newtitle = getranktitle(self.args, new).title()
        if new > old:
            text = f"You have been promoted from {oldtitle} to {newtitle}!"
            io.echo(f"{{highlightcolor}}{text}{{/all}}")
            _record_news(self, text)
        else:
            io.echo(f"{{normalcolor}}You have been demoted from {oldtitle} to {newtitle}.{{/all}}")

    def buildrec(self, **kwargs):
        rec = {}
        for name, data in self.attributes.items():
            if name == "datelastplayedlocal":
                continue
            clean_data = {k: v for k, v in data.items() if k != "type"}
            v = clean_data.get("value", clean_data.get("default"))
#            io.echo(f"D: {v=} {name=}", level="debug")
            rec[name] = database.convert_for_jsonb(v, label=name)
        # Deep copy: the loop below writes into each resource dict, which must not be the live baseline.
        resources = copy.deepcopy(self.resources)
        for name, data in resources.items():
            v = data.get("value", data["default"])
            resources[name]["value"] = database.convert_for_jsonb(v, label=name)
        rec["resources"] = database.Jsonb(resources)
        return rec

    def update(self, commit=True, **kwargs):
        """Update through a caller `conn=` or a supplied `pool=` in kwargs."""
        conn = kwargs.get("conn")
        pool = kwargs.get("pool")

        def _work(conn):
            database.update(
                self.args,
                "empyre.__player",
                self.moniker,
                self.buildrec(),
                primarykey="moniker",
                conn=conn,
                mogrify=True,
                commit=commit,
            )
            return True

        if conn is None:
            if pool is None:
                io.echo("empyre.Player.update.160: no conn or pool", level="error")
                return False
            with database.connect(self.args, pool=pool) as conn:
                return _work(conn)

        return _work(conn)

    def isdirty(self):
        if self.debug is True:
            if self.verify_consistency(verbose=True) is True:
                io.echo(
                    "Player.isdirty.300: player data integrity failure", level="warn"
                )

        def getresval(name):
            if name in self.resources:
                r = self.resources[name]
                return r.get("value", r.get("default"))
            return None

        def getattrval(name):
            if name in self.attributes.keys():
                r = self.attributes.get(name)
                return r.get("value", r.get("default"))
            return None

        dirty = False
        for name, data in self.resources.items():
            curval = getattr(self, name)
            oldval = data.get("value", data.get("default"))
            if self.debug is True:
                io.echo(f"{name=} {curval=} {oldval=}", level="debug")
            if curval != oldval:
                ### io.echo(f"player.isdirty.100: {name=} {oldval=} {curval=}", level="debug")
                dirty = True

        for name, data in self.attributes.items():
            curval = getattr(self, name)
            oldval = data.get("value", data.get("default"))
            # Normalize datetime comparison: convert datetime to ISO string
            if isinstance(curval, datetime):
                if isinstance(oldval, str):
                    # Compare as ISO strings
                    try:
                        from dateutil.parser import parse

                        oldval = parse(oldval)
                    except Exception:
                        oldval = curval  # Can't compare, skip
                elif isinstance(oldval, datetime):
                    pass  # Both are datetime, compare directly
                else:
                    oldval = curval  # Can't compare, skip
            if self.debug is True:
                io.echo(f"{name=} {curval=} {oldval=}", level="debug")
            if curval != oldval:
                ### io.echo(f"player.isdirty.160: {name=} {oldval=} {curval=}", level="debug")
                dirty = True

        ###        io.echo(f"Player.isdirty.140: {dirty=}", level="debug")
        return dirty

    def save(self, force=False, commit=True, **kwargs):
        """Save using optional `conn=`/`pool=` kwargs; reuse a caller connection when supplied."""
        conn = kwargs.get("conn")
        pool = kwargs.get("pool", self.pool)
        if self.args.debug is True:
            io.echo(f"player.save.100: {self.moniker=}", level="debug")
        if self.moniker is None:
            io.echo(f"player moniker is not set. save aborted.", level="error")
            return None
        if self.membermoniker is None:
            io.echo("empyre.lib.save.120: You do not exist! Go away!", level="error")
            return None

        if force is True or self.isdirty() is True:
            io.echo(
                f"{{var:labelcolor}}saving {{var:valuecolor}}{self.moniker}{{var:labelcolor}}: ",
                end="",
            )
            if conn is not None:
                self.sync()
                saved = self.update(commit=commit, conn=conn)
            else:
                with database.connect(self.args, pool=pool) as conn:
                    self.sync()
                    saved = self.update(commit=commit, conn=conn)
            if saved is False:
                return False
            io.echo(" ok ", level="ok")
            self._repaintbottombar()
            return True

    def save_merge(self, **kwargs) -> Optional[bool]:
        """Persist only locally dirty fields, merging changed resource keys into the current row.

        Shop trades commit their item and bank legs first. A later adjustment/save must not replace unrelated resource keys
        another session changed in the meantime, so this path locks and merges the current JSONB resource object.
        """
        conn = kwargs.get("conn")
        pool = kwargs.get("pool", self.pool)
        commit = kwargs.get("commit", True)
        if self.moniker is None or self.membermoniker is None:
            return None

        dirty_attributes = {}
        for name, data in self.attributes.items():
            if name == "datelastplayedlocal":
                continue
            value = getattr(self, name)
            if value != data.get("value", data.get("default")):
                dirty_attributes[name] = value

        dirty_resources = {}
        for name, data in self.resources.items():
            value = getattr(self, name)
            if value != data.get("value", data.get("default")):
                dirty_resources[name] = value

        if not dirty_attributes and not dirty_resources:
            return None

        def _merge(conn):
            with database.cursor(conn) as cur:
                cur.execute("select resources from empyre.__player where moniker = %s for update", (self.moniker,))
                row = cur.fetchone()
                if row is None:
                    return False
                raw_resources = row["resources"] if isinstance(row, dict) else row[0]
                if isinstance(raw_resources, str):
                    raw_resources = json.loads(raw_resources)
                resources = dict(raw_resources or {})
                for name, value in dirty_resources.items():
                    raw_entry = resources.get(name)
                    if isinstance(raw_entry, dict):
                        entry = dict(raw_entry)
                    else:
                        entry = {k: v for k, v in self.resources[name].items() if k != "value"}
                    entry["value"] = database.convert_for_jsonb(value, label=name)
                    resources[name] = entry

                assignments = []
                values = []
                for name, value in dirty_attributes.items():
                    assignments.append(f'"{name}" = %s')
                    values.append(database.convert_for_jsonb(value, label=name))
                if dirty_resources:
                    assignments.append('"resources" = %s')
                    values.append(database.Jsonb(resources))
                values.append(self.moniker)
                cur.execute(
                    f"update empyre.__player set {', '.join(assignments)} where moniker = %s",
                    tuple(values),
                )
                if cur.rowcount != 1:
                    return False
            if commit and database.commit(self.args, conn=conn) is False:
                return False
            return True

        if conn is not None:
            saved = _merge(conn)
        else:
            with database.connect(self.args, pool=pool) as conn:
                saved = _merge(conn)
        if saved is not True:
            return saved

        for name, value in dirty_attributes.items():
            self.attributes[name]["value"] = value
        for name, value in dirty_resources.items():
            self.resources[name]["value"] = value
        self._repaintbottombar()
        return True

    def _repaintbottombar(self):
        """Redraw the bottom bar so the player fragment drops its unsaved-changes star after a save."""
        bottombar.repaint()

    def status(self):
        MAX_LABEL_WIDTH = 12
        DATETIME_FMT = "%m/%d@%H%M%Z"
        TRUNCATED_LABEL_SUFFIX = ".."
        TRUNCATED_LABEL_WIDTH = MAX_LABEL_WIDTH

        LAYOUT = "column"

        MAX_STR_VALUE_WIDTH = 10

        TRUNCATED_STR_SUFFIX = ".."
        TRUNCATED_STR_WIDTH = MAX_STR_VALUE_WIDTH

        COLUMN_SEPARATOR = "  "

        util.heading(f"player status for {self.moniker}")

        terminal_width = io.terminal.width() - 2

        # io.echo(f"empyre.player.status.100: {self.resources=}", level="debug")
        # io.echo(f"empyre.player.status.120: {self.attributes=}", level="debug")

        data = self.resources
        data.update(self.attributes)

        sorted_items = sorted(data.items())

        # Set locale for thousands separator
        # locale.setlocale(locale.LC_ALL, '')

        def truncate_label(label):
            return (
                label
                if len(label) <= MAX_LABEL_WIDTH
                else label[: TRUNCATED_LABEL_WIDTH - len(TRUNCATED_LABEL_SUFFIX)]
                + TRUNCATED_LABEL_SUFFIX
            )

        def truncate_str_value(s):
            return (
                s
                if len(s) <= MAX_STR_VALUE_WIDTH
                else s[:TRUNCATED_STR_WIDTH] + TRUNCATED_STR_SUFFIX
            )

        def format_value(value):
            if value is None:
                return ""
            if isinstance(value, bool):
                return "yes" if value else "no"
            elif isinstance(value, int):
                return f"{value:n}"
            elif isinstance(value, datetime):
                return value.strftime(DATETIME_FMT)
            elif isinstance(value, str):
                return truncate_str_value(value).rstrip()
            else:
                return str(value)

        sorted_items = sorted(data.items())

        # determine max widths
        formatted = []
        max_value_width = 0
        max_label_width = 0

        for label, data in sorted_items:
            label_display = truncate_label(label)
            resource_value = data.get("value")
            attr_value = getattr(self, label, None)

            if label in self.resources:
                if label == "beheaded":
                    shown = format_value(bool(attr_value))
                    stored = format_value(bool(resource_value))
                else:
                    # Show both stored resource value and current attribute
                    shown = format_value(attr_value)
                    stored = format_value(resource_value)
                # Brackets only when the two displayed values differ.
                value_str = shown if shown == stored else f"{shown} [{stored}]"
            else:
                value_str = format_value(resource_value)

            formatted.append((label_display, value_str))
            max_label_width = max(max_label_width, len(label))
            max_value_width = max(max_value_width, len(value_str))

        key_width = MAX_LABEL_WIDTH
        column_width = (
            key_width + len(COLUMN_SEPARATOR) + max_value_width
        )  # ": " separator

        lines = [
            f"{{var:labelcolor}}{label:<{key_width}}: {{var:valuecolor}}{value:>{max_value_width}}"
            for label, value in formatted
        ]

        num_columns = max(1, terminal_width // (column_width + 2))
        num_rows = (len(lines) + num_columns - 1) // num_columns  # ceiling division

        if LAYOUT == "row":
            for row in range(num_rows):
                line = ""
                for col in range(num_columns):
                    idx = row * num_columns + col
                    if idx < len(lines):
                        line += lines[idx].ljust(column_width) + COLUMN_SEPARATOR
                io.echo(line.rstrip())
        elif LAYOUT == "column":
            for row in range(num_rows):
                line = ""
                for col in range(num_columns):
                    idx = col * num_rows + row
                    if idx < len(lines):
                        line += lines[idx].ljust(column_width) + COLUMN_SEPARATOR
                io.echo(line.rstrip())
        else:
            raise ValueError("valid layouts are 'column' and 'row'")

        util.hr()

    def adjust(self):
        soldierpay = (self.soldiers * (self.combatvictorycount + 2)) + (
            self.taxrate * self.palaces * 10
        ) // 40  # py

        a = 0
        if soldierpay < 1 and self.soldiers >= 500:
            io.echo("soldierpay < 1, soldiers >= 500", level="debug")
            a += self.soldiers // 5
            io.echo("adjust.100: a=%d soldiers=%d" % (a, self.soldiers), level="debug")
        #        io.echo("adjust.160: a=%d" % (a), level="debug")

        if self.nobles < 1:
            io.echo("You have no nobles!")
            self.nobles = 0
            a += self.soldiers
            self.soldiers = 0

        if self.soldiers < 1:
            self.soldiers = 0
            io.echo("You have no soldiers!")

        soldierres = self.getresource("soldiers")
        if self.soldiers > (self.nobles * SOLDIERSPERNOBLE) + 1:
            a += abs(self.nobles * SOLDIERSPERNOBLE - self.soldiers)
            io.echo(
                f"Not enough nobles for your {util.pluralize(self.soldiers, **soldierres)}!"
            )  # "soldier", "soldiers", emoji=":military-helmet:")))
        self.soldiers -= a

        if a > 0:
            io.echo(
                "{valuecolor}{util.pluralize(a, 'soldier deserts', 'soldiers desert', **soldierres)}{/all}{labelcolor} your army"
            )

        if self.land < 0:
            landres = self.getresource("land")
            io.echo(f"You lost {util.pluralize(abs(self.land), **landres)}.")
            self.land = 0

        if self.land == 0:
            io.echo("You have no land!")

        shipyardsres = self.getresource("shipyards")
        shipres = dict(SHIP_DISPLAY)
        shipsisare = {**SHIP_DISPLAY, "singular": "ship is", "plural": "ships are"}
        # Ships are rows in empyre.__ship. Read the live count, retire any over the shipyard cap, and keep the figure
        # as shipcount for this turn. Without a pool there is no table to read, so the last figure is kept.
        if getattr(self, "pool", None) is not None and self.moniker:
            libship.retire_excess(self.args, self.moniker, self.shipyards, pool=self.pool)
            self.shipcount = libship.count(self.args, self.moniker, pool=self.pool)
        shipcount = getattr(self, "shipcount", 0)

        if self.shipyards > libship.MAXSHIPYARDS:  # > 400
            a = int(self.shipyards / 1.1)
            shipyardsfmt = {
                k: v for k, v in shipyardsres.items() if k not in ("singular", "plural")
            }
            io.echo(
                f"{{labelcolor}}Your kingdom cannot support {{valuecolor}}{util.pluralize(self.shipyards, **shipyardsres)}{{labelcolor}}! {{valuecolor}}{util.pluralize(self.shipyards, singular='shipyard is', plural='shipyards are', **shipyardsfmt)}{{labelcolor}} closed.{{/all}}"
            )
            self.shipyards -= a

        # Ships over the shipyard cap are decommissioned (empyre.__ship), not counted down on the player.
        if self.shipyards == 0 and shipcount > 0:
            io.echo(
                f"{{normalcolor}}You do not have enough shipyards! {{valuecolor}}{util.pluralize(shipcount, **shipsisare)}{{normalcolor}} scrapped."
            )
        excess = libship.excess_ships(shipcount, self.shipyards)
        if excess > 0:
            io.echo(
                f"{{normalcolor}}Your {{valuecolor}}{util.pluralize(self.shipyards, **shipyardsres)}{{normalcolor}} cannot support {{valuecolor}}{util.pluralize(shipcount, **shipres)}{{normalcolor}}, {{normalcolor}} {{valuecolor}}{util.pluralize(excess, **shipsisare)} {{normalcolor}} scrapped."
            )

        coinsres = self.getresource("coins")

        # if pn>1e6 then a%=pn/1.5:pn=pn-a%:&"{f6}{lt. blue}You pay {lt. green}${pound}%f {lt. blue}to the monks for this{f6}year's provisions for your subjects' survival.{f6}"

        #        io.echo(f"{self.resources['coins']['value']=} {self.coins=}", level="debug")
        if self.coins > MAXCOINS:
            a = int(self.coins / 1.5)
            self.coins -= a
            io.echo(
                f"{{normalcolor}}You donate {{valuecolor}}{util.pluralize(a, **coinsres)}{{normalcolor}} to the monks."
            )

        if self.coins < 0:
            io.echo(
                f"{{normalcolor}}You lost your last {{valuecolor}}{util.pluralize(abs(self.coins), **coinsres)}{{normalcolor}}."
            )
            self.coins = 0

        landres = self.getresource("land")
        if self.land > MAXLAND:
            a = int(self.land / 2.5)
            self.land -= a
            io.echo(
                f"{{normalcolor}}You donate {{valuecolor}}{util.pluralize(a, **landres)}{{normalcolor}} to the monks."
            )

        if self.foundries > MAXFOUNDRIES:
            a = self.foundries // 3
            self.foundries -= a
            foundryres = self.getresource("foundries")
            io.echo(
                f"{{green}}{{empyre.highlightcolor}} MAJOR EXPLOSION! {{/all}}{{valuecolor}}{util.pluralize(a, 'foundry is', 'foundries are', **foundryres)} destroyed."
            )

        marketres = self.getresource(
            "markets", singular="market is", plural="markets are"
        )
        if self.markets > MAXMARKETS:
            a = self.markets // 5
            self.markets -= a
            io.echo(
                f"{{red}}Some market owners retire; {util.pluralize(a, **marketres)} closed."
            )

        if self.mills > MAXMILLS:
            a = self.mills // 4
            self.mills -= a
            millres = self.getresource("mills")
            if a == 1:
                io.echo(
                    f"{{normalcolor}}The mill is overworked! {util.pluralize(a, 'The mill has a broken millstone and is closed', '', quantity=False, **millres)}"
                )
            else:
                io.echo(
                    f"{{normalcolor}}The mills are overworked! {util.pluralize(a, '', 'mills have broken millstones and are closed', **millres)}"
                )
        #            io.echo("{green}The mills are overworked! {util.pluralize(a, 'mill has a broken millstone and is closed', 'mills have broken millstones and are closed', **millres)} and are closed.{/all}")

        if self.coins < 0:
            io.echo(
                f"{{lightred}}You are overdrawn by {util.pluralize(abs(self.coins), **coinsres)}"
            )
            self.coins = 1

        horseres = self.getresource("horses")
        stableres = self.getresource("stables")
        if self.horses > self.stables * HORSESPERSTABLE:
            a = self.horses - self.stables * HORSESPERSTABLE
            io.echo(
                f"{{valuecolor}}{util.pluralize(self.stables, **stableres)}{{labelcolor}} is not enough for {{valuecolor}}{util.pluralize(self.horses, **horseres)}{{labelcolor}}, {{valuecolor}}{util.pluralize(a, **horseres)}{{labelcolor}} set free."
            )
            self.horses -= a

        lost = []
        for name, data in self.resources.items():
            value = data.get("value", data.get("default", None))
            if isinstance(value, int) is False:
                continue
            if value < 0:
                lost.append(
                    util.pluralize(
                        abs(value),
                        data.get("singular", "FIXME"),
                        data.get("plural", "FIXME"),
                    )
                )
                setattr(self, name, 0)

        if len(lost) > 0:
            io.echo(f"You have lost {util.oxfordcomma(lost)}")

        self.previousrank = self.rank
        self.rank = calculaterank(self.args, self)
        if self.rank != self.previousrank:
            # Promotion or demotion: record when, and tell the player.
            self.daterankchanged = datetime.now(dateutil.tz.tzlocal())
            self._announce_rank_change(self.previousrank, self.rank)

        if self.serfs < 100:
            self.beheaded = True
            io.echo(
                "{normalcolor}You haven't enough serfs to maintain the empyre! It's turned over to King George and you are {highlightcolor}beheaded{normalcolor}.{/all}"
            )

        # Forts are rows in empyre.__fort on the player's islands. Without a pool, the last known count is kept.
        if getattr(self, "pool", None) is not None and self.moniker:
            from .island import lib as islandlib
            from .fort import lib as fortlib

            self.islandserfs = islandlib.getresource(self.args, self.moniker, "serfs", pool=self.pool)
            self.fortcount = fortlib.count_for_player(self.args, self.moniker, pool=self.pool)

        self.points = calculatepoints(self, forts=getattr(self, "fortcount", 0))

        # Announce the win once. The game continues; the record stays.
        if self.datewon is None and haswon(self, forts=getattr(self, "fortcount", 0)):
            self.datewon = datetime.now(dateutil.tz.tzlocal())
            io.echo(
                f"{{highlightcolor}}{self.moniker} has won the empyre with {self.points} points! Other rulers may still attack.{{/all}}"
            )

        return


def calculatepoints(player, forts: int = 0, cannons: int = 0) -> int:
    """The archive's points (mdl.emp.delx3.txt:50317-50319). Each group is truncated separately, as the archive does.

    ``forts`` is the number of forts over the player's islands (empyre.__fort rows), supplied by the caller.
    Island serfs are read from ``player.islandserfs`` (0 when unset).
    """
    islandserfs = getattr(player, "islandserfs", 0)
    return (
        int(player.land / 1000 + player.coins / 100000 + player.palaces + player.nobles / 10)
        + int(player.markets / 10 + player.mills / 10 + player.shipyards / 10 + player.stables / 10)
        + int((forts + cannons) / 10 + player.serfs / 1000 + islandserfs / 1000)
    )


WIN_POINTS: int = 116  # The points the archive's minimum holdings produce (see calculatepoints).


def haswon(player, forts: int = 0) -> bool:
    """The archive's win test (mdl.emp.delx3.txt:50280-50283), with the points bar set to WIN_POINTS.

    ``forts`` is the number of forts over the player's islands (empyre.__fort rows), supplied by the caller.
    The archive uses points > 999, but its minimum holdings only produce 116 points, so 999 could never be reached.
    Every minimum below must be met as well. Palaces are a percentage in the archive (x(5) >= 10 means 100%); here
    palaces are a unit count, so 10 units is 100%.
    """
    islandserfs = getattr(player, "islandserfs", 0)
    return (
        player.points >= WIN_POINTS
        and player.land >= 30000
        and player.serfs >= 9000
        and islandserfs >= 5000
        and player.coins >= 250000
        and player.nobles >= 100
        and player.palaces >= 10
        and player.markets >= 200
        and player.mills >= 200
        and player.shipyards >= 50
        and forts >= 50
    )


def verifyPlayerNameFound(moniker: str, **kwargs) -> bool:
    args = kwargs.get("args", None)
    conn = kwargs.get("conn")
    pool = kwargs.get("pool", None)
    if args is None or (conn is None and pool is None):
        io.echo("verifyPlayerNameFound.100: no args, conn, or pool", level="error")
        return False

    def _work(conn):
        with database.cursor(conn) as cur:
            sql = "select 1 from empyre.player where moniker=%s"
            dat = (moniker,)
            cur.execute(sql, dat)
            if cur.rowcount == 0:
                return False
            return True

    if conn is not None:
        return _work(conn)
    with database.connect(args, pool=pool) as conn:
        return _work(conn)


def _is_sysop(args, **kwargs) -> bool:
    return member.checkflag(args, "SYSOP", **kwargs) is True


def show_status(args, me, **kwargs) -> bool:
    """Your Status (Y): a player sees their own; a sysop is asked whose to show.

    The sysop prompt defaults to their own moniker, and the verify rule refuses an unknown one.
    """
    pool = kwargs.get("pool", None)
    if not _is_sysop(args, **kwargs):
        me.status()
        return True
    moniker = inputplayername(
        "{promptcolor}player: {inputcolor}",
        me.moniker,
        verify=verifyPlayerNameFound,
        args=args,
        pool=pool,
    )
    shown = load(args, moniker, pool=pool) if moniker else me
    if shown is None:
        return False
    shown.status()
    return True


def verifyPlayerNameNotFound(moniker: str, **kwargs) -> bool:
    args = kwargs.get("args", None)
    conn = kwargs.get("conn")
    pool = kwargs.get("pool", None)
    if args is None or (conn is None and pool is None):
        io.echo("verifyPlayerNameNotFound.100: no args, conn, or pool", level="error")
        return False

    def _work(conn):
        with database.cursor(conn) as cur:
            sql = "select 1 from empyre.player where moniker=%s"
            dat = (moniker,)
            cur.execute(sql, dat)
            if cur.rowcount == 0:
                return True
            return False

    if conn is not None:
        return _work(conn)
    with database.connect(args, pool=pool) as conn:
        return _work(conn)


def build(args, rec: dict, **kwargs) -> Player:
    p = Player(args, **kwargs)  # Player(args, **kwargs)
    for name, data in p.attributes.items():
        v = rec.get(name, data["default"])
        if v is None:
            v = data["default"]
        # io.echo(f"empyre.player.build.120: {name=} {v=}", level="debug")
        setattr(p, name, v)

    # io.echo(f"empyre.player.build.200: {rec=}", level="debug")

    stored_resources = rec.get("resources") or {}
    for name, data in p.resources.items():
        v = stored_resources.get(name, {"value": data["default"]})["value"]
        if v is None:
            v = data["default"]

        setattr(p, name, v)
        # io.echo(f"empyre.player.build.220: {p.foundries=}", level="debug")

    # Data-driven shop items may be persisted even when they are not built-in player counters. Hydrate them so later
    # saves retain those JSONB keys instead of rebuilding the resource object from RESOURCES alone.
    for name, raw in stored_resources.items():
        if name in p.resources:
            continue
        data = dict(raw) if isinstance(raw, dict) else {"value": raw}
        value = data.get("value", data.get("default", 0))
        if value is None:
            value = data.get("default", 0)
        data.setdefault("default", 0)
        data.setdefault("singular", name)
        data.setdefault("plural", name)
        data["value"] = value
        p.resources[name] = data
        setattr(p, name, value)

    return p


def _member_tz(membermoniker, **kwargs):
    """The member's timezone (engine.__member.tz) for a player's member, or None when there is none."""
    if not membermoniker:
        return None
    conn = kwargs.get("conn")
    if conn is None:
        return None
    with database.cursor(conn) as cur:
        cur.execute("select tz from engine.__member where moniker = %s", (membermoniker,))
        row = cur.fetchone()
    return row["tz"] if row and row.get("tz") else None


def load(args, moniker: str, **kwargs) -> Player:
    def _work(conn):
        sql: str = "select * from empyre.player where moniker=%s"
        dat: tuple = (moniker,)

        with database.cursor(conn) as cur:
            cur.execute(sql, dat)
            if cur.rowcount == 0:
                io.echo(f"empyre.player.load.300: {moniker=} not found", level="info")
                return None

            rec = cur.fetchone()
            # io.echo(f"empyre.player.load.320: {rec['resources']['foundries']['value']=}", level="debug")
            p = build(args, rec, **kwargs)
            p.tz = _member_tz(rec.get("membermoniker"), conn=conn)
            p.sync()
            libempyre.sync_player_coins(args, p)
            return p

    conn = kwargs.get("conn")
    pool = kwargs.get("pool", None)
    if conn is not None:
        return _work(conn)
    if pool is None:
        io.echo(f"empyre.player.load.500: {pool=}", level="error")
        return False

    with database.connect(args, pool=pool) as conn:
        return _work(conn)


def exists(moniker, *, args, **kwargs):
    def _work(conn):
        with database.cursor(conn) as cur:
            sql: str = "select 1 from empyre.player where moniker=%s"
            dat: tuple = (moniker,)
            cur.execute(sql, dat)
            io.echo(
                f"player.exists.100: mogrify={database.mogrifysql(cur, sql, dat)}",
                level="debug",
            )
            if cur.rowcount == 0:
                return False
            return True

    conn = kwargs.get("conn", getattr(args, "conn", None))
    if conn is not None:
        return _work(conn)

    pool = kwargs.get("pool", getattr(args, "pool", None))
    if pool is None:
        io.echo("player.exists.120: pool not passed", level="debug")
        with database.context_pool(args) as pool:
            with database.connect(args, pool=pool) as conn:
                return _work(conn)
    else:
        with database.connect(args, pool=pool) as conn:
            return _work(conn)


def select(
    args,
    title: str = "select player",
    prompt: str = "player: ",
    membermoniker: str = None,
    allowcreate: bool = True,
    **kwargs,
) -> Optional[Player]:
    """The member's player for this run, chosen by how many the member has.

    0 players: a new player is created. 1 player: that player is returned with no listbox. More than 1: the
    listbox of monikers, as before.
    """
    pool = kwargs.get("pool", None)
    if pool is None:
        io.echo(f"empyre.player.select.300: {pool=}", level="error")
        return None
    with database.connect(args, pool=pool) as conn:
        if membermoniker is None:
            membermoniker = member.getcurrentmoniker(args, conn=conn)
    existing = count(args, membermoniker, pool=pool)
    if existing == 0:
        return new_player(args, membermoniker=membermoniker, pool=pool)
    if existing == 1:
        return _only_player(args, membermoniker=membermoniker, pool=pool)
    return _listbox(args, title=title, prompt=prompt, membermoniker=membermoniker, allowcreate=allowcreate, **kwargs)


def new_player(args, membermoniker: str, **kwargs) -> Optional[Player]:
    """A member with no players: a "new player!" heading, the moniker prompt, then the player is created."""
    util.heading("new player!")
    return create(args, membermoniker=membermoniker, **kwargs)


def _only_player(args, membermoniker: str, **kwargs) -> Optional[Player]:
    """A member with exactly one player: that player, with no listbox."""
    pool = kwargs.get("pool", None)
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select moniker from empyre.player where membermoniker=%s", (membermoniker,))
            row = cur.fetchone()
    if row is None:
        return None
    return load(args, row["moniker"], pool=pool)


def _listbox(
    args,
    title: str = "select player",
    prompt: str = "player: ",
    membermoniker: str = None,
    allowcreate: bool = True,
    **kwargs,
) -> Player:
    pool = kwargs.get("pool", None)
    if pool is None:
        io.echo(f"empyre.player.select.300: {pool=}", level="error")
        return None

    class EmpyrePlayerListbox(ListboxCursor):
        def __init__(self, args, **kwargs):
            self.pool = kwargs.get("pool", None)
            custom_keys = {
                "KEY_INSERT": self._add_player,
                "e": self._edit_player,
            }
            super().__init__(args, custom_keys=custom_keys, **kwargs)

        def _add_player(self) -> Optional[ListboxResult]:
            with database.connect(self.args, pool=self.pool) as conn:
                create(self.args, pool=self.pool, conn=conn)
            return ListboxResult("added")

        def _edit_player(self) -> Optional[ListboxResult]:
            item = self.currentitem
            if item is None or item.player is None:
                return None
            p = item.data["player"]
            p.edit()
            p.save()
            return ListboxResult("edited")

    class EmpyrePlayerListboxItem(ListboxItem):
        def __init__(self, rec: dict, width: int):
            super().__init__()
            pool = getattr(EmpyrePlayerListboxItem, "pool", None)
            self.player = load(args, rec["moniker"], pool=pool)
            if self.player is None:
                io.echo(f"empyre.player.select.240: {self.player=}", level="error")
                return

            landres = self.player.getresource("land")
            if "emoji" in landres:
                landres["emoji"] = ""

            acres = landres["value"] if "value" in landres else 0

            left: str = f"{self.player.moniker}"
            lastplayed: str = util.datestamp(
                self.player.datelastplayedlocal, format="%m/%d @ %I%M%P"
            )
            right: str = f"{util.pluralize(acres, **landres)} {lastplayed}"
            rightlen: int = len(right)
            self.content = f"{left.ljust(width - rightlen - 10)}{right}"

            self.pk = self.player.moniker
            self.data = {"player": self.player, "rec": rec}
            self.width = width
            self.disabled = False

        def help(self):
            io.echo(
                f"{{var:labelcolor}}use {{var:valuecolor}}KEY_ENTER{{var:labelcolor}} to select, {{var:valuecolor}}e{{var:labelcolor}} to edit, {{var:valuecolor}}KEY_INSERT{{var:labelcolor}} to create"
            )
            return

    with database.connect(args, pool=pool) as conn:
        io.echo(f"selectplayer.100: {conn=} {membermoniker=}", level="debug")

        if membermoniker is None:
            membermoniker = member.getcurrentmoniker(args, conn=conn)
        io.echo(f"empyre.player.select.220: {membermoniker=}", level="debug")

        sql: str = "select moniker from empyre.player where membermoniker=%s order by datelastplayed desc"
        dat: tuple = (membermoniker,)

        existingcount = count(args, membermoniker, conn=conn)
        with database.cursor(conn) as cur:
            if args.debug is True:
                io.echo(
                    f"getplayer.110: {database.mogrifysql(cur, sql, dat)=}",
                    level="debug",
                )
            cur.execute(sql, dat)

            EmpyrePlayerListboxItem.pool = pool
            lb = EmpyrePlayerListbox(
                args,
                title=title,
                totalitems=existingcount,
                cur=cur,
                itemclass=EmpyrePlayerListboxItem,
                pool=pool,
            )

            while True:
                op = lb.run(prompt)
                if op.status == "selected" and op.item:
                    io.echo(f"{op.item.data['player'].moniker}")
                    return op.item.data["player"]
                if op.status == "cancelled":
                    return None
                if op.status == "added":
                    cur.execute(sql, dat)
                    lb._totalitems = count(args, membermoniker, conn=conn)
                    lb._curpage = 0
                    lb._cursor_position = 0
                if op.status == "edited":
                    cur.execute(sql, dat)
                    lb._totalitems = cur.rowcount
                    lb._curpage = 0
                    lb._cursor_position = 0


def edit(args, **kwargs) -> Optional[Player]:
    pool = kwargs.get("pool", None)
    if pool is None:
        io.echo(f"empyre.player.edit.100: {pool=}", level="error")
        return None

    class MaintenancePlayerListbox(ListboxCursor):
        def __init__(self, args, **kwargs):
            self.pool = kwargs.get("pool", None)
            self.isediting = False
            custom_keys = {
                "KEY_INSERT": self._add_player,
                "e": self._edit_player,
            }
            super().__init__(args, custom_keys=custom_keys, **kwargs)

        def _add_player(self) -> Optional[ListboxResult]:
            with database.connect(self.args, pool=self.pool) as conn:
                create(self.args, pool=self.pool, conn=conn)
            return ListboxResult("added")

        def _edit_player(self) -> Optional[ListboxResult]:
            self.isediting = True
            return ListboxResult("edit")

    class MaintenancePlayerListboxItem(ListboxItem):
        def __init__(self, rec: dict, width: int):
            super().__init__()
            pool = getattr(MaintenancePlayerListboxItem, "pool", None)
            self.player = load(args, rec["moniker"], pool=pool)
            if self.player is None:
                io.echo(f"empyre.player.edit.200: {self.player=}", level="error")
                return

            left: str = f"{self.player.moniker}"
            right: str = (
                f"{self.player.land:>6n} acres  {self.player.membermoniker or '(none)'}"
            )
            rightlen: int = len(right)
            self.content = f"{left.ljust(width - rightlen - 10)}{right}"

            self.pk = self.player.moniker
            self.data = {"player": self.player, "rec": rec}
            self.width = width
            self.disabled = False

        def help(self):
            io.echo(
                f"{{var:labelcolor}}use {{var:valuecolor}}KEY_ENTER{{var:labelcolor}} or {{var:valuecolor}}e{{var:labelcolor}} to edit selected player, {{var:valuecolor}}KEY_INSERT{{var:labelcolor}} to create a new player, {{var:valuecolor}}Q{{var:labelcolor}} to quit"
            )
            return

    def _edit_player_moniker(p: Player) -> bool:
        io.echo(f"{{labelcolor}}Current moniker: {{valuecolor}}{p.moniker}")
        newmoniker = io.inputstring(
            f"{{promptcolor}}New moniker: {{inputcolor}}",
            p.moniker,
            **kwargs,
        )
        if newmoniker is None or newmoniker == "":
            io.echo("cancelled")
            return False
        if newmoniker == p.moniker:
            io.echo("unchanged")
            return False
        if exists(newmoniker, args=args):
            io.echo(f"player {newmoniker!r} already exists", level="error")
            return False
        p.moniker = newmoniker
        p.save()
        io.echo(f"moniker updated to {newmoniker!r}")
        return True

    def _edit_player_admin(p: Player) -> bool:
        p.edit()
        p.save()
        return True

    with database.connect(args, pool=pool) as conn:
        currentmember = member.getcurrentmoniker(args, conn=conn)
        isadmin = member.checkflag(args, "SYSOP", conn=conn, **kwargs)
        io.echo(f"empyre.player.edit.300: {currentmember=} {isadmin=}", level="debug")

        sql: str = "select moniker, membermoniker from empyre.player order by (resources->'land'->>'value') desc"
        dat: tuple = ()

        existingcount = 0
        with database.cursor(conn) as cur:
            cur.execute(sql, dat)
            existingcount = cur.rowcount

            MaintenancePlayerListboxItem.pool = pool
            lb = MaintenancePlayerListbox(
                args,
                title="maint: edit players",
                totalitems=existingcount,
                cur=cur,
                itemclass=MaintenancePlayerListboxItem,
                pool=pool,
            )

            while True:
                op = lb.run("player: ")
                if op.status == "cancelled" or op.status == "noitems":
                    return None
                if op.status == "added":
                    cur.execute(sql, dat)
                    lb._totalitems = cur.rowcount
                    lb._curpage = 0
                    lb._cursor_position = 0
                    continue
                if op.status == "edit" or (op.status == "selected" and op.item):
                    if op.status == "selected":
                        lb.isediting = False
                    item = op.item if op.item else lb.currentitem
                    if item is None:
                        continue
                    p = item.data["player"]
                    if p is None:
                        io.echo("unable to load player", level="error")
                        continue

                    if isadmin or p.membermoniker == currentmember:
                        if isadmin:
                            io.echo(
                                f"{{labelcolor}}Admin mode - editing player: {{valuecolor}}{p.moniker}"
                            )
                            _edit_player_admin(p)
                        else:
                            io.echo(
                                f"{{labelcolor}}Member mode - editing moniker for: {{valuecolor}}{p.moniker}"
                            )
                            _edit_player_moniker(p)

                        cur.execute(sql, dat)
                        lb._totalitems = cur.rowcount
                    else:
                        io.echo(f"you can only edit your own players", level="error")
                    continue

                if lb.isediting:
                    lb.isediting = False


def count(args, membermoniker: str, **kwargs) -> int:
    def _work(conn):
        sql: str = "select count(moniker) from empyre.player where membermoniker=%s"
        dat: tuple = (membermoniker,)
        with database.cursor(conn) as cur:
            cur.execute(sql, dat)
            rec = cur.fetchone()
            if rec is None:
                io.echo(f"empyre.player.count.160: returning None", level="debug")
                return None
            count = rec["count"]
            io.echo(f"empyre.player.count.120: {count=}", level="debug")
            return count

    conn = kwargs.get("conn", None)
    if conn is None:
        pool = kwargs.get("pool", None)
        if pool is None:
            io.echo(f"empyre.player.count.160: {pool=}")
            return None
        with database.connect(args, pool=pool) as conn:
            return _work(conn)
    else:
        return _work(conn)


def inputplayername(prompt: str = "player name: ", oldvalue: str = "", **kwargs: dict):
    args = kwargs.get("args", argparse.Namespace())
    pool = kwargs.get("pool", None)
    verify = kwargs.pop("verify", verifyPlayerNameFound)
    noneok = kwargs.get("noneok", False)

    def verify_unless_empty(buffer, **vkwargs):
        # An empty entry the caller allows (noneok) is the "no selection" answer, not a moniker to look up.
        # verifyPlayerNameFound("") finds no row and would reject it, beeping instead of returning None.
        if noneok is True and buffer == "":
            return True
        return verify(buffer, **vkwargs)

    # Tab completes existing monikers. The lookup connection serves completion only.
    with database.connect(args, pool=pool) as lookup:
        name = io.inputstring(
            prompt,
            oldvalue,
            verify=verify_unless_empty,
            completer=completemoniker(lookup, "empyre.player", ["moniker"]),
            completerdelims="",
            **kwargs,
        )
    io.echo(f"inputplayername.160: {name=}", level="debug")
    return name


def _record_news(player, text: str) -> None:
    """Write a news entry for ``player`` (the news table and the empyre:news feed)."""
    from . import lib as libempyre

    libempyre.newsentry(player.args, text, player=player)


def create(args, **kwargs):
    pool = kwargs.get("pool", None)
    if pool is None:
        io.echo("empyre.player.create.140: {pool=}", level="error")
        return False

    def _work(conn, playermoniker, membermoniker) -> str:
        p = Player(args, pool=pool)
        p.moniker = playermoniker
        p.membermoniker = membermoniker
        p.datecreated = datetime.now(dateutil.tz.tzlocal())

        io.echo(f"empyre.player.create.100: {p.attributes=}", level="debug")
        rec = p.buildrec()
        rec["moniker"] = playermoniker
        rec["membermoniker"] = membermoniker
        rec["datecreated"] = datetime.now(dateutil.tz.tzlocal())
        io.echo(f"{rec=}", level="debug")

        database.insert(
            args,
            "empyre.__player",
            rec,
            primarykey="moniker",
            mogrify=True,
            conn=conn,
            commit=True,
        )
        # A new empyre player joins the news feed and is sent the welcome that explains mute and unsubscribe.
        from . import global_channel

        global_channel.on_player_created(playermoniker, args=args, pool=pool)
        return p

    #    io.echo(f"player.new.100: {currentmembermoniker=}", level="debug")

    currentmembermoniker = member.getcurrentmoniker(args, **kwargs)
    playermoniker = inputplayername(
        "new player moniker: ",
        currentmembermoniker,
        verify=verifyPlayerNameNotFound,
        multiple=False,
        args=args,
        returnseq=False,
        **kwargs,
    )
    if playermoniker == "":
        io.echo("aborted.")
        return None

    try:
        conn = kwargs.get("conn", None)
        if conn is None:
            pool = kwargs.get("pool", None)
            if pool is None:
                io.echo(f"empyre.lib.create.140: {pool=}", level="error")
                return False
            with database.connect(args, pool=pool) as conn:
                return _work(conn, playermoniker, currentmembermoniker)
        else:
            return _work(conn, playermoniker, currentmembermoniker)
    except Exception as e:
        io.echo(f"empyre.lib.create.100: exception {e}", level="error")
        raise


def getranktitle(args, rank: int):
    if args.debug is True:
        io.echo("getranktitle.100: rank=%r" % (rank), level="debug")
    if rank == 0:
        return "lord"
    elif rank == 1:
        return "prince"
    elif rank == 2:
        return "king"
    elif rank == 3:
        return "emperor"
    return "rank-error"


def calculaterank(args: object, player: Player) -> int:
    # i1=f%(1) palaces
    # i2=f%(2) markets
    # i3=f%(3) mills
    # i4=f%(4) foundries
    # i5=f%(5) shipyards
    # i6=f%(6) diplomats

    rank = 0

    if (
        player.markets > 23
        and player.mills >= 10
        and player.foundries > 13
        and player.shipyards > 11
        and player.palaces > 9
        and player.land / player.serfs > 23.4
        and player.serfs >= 2500
    ):  # b? > 62
        rank = 3  # emperor
    elif (
        player.markets > 15
        and player.mills >= 10
        and player.diplomats > 2
        and player.foundries > 6
        and player.shipyards > 4
        and player.palaces > 6
        and player.land / player.serfs > 10.5
        and player.serfs > 3500
        and player.nobles > 30
    ):
        rank = 2  # king
    elif (
        player.markets >= 10
        and player.diplomats > 0
        and player.mills > 5
        and player.foundries > 1
        and player.shipyards > 1
        and player.palaces > 2
        and player.land / player.serfs > 5.1
        and player.nobles > 15
        and player.serfs > 3000
    ):
        rank = 1  # prince

    return rank


#    playerid = getplayerid(args, name)
#    return playerid

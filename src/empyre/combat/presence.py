"""Starting a battle with a player who may be online (see handbook/todo/message-reply-wiring.md).

- ``is_online``: a member is online when they hold an unexpired session in ``engine.__session`` (bbsengine6).
- ``send_notice``: an online target gets a flagged battle notice with two options, ``yes`` (hold the battle) and ``no``
  (fight now), stored through bbsengine6's reply API. bed pushes it to them with the choices.
- ``stored_reply``: the target's reply to the notice, if one is stored. Only a stored reply counts; a read does not.
- ``start_battle``: decides how the battle starts. Offline targets are fought at once; online targets are sent the
  notice and the attacker waits for the first valid answer, up to ``messages.reply_wait_seconds``.

The handler name ``empyre.battle`` is registered at startup. The wait is fixed from the notice: invalid replies do not
restart it.
"""

import time

from bbsengine6 import database

HANDLER_NAME = "empyre.battle"
NOTICE_TYPE = "empyre:battle"

# Caller-defined option set for battle notices (bbsengine6 has no default). Key, label, aliases.
NOTICE_OPTIONS = [("yes", "Hold the battle", ["y"]), ("no", "Fight now", ["n"])]

DEFAULT_WAIT_SECONDS = 30
DEFAULT_INTERVAL_SECONDS = 1
DEFAULT_MAX_INVALID = 3
CONFIG_FILE = "empyre.json"


def load_battle_template(name: str) -> str:
    """The text of a battle template file (skin/tmpl/<name>.tmpl), read through bbsengine6's package-data loader."""
    from bbsengine6.util import load_template

    return load_template("empyre", "skin", "tmpl", f"{name}.tmpl")


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


def is_online(args, moniker: str, **kwargs) -> bool:
    """True when ``moniker`` has an unexpired session."""
    pool = kwargs.get("pool")
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute(
                "select 1 from engine.__session where moniker = %s and expiry > now() limit 1",
                (moniker,),
            )
            return cur.fetchone() is not None


def send_notice(args, attacker: str, target: str, **kwargs) -> int:
    """Send ``target`` the battle notice (a flagged message with the yes/no options) and return its message id."""
    from bbsengine6 import message

    pool = kwargs.get("pool")
    body = load_battle_template("battle_notice")
    import datetime as dt

    # The notice expires when the wait ends, so a reply after the battle has run is refused.
    expires = dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=reply_wait_seconds())
    reply = message.Reply(
        expect=True,
        to_one=True,
        options=NOTICE_OPTIONS,
        handler=HANDLER_NAME,
        expires=expires,
    )
    with database.connect(args, pool=pool) as c:
        return message.send_reply_request(
            c,
            NOTICE_TYPE,
            attacker,
            [target],
            body,
            reply,
            template_vars={"empyre.attackermoniker": attacker},
        )


def stored_reply(args, message_id: int, **kwargs):
    """The target's first stored reply to the notice, as ``{"choice", "body"}``, or None when there is none."""
    pool = kwargs.get("pool")
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute(
                "select data->>'choice', content from engine.__message where parentmessageid = %s "
                "order by datestamp, id limit 1",
                (message_id,),
            )
            row = cur.fetchone()
    if row is None:
        return None
    return {"choice": row[0], "body": row[1]}


def outcome_for_choice(choice):
    """The battle outcome for a valid answer: ``yes`` holds, ``no`` fights now. Free text (None) is not an answer."""
    if choice == "yes":
        return "held"
    if choice == "no":
        return "fight"
    return None


def _config_int(path, key, default, floor):
    from pathlib import Path

    from bbsengine6.config import get_section, load_json_file

    section = get_section(load_json_file(Path(path or CONFIG_FILE)), "messages")
    try:
        value = int(section.get(key, default))
    except (TypeError, ValueError):
        return default
    return max(value, floor)


def reply_wait_seconds(path=None) -> int:
    """How long a battle notice waits for an answer: messages.reply_wait_seconds (default 30, floored at 1)."""
    return _config_int(path, "reply_wait_seconds", DEFAULT_WAIT_SECONDS, 1)


def reply_max_invalid(path=None) -> int:
    """Invalid answers allowed before the battle is fought without one: messages.reply_max_invalid (default 3, floor 1)."""
    return _config_int(path, "reply_max_invalid", DEFAULT_MAX_INVALID, 1)


def invalid_replies(args, message_id: int, **kwargs) -> list:
    """The invalid replies (free text, no choice) in the thread of notice ``message_id``, oldest first."""
    pool = kwargs.get("pool")
    with database.connect(args, pool=pool) as c:
        with c.cursor() as cur:
            cur.execute(
                "select content from engine.__message where parentmessageid = %s and data->>'choice' is null "
                "order by datestamp, id",
                (message_id,),
            )
            return [r[0] for r in cur.fetchall()]


def await_reply(args, message_id: int, timeout: float = DEFAULT_WAIT_SECONDS,
                interval: float = DEFAULT_INTERVAL_SECONDS, max_invalid: int = DEFAULT_MAX_INVALID, **kwargs) -> dict:
    """Wait for a valid answer, up to ``timeout`` seconds, counting invalid answers against ``max_invalid``.

    Returns the reason the wait ended:
    - ``answered_hold`` / ``answered_fight`` with the ``choice`` for a valid yes or no;
    - ``invalid_limit`` with ``invalid`` (the count) once ``max_invalid`` invalid answers are stored;
    - ``timed_out`` when the wait runs out.

    The wait is fixed from the start. Invalid answers do not restart it.
    """
    waited = 0.0
    while True:
        reply = stored_reply(args, message_id, **kwargs)
        if reply is not None and reply["choice"] in ("yes", "no"):
            held = outcome_for_choice(reply["choice"]) == "held"
            return {"reason": "answered_hold" if held else "answered_fight", "choice": reply["choice"]}
        invalid = len(invalid_replies(args, message_id, **kwargs))
        if invalid >= max_invalid:
            return {"reason": "invalid_limit", "invalid": invalid}
        if waited >= timeout:
            return {"reason": "timed_out"}
        step = min(interval, timeout - waited)
        _sleep(step)
        waited += step


# Outcome wording lives in skin/tmpl/battle_<reason>.tmpl. A pending notice keeps the text it was sent with.
OUTCOME_TEMPLATES = {
    "timed_out": "battle_timed_out",
    "invalid_limit": "battle_invalid_limit",
    "answered_fight": "battle_answered_fight",
    "answered_hold": "battle_answered_hold",
    "offline": "battle_offline",
}


def outcome_notices(reason: str, attacker: str, target: str, invalid: int = 0) -> dict:
    """The notice each side is sent for a battle outcome. The reason is computed once, so the two sides always agree."""
    text = load_battle_template(OUTCOME_TEMPLATES[reason]).strip().format(invalid=invalid)
    attacker_text = f"{target}: {text}"
    target_text = f"The battle with {attacker}: {text}"
    return {
        "attacker": {"reason": reason, "text": attacker_text},
        "target": {"reason": reason, "text": target_text},
    }


def start_battle(args, attacker: str, target: str, timeout: float = DEFAULT_WAIT_SECONDS, **kwargs) -> dict:
    """Decide how a battle starts. Offline targets are fought at once with nothing sent. Online targets get the notice
    and the attacker waits for an answer. Returns ``{"reason": ...}``, where the reason is one of ``offline``,
    ``answered_hold``, ``answered_fight``, ``timed_out``."""
    if not is_online(args, target, **kwargs):
        return {"reason": "offline"}
    message_id = send_notice(args, attacker, target, **kwargs)
    return await_reply(args, message_id, timeout=timeout, **kwargs)


def on_battle_reply(args, message, recipient, choice, body, reason="matched"):
    """Handler for a reply to a battle notice (registered as ``empyre.battle``).

    The wait reads the stored reply, so the handler's job is only to say what happened. A valid answer (``yes``/``no``)
    needs no follow-up. ``no_match`` and ``ambiguous`` answers are invalid: the target is asked to answer yes or no, and
    the invalid answer counts toward reply_max_invalid.
    """
    if choice in ("yes", "no"):
        return None
    return {
        "template": load_battle_template("battle_followup").strip(),
        "template_vars": {},
        "recipient": recipient,
    }


def register_handlers() -> None:
    """Register the battle reply handler with bbsengine6. Called once at startup."""
    from bbsengine6.message import register_reply_handler

    register_reply_handler(HANDLER_NAME, on_battle_reply)


# Terminal answers are one key (inputchoice, the doctor's-office pattern). The key maps to the stored option key.
TERMINAL_KEYS = {"Y": "yes", "N": "no"}
TERMINAL_KEY_PROMPT_OPTIONS = "YN"


def ask_key(prompt: str, **kwargs) -> str:
    """Ask the terminal for Y or N with inputchoice. Returns the key it was given, upper case."""
    from bbsengine6.io import inputchoice

    return inputchoice(prompt, TERMINAL_KEY_PROMPT_OPTIONS, **kwargs)


def send_reply(args, message_id: int, text: str, **kwargs) -> dict:
    """Store the terminal's reply to a notice through the bbsengine6 reply API, as the signed-in member."""
    from bbsengine6 import message

    pool = kwargs.get("pool")
    member = kwargs.get("member")
    with database.connect(args, pool=pool) as c:
        return message.reply_to(c, message_id, member, text, args=args)


def answer_notice_in_terminal(args, message_id: int, member: str = "", **kwargs) -> dict:
    """Show the answer prompt for a battle notice and send the answer. Returns the reason, as await_reply does.

    The key is mapped to the option key (Y is yes, N is no) before it is sent, so the stored reply is the same as a
    reply typed as ``yes``. A refused reply is returned with its code, not hidden.
    """
    key = ask_key("Answer the battle notice: ", **kwargs)
    option = TERMINAL_KEYS.get((key or "").upper())
    result = send_reply(args, message_id, option, member=member, **kwargs)
    if not result.get("ok"):
        return {"reason": "refused", "code": result.get("code")}
    held = outcome_for_choice(option) == "held"
    return {"reason": "answered_hold" if held else "answered_fight", "choice": option}

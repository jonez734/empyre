"""Quest rewards: grant an archive reward to the player and save.

Coins are paid through bbsengine6.bank, as the bank-routing rule requires. Every other resource is a player attribute,
read and written through the player's resource record for its singular and plural names.

grant() is all-or-nothing from the player's point of view:

- Bad input raises ValueError before anything changes.
- The gain is echoed only after the player record is saved.
- If the save fails after a coin credit, the credit is reversed with bank.remove_funds and the in-memory player is
  restored. If the reversal also fails, the ledger and the player record are out of sync; that is logged and echoed at
  error level, and the original error is re-raised.
"""

from bbsengine6 import bank, io, util
from bbsengine6.util import logentry


def _fail(message):
    """Echo a reward error at error level and raise it, so the player sees why no reward was given."""
    io.echo(f"quest reward refused: {message}", level="error")
    raise ValueError(message)


def _validate(player, resource, amount):
    if not isinstance(resource, str) or resource == "":
        _fail(f"resource name must be a non-empty string, got {resource!r}")
    if not isinstance(amount, int) or isinstance(amount, bool):
        _fail(f"amount for {resource!r} must be an integer, got {amount!r}")
    if amount <= 0:
        _fail(f"amount for {resource!r} must be positive, got {amount}")
    if player.getresource(resource) is None:
        _fail(f"{resource!r} is not a known player resource")
    current = player.coins if resource == "coins" else getattr(player, resource, None)
    if current is None:
        _fail(f"player {resource!r} is unset (None); cannot add to it")


def _reverse_coins(bank_service, player, amount, description):
    """Reverse a coin credit that could not be saved. Returns True when the reversal succeeded."""
    result = bank_service.remove_funds(
        player.moniker,
        amount,
        transaction_type="quest_reward_reversed",
        description=f"reversal: {description}",
    )
    if not (isinstance(result, dict) and result.get("success") is True):
        message = result.get("message") if isinstance(result, dict) else result
        logentry(
            "quest reward reversal failed; ledger and player record are out of sync",
            module="empyre.quests.reward",
            action="reverse_failed",
            moniker=player.moniker,
            amount=amount,
            reason=str(message),
        )
        io.echo(
            "Your coins were credited but could not be saved, and the reversal failed. "
            "The ledger and your record are out of sync; report this to the sysop.",
            level="error",
        )
        return False
    return True


def grant(args, player, resource, amount, description):
    """Add ``amount`` of ``resource`` to ``player``, save, then echo the gain. Returns True on success.

    Raises ValueError for bad input (nothing changes) and re-raises any save error after reversing a coin credit.
    """
    _validate(player, resource, amount)

    res = player.getresource(resource)
    before = player.coins if resource == "coins" else getattr(player, resource)
    bank_service = None
    credited = False  # True only once the bank has actually credited the coins

    try:
        if resource == "coins":
            bank_service = bank.BankService(args)
            result = bank_service.add_funds(
                player.moniker,
                amount,
                transaction_type="quest_reward",
                description=description,
            )
            if not (isinstance(result, dict) and result.get("success") is True):
                message = result.get("message") if isinstance(result, dict) else result
                raise RuntimeError(f"bank refused the credit: {message}")
            credited = True
            player.coins = bank_service.get_balance(player.moniker)
        else:
            setattr(player, resource, before + amount)
        player.adjust()
        player.save()
    except Exception:
        # Undo only what was actually done: reverse a bank credit that went through, and restore the in-memory player.
        if resource == "coins":
            if credited:
                _reverse_coins(bank_service, player, amount, description)
            # Either way the bank is the source of truth: re-read the cached balance from it.
            player.coins = bank_service.get_balance(player.moniker)
        else:
            setattr(player, resource, before)
        raise

    io.echo(f"{{labelcolor}}You gain {{valuecolor}}{util.pluralize(amount, **res)}")
    return True

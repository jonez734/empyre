"""Quest rewards: grant an archive reward to the player and save.

Coins are paid through bbsengine6.bank, as the bank-routing rule requires. Every other resource is a player attribute,
read and written through the player's resource record for its singular and plural names.
"""

from bbsengine6 import bank, io, util


def grant(args, player, resource, amount, description):
    """Add ``amount`` of ``resource`` to ``player`` and echo the gain. Saves the player."""
    res = player.getresource(resource)
    io.echo(f"{{labelcolor}}You gain {{valuecolor}}{util.pluralize(amount, **res)}")
    if resource == "coins":
        bank_service = bank.BankService(args)
        bank_service.add_funds(
            player.moniker,
            amount,
            transaction_type="quest_reward",
            description=description,
        )
        player.coins = bank_service.get_balance(player.moniker)
    else:
        setattr(player, resource, getattr(player, resource) + amount)
    player.adjust()
    player.save()

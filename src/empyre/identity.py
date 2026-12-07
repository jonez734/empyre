"""empyre's message identity. The install creates it; the news feed sends as it.

The identity is ``empyre:message``, created through bbsengine6's ensure_app_identity: a namespaced member row, so no
player can claim it and the message rate-limit foreign key accepts it.
"""

APP = "empyre"


def ensure_empyre_identity(args, **kwargs) -> str:
    """Create empyre's message identity if it is missing. Idempotent. Returns the moniker."""
    from bbsengine6.member import lib as member_lib

    return member_lib.ensure_app_identity(args, APP, **kwargs)

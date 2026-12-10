# empyre/api/handler.py
# WebSocket message handler - routes messages to empyre services

from datetime import datetime
from typing import Any, Dict, Optional

from bbsengine6 import io, member
from bbsengine6.message import deliver_pending_on_connect, get_unread_count
from bbsengine6.net import (
    ChannelState,
    channel_subscribe,
    channel_unsubscribe,
    channel_unsubscribe_all,
    channel_get_session_channels,
)


from bbsengine6.session import SessionManager


class EmpyreSessionManager(SessionManager):
    """Extends base SessionManager with island tracking."""

    def __init__(self):
        super().__init__()
        self._islands: Dict[str, set] = {}

    def register_session(
        self, session_id: int, moniker: str, is_sysop: bool = False
    ) -> None:
        super().register_session(session_id, moniker, is_sysop)
        self._sessions[session_id]["island_moniker"] = None

    def unregister_session(self, session_id: int) -> None:
        if session_id in self._sessions:
            island_moniker = self._sessions[session_id].get("island_moniker")
            if island_moniker and island_moniker in self._islands:
                self._islands[island_moniker].discard(session_id)
        super().unregister_session(session_id)

    def get_island_moniker(self, session_id: int) -> Optional[str]:
        session = self._sessions.get(session_id)
        return session.get("island_moniker") if session else None

    def set_island_moniker(
        self, session_id: int, island_moniker: Optional[str]
    ) -> None:
        io.echo(
            f"set_island_moniker: session_id={session_id}, island_moniker={island_moniker}",
            level="info",
        )
        if session_id in self._sessions:
            self._sessions[session_id]["island_moniker"] = island_moniker


class BaseService:
    """Base class for message handlers."""

    def __init__(self, args: Any, session_manager: SessionManager):
        self.args = args
        self.sessions = session_manager

    async def handle_message(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        raise NotImplementedError


class AuthService(BaseService):
    """Handle authentication messages."""

    def __init__(
        self,
        args: Any,
        session_manager: SessionManager,
        channel_state: Optional[ChannelState] = None,
        *,
        player_service: Any = None,
    ):
        super().__init__(args, session_manager)
        self.channel_state = channel_state
        # The seam: login goes through EmpyrePlayerService, which talks to bed. Built from args when not injected.
        if player_service is None:
            from empyre.services import EmpyrePlayerService

            player_service = EmpyrePlayerService(args)
        self.player_service = player_service

    async def handle_message(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        msg_type = message.get("type")

        if msg_type == "auth":
            return await self._handle_auth(websocket, message)
        elif msg_type == "ping":
            return {"type": "pong", "timestamp": datetime.utcnow().isoformat()}

        return None

    async def _handle_auth(
        self, websocket: Any, message: Dict[str, Any]
    ) -> Dict[str, Any]:
        moniker = message.get("moniker", "")
        password = message.get("password", "")

        # Login is fail closed: bed decides, and its reply is relayed. Bed being unreachable is recoverable.
        from empyre.services import EmpyrePlayerServiceUnavailable

        try:
            reply = await self.player_service.login(moniker, password)
        except EmpyrePlayerServiceUnavailable as exc:
            return {
                "type": "error",
                "code": "bed_unavailable",
                "message": f"Login service unavailable: {exc}",
                "recoverable": True,
            }

        if reply.get("type") == "error":
            return {
                "type": "error",
                "code": reply.get("code", "bad_credentials"),
                "message": reply.get("message", ""),
                "recoverable": bool(reply.get("recoverable", False)),
            }

        moniker = reply.get("moniker", moniker)
        session_id = id(websocket)
        is_sysop = bool(reply.get("is_sysop", False))
        self.sessions.register_session(session_id, moniker, is_sysop=is_sysop)

        if self.channel_state:
            channel_subscribe(self.channel_state, session_id, f"member:{moniker}")

        pending_messages = []
        try:
            pending_messages = deliver_pending_on_connect(
                moniker, database=self.args.databasename
            )
        except Exception as e:
            io.echo(f"Failed to deliver pending messages: {e}", level="warning")

        unread_count = 0
        try:
            unread_count = get_unread_count(moniker, database=self.args.databasename)
        except Exception as e:
            io.echo(f"Failed to get unread count: {e}", level="warning")

        # Relay bed's envelope. balance is best-effort on bed's side, so it is only included when bed sent it.
        result = {
            "type": "auth_result",
            "success": True,
            "moniker": moniker,
            "is_sysop": is_sysop,
            "owns_tables": bool(reply.get("owns_tables", False)),
            "session_id": reply.get("session_id", ""),
            "token": reply.get("token", ""),
            "expires_at": reply.get("expires_at", ""),
            "message": "Authenticated",
            "pending_messages": pending_messages,
            "unread_count": unread_count,
        }
        if "balance" in reply:
            result["balance"] = reply["balance"]
        return result


class MemberServiceHandler(BaseService):
    """Handle member profile, tier, and referral messages."""

    def __init__(self, args: Any, session_manager: SessionManager):
        super().__init__(args, session_manager)
        from bbsengine6.services.member import MemberService

        self.member_service = MemberService(args)

    async def handle_message(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        msg_type = message.get("type")

        if msg_type == "member_profile":
            return await self._handle_profile(message)
        elif msg_type == "member_tier":
            return await self._handle_tier(message)
        elif msg_type == "member_referral_code":
            return await self._handle_referral_code(message)
        elif msg_type == "member_referrals":
            return await self._handle_referrals(message)

        return None

    async def _handle_profile(self, message: Dict[str, Any]) -> Dict[str, Any]:
        moniker = message.get("moniker", "")
        if not moniker:
            return {"type": "error", "code": "invalid_request", "message": "Moniker required"}

        profile = self.member_service.get_profile(moniker)
        if profile:
            return {"type": "member_profile_result", "success": True, "profile": profile}
        return {"type": "member_profile_result", "success": False, "message": "Member not found"}

    async def _handle_tier(self, message: Dict[str, Any]) -> Dict[str, Any]:
        action = message.get("action", "get")
        moniker = message.get("moniker", "")

        if action == "get":
            if not moniker:
                return {"type": "error", "code": "invalid_request", "message": "Moniker required"}
            tier = self.member_service.get_tier(moniker)
            return {"type": "member_tier_result", "success": True, "moniker": moniker, "tier": tier}

        return {"type": "error", "code": "invalid_action", "message": "Invalid action"}

    async def _handle_referral_code(self, message: Dict[str, Any]) -> Dict[str, Any]:
        moniker = message.get("moniker", "")
        if not moniker:
            return {"type": "error", "code": "invalid_request", "message": "Moniker required"}

        refcode = self.member_service.get_referral_code(moniker)
        return {"type": "member_referral_code_result", "success": True, "moniker": moniker, "refcode": refcode}

    async def _handle_referrals(self, message: Dict[str, Any]) -> Dict[str, Any]:
        moniker = message.get("moniker", "")
        if not moniker:
            return {"type": "error", "code": "invalid_request", "message": "Moniker required"}

        referrals = self.member_service.get_referrals(moniker)
        return {"type": "member_referrals_result", "success": True, "moniker": moniker, "referrals": referrals}


class IslandServiceHandler(BaseService):
    """Handle island/colony management messages."""

    def __init__(
        self,
        args: Any,
        session_manager: SessionManager,
        channel_state: Optional[ChannelState] = None,
    ):
        super().__init__(args, session_manager)
        self.channel_state = channel_state

    async def handle_message(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        msg_type = message.get("type")

        if msg_type == "list_islands":
            return await self._handle_list_islands(message)
        elif msg_type == "join_island":
            return await self._handle_join_island(id(websocket), message)
        elif msg_type == "leave_island":
            return await self._handle_leave_island(id(websocket), message)
        elif msg_type == "island_info":
            return await self._handle_island_info(message)
        elif msg_type == "list_colonies":
            return await self._handle_list_colonies(message)

        return None

    async def _handle_list_islands(self, message: Dict[str, Any]) -> Dict[str, Any]:
        from empyre.island import lib as island_lib

        islands = island_lib.listislands(self.args)
        return {"type": "island_list", "islands": islands}

    async def _handle_join_island(
        self, session_id: int, message: Dict[str, Any]
    ) -> Dict[str, Any]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        island_moniker = message.get("moniker")
        if not island_moniker:
            return {
                "type": "error",
                "code": "invalid_request",
                "message": "island moniker required",
            }

        from empyre.island import lib as island_lib

        result = island_lib.joinisland(self.args, moniker, island_moniker)
        if result:
            self.sessions.set_island_moniker(session_id, island_moniker)
            if self.channel_state:
                channel_subscribe(
                    self.channel_state, session_id, f"empyre:island:{island_moniker}"
                )
            return {"type": "joined_island", "moniker": island_moniker}

        return {
            "type": "error",
            "code": "join_failed",
            "message": "Could not join island",
        }

    async def _handle_leave_island(
        self, session_id: int, message: Dict[str, Any]
    ) -> Dict[str, Any]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        island_moniker = self.sessions.get_island_moniker(session_id)
        if not island_moniker:
            return {"type": "error", "code": "not_at_island"}

        self.sessions.set_island_moniker(session_id, None)
        if self.channel_state:
            channel_unsubscribe(
                self.channel_state, session_id, f"empyre:island:{island_moniker}"
            )

        return {"type": "left_island", "moniker": island_moniker}

    async def _handle_island_info(self, message: Dict[str, Any]) -> Dict[str, Any]:
        island_moniker = message.get("moniker")
        if not island_moniker:
            return {
                "type": "error",
                "code": "invalid_request",
                "message": "island moniker required",
            }

        from empyre.island import lib as island_lib

        island = island_lib.getisland(self.args, island_moniker)
        if island:
            return {"type": "island_info", "island": island}

        return {"type": "error", "code": "not_found", "message": "Island not found"}

    async def _handle_list_colonies(self, message: Dict[str, Any]) -> Dict[str, Any]:
        island_moniker = message.get("island_moniker", "")
        from empyre.colony import lib as colony_lib

        colonies = colony_lib.listcolonies(self.args, island_moniker)
        return {"type": "colony_list", "colonies": colonies}


class ShipServiceHandler(BaseService):
    """Handle ship management messages."""

    def __init__(
        self,
        args: Any,
        session_manager: SessionManager,
        channel_state: Optional[ChannelState] = None,
    ):
        super().__init__(args, session_manager)
        self.channel_state = channel_state

    async def handle_message(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        msg_type = message.get("type")

        if msg_type == "list_ships":
            return await self._handle_list_ships(message)
        elif msg_type == "ship_info":
            return await self._handle_ship_info(message)
        elif msg_type == "buy_ship":
            return await self._handle_buy_ship(id(websocket), message)
        elif msg_type == "sail_ship":
            return await self._handle_sail_ship(id(websocket), message)

        return None

    async def _handle_list_ships(self, message: Dict[str, Any]) -> Dict[str, Any]:
        moniker = message.get("moniker", "")
        from empyre.ship import lib as ship_lib

        ships = ship_lib.listships(self.args, moniker)
        return {"type": "ship_list", "ships": ships}

    async def _handle_ship_info(self, message: Dict[str, Any]) -> Dict[str, Any]:
        ship_id = message.get("ship_id")
        if not ship_id:
            return {
                "type": "error",
                "code": "invalid_request",
                "message": "ship_id required",
            }

        from empyre.ship import lib as ship_lib

        ship = ship_lib.getship(self.args, ship_id)
        if ship:
            return {"type": "ship_info", "ship": ship}

        return {"type": "error", "code": "not_found", "message": "Ship not found"}

    async def _handle_buy_ship(
        self, session_id: int, message: Dict[str, Any]
    ) -> Dict[str, Any]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        ship_kind = message.get("kind", "passenger")
        from empyre.ship import lib as ship_lib

        result = ship_lib.buyship(self.args, moniker, ship_kind)
        return result

    async def _handle_sail_ship(
        self, session_id: int, message: Dict[str, Any]
    ) -> Dict[str, Any]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        ship_id = message.get("ship_id")
        destination = message.get("destination")

        if not ship_id or not destination:
            return {
                "type": "error",
                "code": "invalid_request",
                "message": "ship_id and destination required",
            }

        from empyre.ship import lib as ship_lib

        result = ship_lib.sailship(self.args, moniker, ship_id, destination)
        return result


class TownServiceHandler(BaseService):
    """Handle town management messages."""

    def __init__(self, args: Any, session_manager: SessionManager):
        super().__init__(args, session_manager)

    async def handle_message(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        msg_type = message.get("type")

        if msg_type == "list_towns":
            return await self._handle_list_towns(message)
        elif msg_type == "town_info":
            return await self._handle_town_info(message)
        elif msg_type == "town_tax":
            return await self._handle_town_tax(id(websocket), message)
        elif msg_type == "recruit_soldiers":
            return await self._handle_recruit_soldiers(id(websocket), message)

        return None

    async def _handle_list_towns(self, message: Dict[str, Any]) -> Dict[str, Any]:
        island_moniker = message.get("island_moniker", "")
        from empyre.town import lib as town_lib

        towns = town_lib.listtowns(self.args, island_moniker)
        return {"type": "town_list", "towns": towns}

    async def _handle_town_info(self, message: Dict[str, Any]) -> Dict[str, Any]:
        town_name = message.get("name")
        if not town_name:
            return {
                "type": "error",
                "code": "invalid_request",
                "message": "town name required",
            }

        from empyre.town import lib as town_lib

        town = town_lib.gettown(self.args, town_name)
        if town:
            return {"type": "town_info", "town": town}

        return {"type": "error", "code": "not_found", "message": "Town not found"}

    async def _handle_town_tax(
        self, session_id: int, message: Dict[str, Any]
    ) -> Dict[str, Any]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        town_name = message.get("town")
        rate = message.get("rate")

        if not town_name or rate is None:
            return {
                "type": "error",
                "code": "invalid_request",
                "message": "town and rate required",
            }

        from empyre.town import changetaxrate

        result = changetaxrate.changetaxrate(self.args, moniker, town_name, rate)
        return result

    async def _handle_recruit_soldiers(
        self, session_id: int, message: Dict[str, Any]
    ) -> Dict[str, Any]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        town_name = message.get("town")
        amount = message.get("amount", 0)

        if not town_name or amount <= 0:
            return {
                "type": "error",
                "code": "invalid_request",
                "message": "town and amount required",
            }

        from empyre.town import trainsoldiers

        result = trainsoldiers.trainsoldiers(self.args, moniker, town_name, amount)
        return result


class MarketServiceHandler(BaseService):
    """Handle market trading messages."""

    def __init__(self, args: Any, session_manager: SessionManager):
        super().__init__(args, session_manager)

    async def handle_message(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        msg_type = message.get("type")

        if msg_type == "market_prices":
            return await self._handle_market_prices(id(websocket), message)
        elif msg_type == "buy_resource":
            return await self._handle_buy_resource(id(websocket), message)
        elif msg_type == "sell_resource":
            return await self._handle_sell_resource(id(websocket), message)

        return None

    async def _handle_market_prices(self, session_id: int, message: Dict[str, Any]) -> Dict[str, Any]:
        """The market's prices for the caller: each trade at the caller's own holding, as the market menu shows them."""
        from empyre import market

        from empyre import player as player_module

        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}
        caller = player_module.load(self.args, moniker)
        holdings = {name: int((res or {}).get("value", 0) or 0) for name, res in (caller.resources or {}).items()}
        prices = market.getprices(self.args, holdings=holdings)
        return {"type": "market_prices", "prices": prices}

    async def _handle_buy_resource(
        self, session_id: int, message: Dict[str, Any]
    ) -> Dict[str, Any]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        resource = message.get("resource")
        quantity = message.get("quantity", 0)

        if not resource or quantity <= 0:
            return {
                "type": "error",
                "code": "invalid_request",
                "message": "resource and quantity required",
            }

        from empyre import market

        result = market.buy(self.args, moniker, resource, quantity)
        return result

    async def _handle_sell_resource(
        self, session_id: int, message: Dict[str, Any]
    ) -> Dict[str, Any]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        resource = message.get("resource")
        quantity = message.get("quantity", 0)

        if not resource or quantity <= 0:
            return {
                "type": "error",
                "code": "invalid_request",
                "message": "resource and quantity required",
            }

        from empyre import market

        result = market.sell(self.args, moniker, resource, quantity)
        return result


class ChatServiceHandler(BaseService):
    """Handle chat messages."""

    async def handle_message(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        msg_type = message.get("type")

        if msg_type in ("chat_island", "chat_global", "emote"):
            return await self._handle_chat(id(websocket), msg_type, message)

        return None

    async def _handle_chat(
        self, session_id: int, msg_type: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        chat_msg = message.get("message", "")

        if msg_type == "chat_island":
            island_moniker = self.sessions.get_island_moniker(session_id)
            if not island_moniker:
                return {"type": "error", "code": "not_at_island"}

            return {
                "type": "chat_message",
                "from_moniker": moniker,
                "message": chat_msg,
                "scope": "island",
                "moniker": island_moniker,
                "timestamp": datetime.utcnow().isoformat(),
            }

        elif msg_type == "chat_global":
            return {
                "type": "chat_message",
                "from_moniker": moniker,
                "message": chat_msg,
                "scope": "global",
                "timestamp": datetime.utcnow().isoformat(),
            }

        elif msg_type == "emote":
            island_moniker = self.sessions.get_island_moniker(session_id)
            return {
                "type": "chat_message",
                "from_moniker": moniker,
                "message": chat_msg,
                "scope": "island" if island_moniker else "global",
                "moniker": island_moniker,
                "timestamp": datetime.utcnow().isoformat(),
            }

        return None


class ChannelServiceHandler(BaseService):
    """Handle channel subscription messages."""

    def __init__(
        self,
        args: Any,
        session_manager: SessionManager,
        channel_state: ChannelState,
        server: Any,
    ):
        super().__init__(args, session_manager)
        self.channel_state = channel_state
        self._server = server

    async def handle_message(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        msg_type = message.get("type")

        if msg_type == "subscribe_channel":
            return await self._handle_subscribe(id(websocket), message)
        elif msg_type == "unsubscribe_channel":
            return await self._handle_unsubscribe(id(websocket), message)
        elif msg_type == "get_subscriptions":
            return await self._handle_get_subscriptions(id(websocket))

        return None

    async def _handle_subscribe(
        self, session_id: int, message: Dict[str, Any]
    ) -> Dict[str, Any]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        channel = message.get("channel", "").strip()
        if not channel:
            return {
                "type": "error",
                "code": "invalid_request",
                "message": "channel required",
            }

        channel_subscribe(self.channel_state, session_id, channel)

        return {
            "type": "subscribed",
            "channel": channel,
            "message": f"Subscribed to {channel}",
        }

    async def _handle_unsubscribe(
        self, session_id: int, message: Dict[str, Any]
    ) -> Dict[str, Any]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        channel = message.get("channel", "").strip()
        if not channel:
            return {
                "type": "error",
                "code": "invalid_request",
                "message": "channel required",
            }

        channel_unsubscribe(self.channel_state, session_id, channel)

        return {
            "type": "unsubscribed",
            "channel": channel,
            "message": f"Unsubscribed from {channel}",
        }

    async def _handle_get_subscriptions(self, session_id: int) -> Dict[str, Any]:
        moniker = self.sessions.get_moniker(session_id)
        if not moniker:
            return {"type": "error", "code": "not_authenticated"}

        channels = channel_get_session_channels(self.channel_state, session_id)

        return {
            "type": "subscriptions",
            "channels": list(channels),
        }


class BankServiceHandler(BaseService):
    """Handle bank management messages.

    Ledger operations (balance, add, remove, history) go through bbsengine6's BankService. Every error is the
    standard ``{type: "error", code, message, recoverable}`` envelope. Add is sysop-only; balance, remove and
    history are owner-or-sysop. Ledger exceptions become ``database_error`` (recoverable).
    """

    def __init__(self, args: Any, session_manager: SessionManager):
        super().__init__(args, session_manager)
        from bbsengine6 import bank

        self.bank_service = bank.BankService(args)

    async def handle_message(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        msg_type = message.get("type")
        session_id = id(websocket)

        if msg_type == "bank_balance":
            return await self._handle_balance(session_id, message)
        elif msg_type == "bank_add":
            return await self._handle_add(session_id, message)
        elif msg_type == "bank_remove":
            return self._handle_remove(session_id, message)
        elif msg_type == "bank_history":
            return self._handle_history(session_id, message)

        return None

    @staticmethod
    def _error(code: str, message: str, recoverable: bool) -> Dict[str, Any]:
        return {"type": "error", "code": code, "message": message, "recoverable": recoverable}

    def _session(self, session_id: int) -> Optional[Dict[str, Any]]:
        return self.sessions.get_session(session_id)

    def _require_session(self, session_id: int) -> Any:
        session = self._session(session_id)
        if not session:
            return self._error("not_authenticated", "Sign in first", True)
        return session

    def _is_sysop(self, session: Dict[str, Any]) -> bool:
        return bool(session.get("is_sysop", False))

    def _may_act_for(self, session: Dict[str, Any], moniker: str) -> bool:
        """Owner-or-sysop: a session may act on its own account, or any account if it is sysop."""
        return self._is_sysop(session) or (session.get("moniker") or "").lower() == moniker.lower()

    async def _handle_balance(self, session_id: int, message: Dict[str, Any]) -> Dict[str, Any]:
        session = self._require_session(session_id)
        if isinstance(session, dict) and session.get("type") == "error":
            return session

        moniker = message.get("moniker") or session.get("moniker")
        if not moniker:
            return self._error("invalid_request", "moniker required", False)
        if not self._may_act_for(session, moniker):
            return self._error("forbidden", "Only the account owner or a sysop can read this balance", False)

        try:
            balance = self.bank_service.get_balance(moniker)
        except Exception as exc:
            return self._error("database_error", str(exc), True)

        return {
            "type": "bank_balance",
            "moniker": moniker,
            "balance": balance,
            "is_sysop": self._is_sysop(session),
        }

    async def _handle_add(self, session_id: int, message: Dict[str, Any]) -> Dict[str, Any]:
        session = self._require_session(session_id)
        if isinstance(session, dict) and session.get("type") == "error":
            return session
        if not self._is_sysop(session):
            return self._error("forbidden", "Only a sysop can add funds", False)

        moniker = message.get("moniker")
        if not moniker:
            return self._error("invalid_request", "moniker required", False)

        amount = message.get("amount", 0)
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            return self._error("invalid_request", "amount must be a positive whole number", False)
        description = message.get("description", "deposit")

        try:
            result = self.bank_service.add_funds(
                moniker,
                amount,
                transaction_type="deposit",
                description=description,
            )
        except Exception as exc:
            return self._error("database_error", str(exc), True)

        if not result.get("success"):
            return self._error("add_failed", result.get("message", ""), True)
        return {
            "type": "bank_added",
            "moniker": moniker,
            "amount": amount,
            "new_balance": result.get("new_balance"),
            "is_sysop": True,
        }

    def _handle_remove(self, session_id: int, message: Dict[str, Any]) -> Dict[str, Any]:
        session = self._require_session(session_id)
        if isinstance(session, dict) and session.get("type") == "error":
            return session

        moniker = message.get("moniker") or session.get("moniker")
        if not moniker:
            return self._error("invalid_request", "moniker required", False)
        if not self._may_act_for(session, moniker):
            return self._error("forbidden", "Only the account owner or a sysop can remove funds", False)

        amount = message.get("amount", 0)
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            return self._error("invalid_request", "amount must be a positive whole number", False)
        description = message.get("description", "withdrawal")

        try:
            result = self.bank_service.remove_funds(
                moniker,
                amount,
                transaction_type="withdrawal",
                description=description,
            )
        except Exception as exc:
            return self._error("database_error", str(exc), True)

        if not result.get("success"):
            message_text = result.get("message", "")
            if "insufficient" in message_text.lower():
                return self._error("insufficient_funds", message_text, True)
            return self._error("remove_failed", message_text, True)
        return {
            "type": "bank_removed",
            "moniker": moniker,
            "amount": amount,
            "new_balance": result.get("new_balance"),
            "is_sysop": self._is_sysop(session),
        }

    def _handle_history(self, session_id: int, message: Dict[str, Any]) -> Dict[str, Any]:
        session = self._require_session(session_id)
        if isinstance(session, dict) and session.get("type") == "error":
            return session

        moniker = message.get("moniker") or session.get("moniker")
        if not moniker:
            return self._error("invalid_request", "moniker required", False)
        if not self._may_act_for(session, moniker):
            return self._error("forbidden", "Only the account owner or a sysop can read this history", False)

        limit = message.get("limit", 50)
        try:
            history = self.bank_service.get_history(moniker, limit)
        except Exception as exc:
            return self._error("database_error", str(exc), True)

        return {
            "type": "bank_history",
            "moniker": moniker,
            "transactions": history,
            "is_sysop": self._is_sysop(session),
        }


class PlayerServiceHandler(BaseService):
    """Serve empyre player data over the wire: empyre_player_load, empyre_player_info, empyre_player_history.

    Reads go through EmpyrePlayerService (bed when reachable, the local database otherwise). Every error is the
    standard ``{type: "error", code, message, recoverable}`` envelope. Players may read their own data; a sysop may
    read anyone's. Replies are ``empyre_player_*_result``.
    """

    def __init__(self, args: Any, session_manager: SessionManager, *, player_service: Any = None):
        super().__init__(args, session_manager)
        if player_service is None:
            from empyre.services import EmpyrePlayerService

            player_service = EmpyrePlayerService(args)
        self.player_service = player_service

    async def handle_message(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        msg_type = message.get("type")
        session_id = id(websocket)

        if msg_type == "empyre_player_load":
            return await self._handle_load(session_id, message)
        elif msg_type == "empyre_player_info":
            return self._handle_info(session_id, message)
        elif msg_type == "empyre_player_history":
            return self._handle_history(session_id, message)

        return None

    @staticmethod
    def _error(code: str, message: str, recoverable: bool) -> Dict[str, Any]:
        return {"type": "error", "code": code, "message": message, "recoverable": recoverable}

    def _gate(self, session_id: int, message: Dict[str, Any]):
        """Return (moniker, is_sysop) for an authorised read, or an error envelope."""
        session = self.sessions.get_session(session_id)
        if not session:
            return self._error("not_authenticated", "Sign in first", True)
        moniker = message.get("moniker") or session.get("moniker")
        if not moniker:
            return self._error("invalid_request", "moniker required", False)
        is_sysop = bool(session.get("is_sysop", False))
        own = (session.get("moniker") or "").lower() == moniker.lower()
        if not (own or is_sysop):
            return self._error("forbidden", "Only the player or a sysop can read this", False)
        return moniker, is_sysop

    async def _handle_load(self, session_id: int, message: Dict[str, Any]) -> Dict[str, Any]:
        from empyre.services import EmpyrePlayerServiceUnavailable

        gate = self._gate(session_id, message)
        if isinstance(gate, dict):
            return gate
        moniker, is_sysop = gate

        try:
            player = await self._load(moniker)
        except EmpyrePlayerServiceUnavailable as exc:
            return self._error("bed_unavailable", str(exc), True)
        if player is None:
            return self._error("player_not_found", f"No player {moniker}", False)

        return {
            "type": "empyre_player_load_result",
            "moniker": moniker,
            "is_sysop": is_sysop,
            "player": self._summary(player),
        }

    async def _load(self, moniker: str) -> Any:
        """EmpyrePlayerService.load is synchronous; run it in a worker thread so bed calls do not block the loop."""
        import asyncio

        return await asyncio.to_thread(self.player_service.load, moniker)

    def _handle_info(self, session_id: int, message: Dict[str, Any]) -> Dict[str, Any]:
        from empyre.services import EmpyrePlayerServiceUnavailable

        gate = self._gate(session_id, message)
        if isinstance(gate, dict):
            return gate
        moniker, is_sysop = gate

        try:
            profile = self.player_service.get_profile(moniker)
        except EmpyrePlayerServiceUnavailable as exc:
            return self._error("bed_unavailable", str(exc), True)
        if profile is None:
            return self._error("player_not_found", f"No player {moniker}", False)

        return {
            "type": "empyre_player_info_result",
            "moniker": moniker,
            "is_sysop": is_sysop,
            "player": profile,
        }

    def _handle_history(self, session_id: int, message: Dict[str, Any]) -> Dict[str, Any]:
        from empyre.services import EmpyrePlayerServiceUnavailable

        gate = self._gate(session_id, message)
        if isinstance(gate, dict):
            return gate
        moniker, is_sysop = gate

        limit = message.get("limit", 50)
        try:
            transactions = self.player_service.get_history(moniker, limit)
        except EmpyrePlayerServiceUnavailable as exc:
            return self._error("bed_unavailable", str(exc), True)

        return {
            "type": "empyre_player_history_result",
            "moniker": moniker,
            "is_sysop": is_sysop,
            "transactions": transactions,
        }

    @staticmethod
    def _summary(player: Any) -> Dict[str, Any]:
        """The fields a client may see for a loaded player."""
        return {
            "moniker": getattr(player, "moniker", None),
            "membermoniker": getattr(player, "membermoniker", None),
            "turncount": getattr(player, "turncount", 0),
            "land": getattr(player, "land", 0),
            "coins": getattr(player, "coins", 0),
        }


class MessageRouter:
    """
    Main message handler that coordinates all empyre services.
    Handles broadcasting and session lifecycle.
    """

    def __init__(
        self,
        args: Any,
        channel_state: Optional[ChannelState] = None,
        server: Any = None,
    ) -> None:
        self.args = args
        self.sessions = EmpyreSessionManager()
        # Accept shared channel state from caller (typically BED) so
        # that server.publish(...) and ChannelServiceHandler see the
        # same subscriptions.
        self.channel_state = (
            channel_state if channel_state is not None else ChannelState()
        )
        self.server = server

        self.auth_service = AuthService(args, self.sessions, self.channel_state)
        self.member_service = MemberServiceHandler(args, self.sessions)
        self.player_service = PlayerServiceHandler(args, self.sessions)
        self.island_service = IslandServiceHandler(
            args, self.sessions, self.channel_state
        )
        self.ship_service = ShipServiceHandler(args, self.sessions, self.channel_state)
        self.town_service = TownServiceHandler(args, self.sessions)
        self.market_service = MarketServiceHandler(args, self.sessions)
        self.chat_service = ChatServiceHandler(args, self.sessions)
        self.bank_service = BankServiceHandler(args, self.sessions)
        self.channel_service: Optional[ChannelServiceHandler] = None

    def register_all(self, server: Any) -> None:
        """Register all services with the WebSocketServer."""
        server.register_service(self.auth_service, ["auth", "ping"])
        server.register_service(
            self.player_service,
            [
                "empyre_player_load",
                "empyre_player_info",
                "empyre_player_history",
            ],
        )
        server.register_service(
            self.member_service,
            [
                "member_profile",
                "member_tier",
                "member_referral_code",
                "member_referrals",
            ],
        )
        server.register_service(
            self.island_service,
            [
                "list_islands",
                "join_island",
                "leave_island",
                "island_info",
                "list_colonies",
            ],
        )
        server.register_service(
            self.ship_service, ["list_ships", "ship_info", "buy_ship", "sail_ship"]
        )
        server.register_service(
            self.town_service,
            ["list_towns", "town_info", "town_tax", "recruit_soldiers"],
        )
        server.register_service(
            self.market_service, ["market_prices", "buy_resource", "sell_resource"]
        )
        server.register_service(
            self.chat_service, ["chat_island", "chat_global", "emote"]
        )
        server.register_service(
            self.bank_service,
            ["bank_balance", "bank_add", "bank_remove", "bank_history"],
        )

        self.channel_service = ChannelServiceHandler(
            self.args, self.sessions, self.channel_state, server
        )
        server.register_service(
            self.channel_service,
            ["subscribe_channel", "unsubscribe_channel", "get_subscriptions"],
        )

    async def handle_broadcast(
        self, server: Any, websocket: Any, path: str, message: Dict[str, Any]
    ) -> None:
        """Handle message that should be broadcast.

        News never travels here. A news entry is stored once per subscriber on empyre:news (global_channel), and bed's
        push delivers those rows, so a connected player gets each item exactly once. This live path carries player chat only.
        """
        msg_type = message.get("type")

        if msg_type == "chat_message":
            scope = message.get("scope", "global")
            island_moniker = message.get("moniker")

            if scope == "island" and island_moniker:
                await server.publish(f"empyre:island:{island_moniker}", message)
            else:
                await server.publish("empyre:news", message)

    def unregister_session(self, session_id: int) -> None:
        """Clean up session on disconnect."""
        channel_unsubscribe_all(self.channel_state, session_id)
        self.sessions.unregister_session(session_id)

# empyre _shop_trade as a thin caller

Depends on `bbsengine6/handbook/todo/shop-ensure-and-trade.md` (`shop.trade`, committed).

Design: bbsengine6 owns the shop's side (price under the stock lock, the moved-price refusal, the stock move). empyre
keeps the player's items (locked and moved by the caller) and the coin legs (`trade_core.transact` with a stock adapter
that moves nothing, so the stock moves once).

## Tests first

- [x] `_shop_trade` delegates the shop's side to bbsengine6 `trade.buy` / `trade.sell`
- [x] empyre does not read `shop.__shop_item` itself
- [x] a buy adds the items to the player; a sell takes them away (caught a real bug: the first thin caller gave nothing)
- [x] a moved price maps to the existing refusal shape (`price_changed`, `unit`)
- [x] an ordinary refusal maps without the price flag
- [x] the coin leg's stock adapter moves nothing

## Code

- [x] `_shop_trade` calls bbsengine6 trade; the item move is applied only after the shop side and coins succeed
- [x] `_NoStock`, `_refusal` added; the duplicated price query and `_Both` no longer used by the trade path
- [ ] remove `_Both` and `_ShopStock` if nothing else uses them (check before deleting)

## Not yet proven

- [ ] the live DB-backed Iron Works tests (price race, one transaction, generic db) have not run: zoid6test has no
      empyre schema and opencode is not a superuser. Run them once the DB is available.
- [ ] the bbsengine6 `sell` refusal when the shop's account cannot pay is enforced by the coin leg; confirm live.

## Verify

- [x] empyre suite: no new failures against captures/baseline-failures-pre-startup-fix.txt
- [ ] commit with explicit paths

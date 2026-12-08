# 01 Characterisation tests for trade()

Status: done. Depends on: nothing. Blocks: 04. Tests: `src/tests/test_trade_characterisation.py` (20 passing on the unchanged code).

Pin today's behaviour of `empyre.lib.trade` before anything moves. These tests must pass on the unchanged code.

## Cases

- [x] Buy: coins charged, stock increases, the bank debit is `remove_funds` with `transaction_type="purchase"`.
- [x] Sell: stock decreases, the bank credit is `add_funds` with `transaction_type="sale"`.
- [x] Fee: with `trade_fee` set, the buy debit and the sell credit are reduced by the fee percentage, rounded down.
- [x] Insufficient coins on buy: refused with the "you need N more coins" message; nothing changes.
- [x] Quantity greater than held on sell: refused; nothing changes.
- [x] Bank refuses a buy: the stock is put back; the loop continues.
- [x] Bank refuses a sell: the stock is put back; the loop continues.
- [x] Bank raises on a buy: the stock is put back and the error propagates.
- [x] `[E]dit` by a sysop: the resource is set to the typed value.
- [x] `[E]dit` by a non-sysop: the `E` key is not offered.
- [x] `[C]ontinue` ends the loop without any bank call.

## Callers, each with one scenario

- [x] Market (`market.py`).
- [x] Dock, navigators (`dock.py`).
- [x] Dock, shipyards (`dock.py`).
- [x] Ship (`ship/main.py`) and shipyard (`ship/lib.py`), shipyards.
- [x] Realtor (`town/realtorsadvice.py`).
- [x] Investments (`investments.py`).
- [x] Harvest (`harvest.py`).

## Method

- Drive `trade()` with `io.inputchar` and `io.inputinteger` patched to a scripted sequence.
- Patch `bank.BankService` with a recording fake; assert the calls and their arguments.
- A player object with real resource values, so `getresource` behaves as in play.

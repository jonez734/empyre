# 01 Characterisation tests for trade()

Status: open. Depends on: nothing. Blocks: 04.

Pin today's behaviour of `empyre.lib.trade` before anything moves. These tests must pass on the unchanged code.

## Cases

- [ ] Buy: coins charged, stock increases, the bank debit is `remove_funds` with `transaction_type="purchase"`.
- [ ] Sell: stock decreases, the bank credit is `add_funds` with `transaction_type="sale"`.
- [ ] Fee: with `trade_fee` set, the buy debit and the sell credit are reduced by the fee percentage, rounded down.
- [ ] Insufficient coins on buy: refused with the "you need N more coins" message; nothing changes.
- [ ] Quantity greater than held on sell: refused; nothing changes.
- [ ] Bank refuses a buy: the stock is put back; the loop continues.
- [ ] Bank refuses a sell: the stock is put back; the loop continues.
- [ ] Bank raises on a buy: the stock is put back and the error propagates.
- [ ] `[E]dit` by a sysop: the resource is set to the typed value.
- [ ] `[E]dit` by a non-sysop: the `E` key is not offered.
- [ ] `[C]ontinue` ends the loop without any bank call.

## Callers, each with one scenario

- [ ] Market (`market.py`).
- [ ] Dock, navigators (`dock.py`).
- [ ] Dock, shipyards (`dock.py`).
- [ ] Ship (`ship/main.py`) and shipyard (`ship/lib.py`), shipyards.
- [ ] Realtor (`town/realtorsadvice.py`).
- [ ] Investments (`investments.py`).
- [ ] Harvest (`harvest.py`).

## Method

- Drive `trade()` with `io.inputchar` and `io.inputinteger` patched to a scripted sequence.
- Patch `bank.BankService` with a recording fake; assert the calls and their arguments.
- A player object with real resource values, so `getresource` behaves as in play.

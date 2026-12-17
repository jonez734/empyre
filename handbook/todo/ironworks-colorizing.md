# colorizing ironworks output

Prompts use `{promptcolor}` for the text and `{inputcolor}` for the typed answer, and `{optioncolor}` for the choices.
Reference: `town/ironworks/main.py` (the shop prompt) and bbsengine6 `shop/office.py` (the restock prompts).

## Done

- [x] the shop choice prompt: `{promptcolor}ironworks [{optioncolor}letters{promptcolor}]: {inputcolor}`.
- [x] the confirm prompt: `{promptcolor}Confirm? [{optioncolor}(Y)N{promptcolor}]`.
- [x] the office restock prompts use the colour codes, with the shop and item names in `{valuecolor}` (bbsengine6 office.py,
      kept on purpose).

## Open

- [ ] every other Iron Works prompt (buy, sell, list, and item completion in `main.py`): audit for plain text and add
       `{promptcolor}` / `{inputcolor}`. `service.py` remains UI-neutral.
- [ ] the help line and `show_help` output: confirm each letter uses `{optioncolor}` like the town help does.

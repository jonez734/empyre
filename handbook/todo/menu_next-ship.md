# Ship action menu -> menu_next listbox

Status: implementation complete. The Ship action menu is a `menu_next` listbox consumer.

## Contract

- `L`, `U`, `M`, `S`, and `I` dispatch Load, Unload, Moniker, Sail, and Go ashore.
- `X`/`x` cancel the Listbox and select the declared `X` default action; Escape does the same. `Q` remains a direct alias.
- The visible X row can also be selected with navigation and Enter.
- The Ship action Listbox opts into `drawshadow=True`; the frame remains enabled and the default shadow offset is left/bottom.
- Options and labels come from `ship_menu_options()`. The listbox shows both the key and label; one-letter shortcuts
  remain available alongside arrow/Enter selection.
- The action loop remains in `ship/main.py`; individual ship operations keep their existing modules.

## Verification

- `test_ship_menu_options.py` pins the option set and listbox mode.
- `test_ship_menu_characterise.py` pins X/Q exit, Load, Unload, Sail, rename, and unknown-key behavior.
- `bbsengine6/py/tests/test_menu_next_listbox.py` pins shared listbox selection, aliases, visibility, and cancellation.

## Remaining live check

- [ ] In a connected terminal session, verify the listbox rendering/navigation and the go-ashore option while docked and
      undocked.

Source: `src/empyre/ship/main.py`.

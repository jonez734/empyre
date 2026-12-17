# shortest unique item moniker

Status: complete. Exact item names win over longer-prefix matches and are
confirmed before continuing; a non-exact prefix must be unique or the prompt
shows the matching choices.

- items:
  * cannon
  * cannonballs
  * ship
  * shipyards

- if player enters cannon, the shop should pick "cannon" and prompt if it is
  correct.

- if player enters ship, prompt if 'ship' is correct (since the other option
  is 'shipyards')

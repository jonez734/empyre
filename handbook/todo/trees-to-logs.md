# Trees to logs (deferred)

Status: deferred, from `sawmill.md`. Logs (timber) are the sawmill's input, bought from the market. Nothing creates logs yet.

Facts:
- `www/handbook/README.md`: "where does lumber come from? islands have specific number of trees, after trees are gone, done.
  no more lumber. plant trees?"
- The market starts with 1,000 timber (`market.seed.timber`); that is the only log stock today.

- [ ] Decide the source: a fixed tree count per island, cut into logs over time, or a rate per turn.
- [ ] Decide where cut logs go: the island's timber, which the market buys from, or the market directly.
- [ ] Decide whether a tree count runs out, and what happens when it does (no more logs; the sawmill stops).
- [ ] Decide whether trees can be replanted.
- [ ] Full empyre suite before the commit.

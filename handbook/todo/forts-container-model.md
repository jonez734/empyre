# Forts as containers of the island's possessions (deferred)

Status: deferred pending the build of island tax (`island-tax.md`). Decision recorded; not built.

## Decision

The archive's model: "Your forts hold all your island's possessions (equally)" (`empire docs.txt`, building
forts). Each fort holds `1/forts` of the island's stock (serfs, grain, cannons, horses, timber, exports, spices,
gold). Our code keeps stock on the island row and divides it only when a win happens.

## Why deferred

Unpaid island tax destroys a fort (`empire docs.txt:130-132`). That loss needs the stock held in forts to be
redistributed, which depends on the tax being built first.

## To do when island tax is built

- [ ] Move each island's stock onto its forts, `1/forts` each, in `empyre.__fort.resources`.
- [ ] A won attack takes the stock of the fort destroyed (its own share), not `item // forts` of the island row.
- [ ] Unpaid island tax removes one fort (`empire docs.txt:130-132`), with its share.
- [ ] Tests: stock conserved across fort build, win and tax loss.

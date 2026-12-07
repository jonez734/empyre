"""Per-island census for the end of turn report (handbook/todo/island-census.md).

Pure functions: no database, no I/O. The archive's island formulas (mdl.emp.delx1.txt:51090-51100):

    births  z(4) = int(rnd(1) * (x(20) / 12) + 10)
    deaths  z(2) = int(rnd(1) * (x(20) / 12) + 10)

Islands have no immigration and no starvation in the census. Captured serfs (enemy-island wins) and colony serfs
(the lost-colony outcome, isle3) are separate lines, not births.
"""

from empyre.dice import fraction_of_one

# Archive: the serf need is five bushels a serf (x(19)*5, mdl.emp.delx1.txt:50940).
BUSHELS_PER_SERF = 5


def serf_need(serfs: int) -> int:
    """Bushels the serfs need this turn (archive pr = x(19)*5)."""
    return serfs * BUSHELS_PER_SERF


def mainland_starved(serfs: int, given: int) -> int:
    """Serfs who starve from underfeeding (archive mdl.emp.delx1.txt:51040-51045).

    With grain at or above the need, nobody starves. Below it, starved is
    int((need - given) / 5) - int(rnd(1) * (need - given) / 5 + 30), floored at 0.
    """
    need = serf_need(serfs)
    if given >= need:
        return 0
    short = need - given
    starved = int(short / 5) - int(fraction_of_one() * short / 5 + 30)
    return max(0, starved)


def mainland_net(serfs: int, given: int) -> dict:
    """The mainland census for the turn (archive z(1) to z(6), and the end serf count).

    births z(3), immigration z(5), starved j, natural deaths z(1). Net z(6) = births + immigration - starved - deaths.
    The end count is never negative.
    """
    births = int(fraction_of_one() * (serfs // 12) + 10)  # z(3)
    deaths = int(fraction_of_one() * (serfs // 10) + 30)  # z(1)
    immigration = int(fraction_of_one() * (serfs // 15) + 10)  # z(5)
    starved = mainland_starved(serfs, given)  # j
    net = births + immigration - starved - deaths
    end = max(0, serfs + net)
    return {
        "start": serfs,
        "births": births,
        "deaths": deaths,
        "immigration": immigration,
        "starved": starved,
        "net": net,
        "end": end,
    }


def island_births(serfs: int) -> int:
    """Newborn serfs on an island this turn (archive z(4))."""
    return int(fraction_of_one() * (serfs // 12) + 10)


def island_deaths(serfs: int) -> int:
    """Natural deaths on an island this turn (archive z(2))."""
    return int(fraction_of_one() * (serfs // 12) + 10)


def island_census(serfs: int, moniker: str = "", captured: int = 0, colony: int = 0) -> dict:
    """One island's census. Draws the births and deaths once; the caller decides what to store."""
    births = island_births(serfs)
    deaths = island_deaths(serfs)
    net = births - deaths
    return {
        "moniker": moniker,
        "start": serfs,
        "births": births,
        "deaths": deaths,
        "net": net,
        "captured": captured,
        "colony": colony,
        "end": serfs + births - deaths + captured + colony,
    }


def total(islands: list) -> dict | None:
    """Column sums across islands, or None when there are no islands."""
    if not islands:
        return None
    keys = ("start", "births", "deaths", "net", "captured", "colony", "end")
    summed = {k: sum(i[k] for i in islands) for k in keys}
    summed["moniker"] = "Total"
    return summed


def render(islands: list) -> list:
    """Report lines: each island's figures, then a total. Empty when the player has no islands."""
    if not islands:
        return []
    lines = []
    for island in islands:
        lines.append(island["moniker"])
        lines.append(f"  Serfs at start   {island['start']:>8n}")
        lines.append(f"  Newborn serfs    {island['births']:>8n}")
        lines.append(f"  Natural deaths   {island['deaths']:>8n}")
        lines.append(f"  Captured serfs   {island['captured']:>8n}")
        lines.append(f"  Colony serfs     {island['colony']:>8n}")
        lines.append(f"  Serfs at end     {island['end']:>8n}")
        lines.append("")
    t = total(islands)
    lines.append("Total")
    lines.append(f"  Serfs at start   {t['start']:>8n}")
    lines.append(f"  Newborn serfs    {t['births']:>8n}")
    lines.append(f"  Natural deaths   {t['deaths']:>8n}")
    lines.append(f"  Captured serfs   {t['captured']:>8n}")
    lines.append(f"  Colony serfs     {t['colony']:>8n}")
    lines.append(f"  Serfs at end     {t['end']:>8n}")
    return lines

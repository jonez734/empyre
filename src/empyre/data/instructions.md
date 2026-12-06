# Empyre II

*empyre - the "bbsengine" version (C) 2023*

Welcome to Empire II! This is Dirty Laundry's very own rendition of the famous online game Empire. It is one of the most professional and challenging versions available, and it will test even experienced players.

Both new players and veterans should read these docs completely. They cover the basic game play and all new or changed rules.

## The Object

The object of Empire II is to build your empire while destroying your opponents. Once you reach a certain level you will be declared KING.

- Only 30 players may play at one time. Positions are first come, first served.
- You receive a fixed number of turns per year. Each call to the game uses one turn. The game caps turns at 99 per year.

## Starting Out

All new players start with:

- 5,000 acres
- 2,000 serfs (approx.)
- 3 nobles
- 40 soldiers
- 20,000 bushels of grain
- 2 foundries
- 250,000 gold
- 50 horses (approx.)

Each player also starts with one island. Your island must be stocked, developed, and maintained during your reign.

Entering a `Y` at most prompts shows your current stats.

## Winning and Ranks

### Ranks

Your rank is set from your holdings and is shown as your title:

- **Lord** (rank 0): the starting rank.
- **Prince** (rank 1): enough markets, mills, foundries, shipyards, palaces, diplomats, nobles, and serfs.
- **King** (rank 2): a larger empire, with diplomats, more nobles, and a land-to-serf ratio above 10.5.
- **Emperor** (rank 3): the largest empire, with land not below the land:serf limit.

A rank change is announced when it happens, and the date of the change is recorded.

### Points

Points summarize your empire. They are computed from your holdings each time your stats update:

    points = int(acres/1000 + gold/100000 + palaces + nobles/10)
           + int(markets/10 + mills/10 + shipyards/10 + stables/10)
           + int(forts/10 + mainland serfs/1000 + island serfs/1000)

Each group is truncated separately. Palaces count as units.

### Winning

You win the empyre when your points reach **116** and you also meet every minimum below:

- 30,000 acres
- 9,000 mainland serfs
- 5,000 island serfs
- 250,000 gold
- 100 nobles
- 10 palace units (100%)
- 200 markets
- 200 mills
- 50 shipyards
- 50 forts

The first time you meet these conditions, your win is announced to all players. The game does not end. Other players may still attack you, the King.

*Correction:* earlier versions of these docs gave a point rating of 150 and 200 nobles for the win. The current rule is 116 points and 100 nobles.

## The Main Prompt

When you enter Empire II you arrive at the main prompt. You may enter up to this prompt without using a turn, even with no turns left. Pressing `Q` returns you to the BBS and keeps all stats as they were, including turns remaining.

- **News** (`N`): a record of the past two days' activity, including wins, losses, ransacks, kills, ships lost, and islands plundered.
- **List of Emperors** (`L`): every player with their land and points.
- **Your Stats** (`Y`): your current stats. Use this often, and at almost any prompt.
- **Quit** (`Q`): return to the BBS. `CTRL-D` from anywhere also returns you to the BBS and saves your stats.
- **Continue** (`C`): enter the game.

After continuing, you see your production for the turn. Production depends on your land, serfs, mills, and other holdings.

## Buying and Selling Land

Land prices change from turn to turn. If it is not an emergency, wait for a better price.

**Warning:** you must keep a land-to-serf ratio of at least 7:1, meaning at least one serf for every 7 acres. If you buy more land than your serfs can handle, you will lose your empire.

## Buying and Selling Grain

Grain prices also change from turn to turn. Make sure you have enough grain to support your empire this turn. Press `Y` to check your stats.

## Feeding Your Serfs

Supply your serfs with food. The figure shown is based on 5 bushels per serf. Pressing RETURN supplies the recommended amount.

Overfeeding usually grows your population. Underfeeding can reduce it, which helps when your population has grown too large. Extreme or repeated underfeeding causes the masses to plunder your empire, so underfeed in small amounts over several turns rather than one large famine.

## Feeding Your Armies

Armies require 8 bushels per soldier. If you cannot feed them the required amount, they go on strike for the rest of the turn. Underfeeding armies can also lose soldiers to the rebel forces.

## Status Report

After feeding, a status chart shows changes in your serf population and the new total. It also shows tax money earned this turn.

If you have forts on your island, you must pay island taxes now. Taxes are collected automatically. If you cannot pay the full amount, you lose one fort.

## The Investment Prompt

Replenish your empire here. There are nine items:

1. **Soldiers** at 20 gold each. You may buy up to 20 men per noble, or 40 men per foundry. Soldiers are your main defense and offense.
2. **Markets** at 1,000 gold each. A low-return investment that stimulates the economy and population.
3. **Mills** at 2,000 gold each. A low-return investment. Mills affect each year's harvest, and large harvests make mills pay better.
4. **Palace** at 10,000 gold per unit, up to 10 units. The palace pays no dividends, but each investment also gives you 1 noble and adds to your defenses.
5. **Foundries** at 7,000 gold each. Foundries let you grow your army: up to 40 soldiers per foundry, given enough nobles. Foundries also pay dividends each turn.
6. **Shipyards** at 8,000 gold each. A high-return investment, and needed to grow your fleet.
7. **Nobles** at 25,000 gold each. Nobles let you grow your army, up to 20 soldiers per noble.
8. **Ships** at 5,000 gold each. Ships carry people and goods to and from your island. Your ship count cannot exceed 1 ship per shipyard.
9. **Stables** at 10,000 gold each. Each stable holds up to 50 horses. Horses not kept in a stable can be stolen by rebel forces. Stables also return a profit each turn.

When all purchases are done, check your stats and select `0`. Then choose:

- `S`: sail to your island
- `V`: visit the dry dock
- `G`: go to the battlefields

`G` takes you straight to the attack prompt, skipping the dry dock and sailing.

`V` sends you to the dry dock without sailing first. Use it to sell any exports stored there. When done, or if you have none, you go to the attack prompt.

`S` is the important option. Your island produces money, but it must be managed and fortified over time.

## The Loading Docks

You load your ships here. There are two loading docks, one on the mainland and one on your island, and they differ in what they load.

- **Mainland:** grain, serfs, nobles (and their soldiers), navigators, and spices.
- **Island:** nobles and navigators load automatically. Soldiers load separately. You may also take grain, serfs, horses, and exports.

Each item takes up space. When you select an item, you see how much you have on board and the most you can load. Once loaded, an item cannot be removed. Ships cannot exceed 100% capacity.

- **Grain:** up to 1,000 bushels per ship. Bring grain to your island if it lacks enough to feed its people and animals. Bring surplus grain back to sell or feed mainland serfs.
- **Serfs:** up to 100 per ship. Watch your land-to-serf ratio when removing serfs from the mainland.
- **Nobles:** on the mainland, up to 5 per ship, each bringing 20 soldiers. Nobles protect ships from pirates and enemy islands. On the island they load automatically, and you may also load soldiers, up to 20 per noble. Leave enough behind to protect your island.
- **Navigators:** up to 100 per ship, at 2,000 gold each. Navigators lead ships safely to and from your island. Without them, ships blown off course may be lost forever. Put one on each ship.
- **Spices:** up to 100 tons per ship, bought only at the mainland dock at 1,000 gold per ton. Spices trade on the island for exports or timber.
- **Horses:** up to 100 per ship. Island dock only.
- **Exports:** up to 20 per ship. Island dock only.

## Beginning Your Voyage

Sailing is dangerous. Hurricanes, storms, and pirates are all possible. You may also reach an enemy island.

### Enemy Island

You have two options: attack the island, or continue your voyage.

- **Continue (`C`):** your navigators change course and sail you past the enemy to your destination.
- **Attack (`A`):** unless you have attacked before, you will not know the island's strength. Your nobles, ships, and soldiers set your strength. Forts, cannons, and island soldiers set the enemy's strength. An island with no forts cannot be attacked.

If you defeat the enemy, you destroy its fort and seize everything inside it: serfs, grain, cannons, horses, timber, exports, spices, and gold. If you lose, the damage depends on how badly the fort wrecks your ships. Losing the whole expedition is rare.

## At Your Island

On arrival you reach the trading prompt. Press `Y` at most prompts to see your stats.

### Trading

Trade spices for exports or timber:

- 3 spices per export
- 2 spices per timber

Unused spices, timber, and exports left on the island are saved for your next visit.

### Building Forts and Ships

- **Fort:** 5 tons of timber builds one fort and gives you 3 cannons. Forts hold all your island's possessions equally. Build several quickly to spread your goods in case the island is plundered.
- **Ship:** 3 tons of timber builds one ship. Building ships here avoids the shipyard limit on the mainland.

### Feeding Serfs, Armies, and Horses

Feeding on the island works like the mainland, with these differences:

- Serf population does not depend on the grain you give. Overfeeding gives no benefit. Underfeeding can cause severe losses.
- Underfeeding your armies loses some or all soldiers. Overfeeding gives no benefit.
- Horses are fed too. Underfeeding loses a random number of horses, which helps when the herd grows too large.

When you finish distributing grain, your stats are shown and your ships are loaded for the return trip.

## The Dry Dock

If you reach home with exports, or have exports stored in the dry dock, you can:

- **Barter (`B`):** risky. The market master may walk away at any time. Anything over 7,000 gold per export is a good price. When he offers one, choose `S` to sell. Choose `H` to hold the rest.
- **Sell (`S`):** sell any or all of your exports.
- **Hold (`H`):** keep exports in the dry dock until your next turn.

Holding costs 100 gold per ton.

## The Attack Prompt

Attack any other player, as long as you have not attacked them on a previous turn. Enter the player's number, or `?` for the list. Press `N` to read the news, which may be most useful here. Enter `0` to attack nobody.

## Rebel Forces

After choosing and verifying your opponent, you may be offered rebel forces. Rebels are soldiers who have turned against an emperor. Not every player has rebels. Recruited rebels come from your opponent and join your armies directly.

## The Battle Command Prompt

- **1 - Attack armies:** the core of the game. Your remaining men clash with your opponent's army. You always gain some land. Defeating the opponent gains more land than losing. Attacking a much weaker player can end in an ambush. Being attacked by a much stronger player means you ambush some of their armies. You may choose this option once per turn. If you take all of your opponent's land, you kill that player and seize what is left of their empire, including serfs, grain, gold, and nobles.

  Horses matter here. A soldier on a horse beats a foot soldier. Your men ride any horses you have on the mainland into battle. You can take only as many horses as you have men, and a horse is useless without a rider.

- **2 - Attack the palace:** attempt to destroy part of your opponent's palace. If they have none, you return to the Battle Command prompt. If you destroy part of the palace, you usually also find some of their gold, which you seize. You may attack the palace as often as you like, limited only by your army. Every attempt costs you men.

- **3 - Attack a noble:** ambush one of your opponent's nobles. Your armies suffer losses whether or not you succeed. Continue until your armies run out or the opponent runs out of nobles. A high land-to-noble ratio can make your armies refuse. Ambushed nobles join your empire, and this is the only effective way to shrink an opponent's army.

- **4 - Supply rebel troops:** sell your men to the rebels, who join your opponent's rebel forces. This lets several players gang up on a larger one. Rebels pay 15 gold per man.

- **5 - No attack:** leave the Battle Command prompt without attacking.

## Completing Your Turn

After the battle, results go to the news for all to see. Investment profits for the year are then added to your empire.

Next you see your stats and can replenish your troops. Soldier prices change from turn to turn.

*Tip:* buy soldiers here only when leaving the game, to protect your empire while you are away. If you will play another turn, buy them at the investment prompt when you return. They are usually cheaper, and you avoid feeding extra grain. If you are leaving, buy them at the offered price, if you can afford it.

With at least one turn remaining, you return to the start of the game. You may use all your turns in one call or split them up. With no turns left, you may leave a message for the next player: tips, info, threats, or promises. Pressing RETURN keeps the message unchanged.

## Quests

Quests are available from the quests menu. Each quest has a name and a brief description:

- **Raid the Pirate's Camp:** rid the kingdom of a band of pirates raiding the coast.
- **Mystery of the Haunted Cave:** search for wild horses and uncover the source of the ghostly sounds.
- **Rescue the Maiden's Sister:** find timber for forts and ships.
- **The Quest of the Gods:** end a terrible drought through prayer and sacrifice.
- **Eradicate the Evil Cult:** rid the kingdom of the Cult of the Goddess of Evil.
- **Search for the Island of Spice:** sail in search of a distant land rich in spices.
- **Quest for the Legendary Bird City:** search for a mystical city that may or may not exist.
- **Look for the Mountain-Side Ship:** investigate a ship reported at the base of a mountain.
- **Seek Arch-Mage Zircon's Help:** ask the arch-mage for aid. It is a gamble, and he may be enraged.

## Credits

Empire II (C) 1990 written by Steve Wagy.

The Dirty Laundry BBS, 912-953-2998, 2400/1200, 24 hours. Centerville, Georgia. Member of the Color 64 BBS Network.

Quests converted to Image BBS by Pinacolada. Ported to bbsengine by zoidtechnologies.com. Copyright (C) 2022 zoidtechnologies.com. All rights reserved.

Empyre is a meld of several versions of Empire, all available on various BBS systems over the years. Thanks to Ryan for his help with this program.

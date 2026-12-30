# Figures and classes

Every figure belongs to **exactly one class** and can be in a team **once**. The class is the hero slot of the game
(warrior, mage, ranger), so it also decides skills, weapons and base animations.

Terms used by the Hero Editor: **Standardheld** (standard hero) is the game's own hero, **Legende** (legend) a known
figure that can be picked ready-made, **Vorlage** (template) the body an own hero is built on.

Figure files are not part of this repository; you build them from your own game files (see
[hero-editor/README.md](hero-editor/README.md#build-figures-yourself)). The tables show the game tests of
2026-12-29/30 (Fornost, no enemies). "Controlled" = played as the hero you control. "OK" = the weapon stays in the hand
in the tested poses; cosmetic faults are listed on the right. "Last tested with an earlier build" = not repeated with
the final build. At level 1 the game lets a ranger hold no second one-handed weapon and a mage no one-handed weapon.

## Warrior (Krieger)

| Figure | Kind | Names | Controlled | Weapon types tested and result | Known issues |
|---|---|---|---|---|---|
| Farin | standard hero |  | yes | 2h axe, 2h sword, 1h, 1h + shield: OK |  |
| Gimli | legend |  | no | no record |  |
| Zwergen-Hauptmann | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | tiny black gaps in the skirt cloth on wide steps |
| Zwergen-Edelmann | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK |  |
| Frodo | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | 2h weapons carried one-handed and low when relaxed; 1h + shield looks best; extra eyeballs seen before the eye fix, not re-checked |
| Bilbo | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | 2h weapons carried one-handed and low when relaxed; 1h + shield looks best; forearm covers the face in 2h blocks; crossbow on the back stands off |
| Hobbit | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | 2h weapons carried one-handed and low when relaxed; 1h + shield looks best; extra eyeballs seen before the eye fix, not re-checked |
| Ork | figure | Gothmog, Shagrat, Golfimbul | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK |  |
| Goblin | figure | Grishnakh, Snaga | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK; last tested with an earlier build |  |
| Azog | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield: OK; crossbow: usable | aiming camera shows his waist (too tall); right hand about 10 cm off the shaft end in the 2h axe block |
| Gundabad-Krieger | figure | Yazneg, Fimbul, Narzug | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK |  |
| Reiter-Hauptmann | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | collar gap when leaning forward |

## Mage (Magier)

| Figure | Kind | Names | Controlled | Weapon types tested and result | Known issues |
|---|---|---|---|---|---|
| Andriel | standard hero |  | yes | staff: OK |  |
| Gandalf | legend |  | no | no record |  |
| Radagast | figure |  | yes | two staves: OK | robe hides the feet and is stiff in attacks |
| Elrond | figure |  | yes | two staves: OK | smaller stiff cloth in block and aim |
| Arwen | figure |  | yes | two staves: OK; last tested with an earlier build | stiff sleeve drapes, two dark forehead marks and extra eyeballs seen with that build, not re-checked |
| Silanna | figure |  | yes | two staves: OK |  |
| Agandaur | figure |  | yes | two staves: OK; last tested with an earlier build |  |
| Hexenmeister | figure |  | yes | two staves: OK; last tested with an earlier build | robe flares wide when running |
| Beschwoerer | figure |  | yes | two staves: OK; last tested with an earlier build (the shipped plain model was load-tested again) | **known display fault**, see below |
| Ork-Schamane | figure | Ufthak, Muzgash | yes | two staves: OK | black patch at the shoulder seen from the side |

**Beschwoerer, known display fault:** he ships with the plain model. He is playable and loads reliably, but head and hood
sit far in front of the hunched body, and from behind he looks headless. Two corrected models crashed the game while
loading (he is the only figure with cloth simulation buffers).

## Ranger (Waldläufer)

| Figure | Kind | Names | Controlled | Weapon types tested and result | Known issues |
|---|---|---|---|---|---|
| Eradan | standard hero |  | yes | 2h sword, 1h: OK |  |
| Aragorn | legend |  | no | no record |  |
| Legolas | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK | hair recoloured blond (`tools/blond.py`) |
| Elladan | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK |  |
| Elrohir | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK |  |
| Uruk | figure | Ugluk, Mauhur, Lugdush | yes | 2h sword, 1h sword, 1h axe, bow: OK; 1h + shield: usable | shield sinks into the forearm |
| Uruk-Bogenschuetze | figure | Lurtz | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK |  |
| Bolg | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK | relaxed, the shield is mostly hidden in the forearm |
| Mordor-Ork | figure | Gorbag, Radbug, Lagduf | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK | black patch at the shoulder; white pixel edge on the loincloth (seen before the texture repair, not re-checked) |
| Dunkler Mensch | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK |  |
| Schwarzer Reiter | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK | horned helmet and fur cape, not a hooded rider |
| Untoter Krieger | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK | white pixel edge on the torn skirt (seen before the texture repair, not re-checked) |

## Telling the editor which class counts

The editor offers every folder `hero-editor/races/<warrior|mage|ranger>/<figure>/`. If the same folder name lies under
several classes, `hero-editor/races/classes.json` decides; without an entry the alphabetically first class wins. The file
matching the tables above (folder names must be spelled like this):

```json
{
  "Zwergen-Hauptmann": "warrior", "Zwergen-Edelmann": "warrior", "Frodo": "warrior", "Bilbo": "warrior",
  "Hobbit": "warrior", "Ork": "warrior", "Goblin": "warrior", "Azog": "warrior", "Gundabad-Krieger": "warrior",
  "Reiter-Hauptmann": "warrior",
  "Radagast": "mage", "Elrond": "mage", "Arwen": "mage", "Silanna": "mage", "Agandaur": "mage",
  "Hexenmeister": "mage", "Beschwoerer": "mage", "Ork-Schamane": "mage",
  "Legolas": "ranger", "Elladan": "ranger", "Elrohir": "ranger", "Uruk": "ranger", "Uruk-Bogenschuetze": "ranger",
  "Bolg": "ranger", "Mordor-Ork": "ranger", "Dunkler Mensch": "ranger", "Schwarzer Reiter": "ranger",
  "Untoter Krieger": "ranger"
}
```

The names of the table go into the `names` list of the figure's `race.json`.

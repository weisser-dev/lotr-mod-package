# Figures and classes

Every figure belongs to **exactly one class** and can be in a team **once**. The class is the hero slot of the game
(warrior, mage, ranger), so it also decides skills, weapons and base animations.

Terms used by the Hero Editor: **Standardheld** (standard hero) is the game's own hero, **Legende** (legend) a known
figure that can be picked ready-made, **Vorlage** (template) the body an own hero is built on.

Figure files are not part of this repository; you build them from your own game files (see
[hero-editor/README.md](hero-editor/README.md#build-figures-yourself)). The tables show the game tests of
2026-12-29/30 (Fornost, no enemies). "Controlled" = played as the hero you control. "OK" = the weapon stays in the hand
in the tested poses; cosmetic faults are listed on the right. At level 1 the game lets a ranger hold no second one-handed weapon and a mage no one-handed weapon;
both need skills and were not tested.

The hobbits now start with a short sword and a shield (`startItems`, new games only; the start gold and potions stay).

With two players on one screen some tall figures cover the crosshair when aiming; the rows below name the
[aim camera fix](hero-editor/README.md#build-figures-yourself) (step 14) and what was seen
([Two players on one screen](hero-editor/README.md#two-players-on-one-screen)).

## Warrior (Krieger)

| Figure | Kind | Names | Controlled | Weapon types tested and result | Known issues |
|---|---|---|---|---|---|
| Farin | standard hero |  | yes | 2h axe, 2h sword, 1h, 1h + shield: OK |  |
| Gimli | legend |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | dark patch at the thigh gone (trousers above the coat hem removed); lower legs and boots visible in dodge rolls; the menu preview still shows the old dark patches |
| Zwergen-Hauptmann | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | tiny black gaps in the skirt cloth on wide steps |
| Zwergen-Edelmann | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK |  |
| Frodo | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | 2h weapons carried one-handed and low when relaxed; 1h + shield looks best; starts with short sword + shield (seen) |
| Bilbo | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | 2h weapons carried one-handed and low when relaxed; 1h + shield looks best; forearm covers the face in 2h blocks; crossbow on the back stands off; starts with short sword + shield (seen) |
| Hobbit | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | 2h weapons carried one-handed and low when relaxed; 1h + shield looks best; starts with short sword + shield (seen) |
| Ork | figure | Gothmog, Shagrat, Golfimbul | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK |  |
| Goblin | figure | Grishnakh, Snaga | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | dark opening at the left shoulder in the 2h ready pose (not reproducible outside the game) |
| Azog | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield: OK; crossbow: usable | right hand about 10 cm off the shaft end in the 2h axe block; split screen: aim camera fix needed (35 cm sideways, 30 cm up), seen |
| Gundabad-Krieger | figure | Yazneg, Fimbul, Narzug | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK |  |
| Reiter-Hauptmann | figure |  | yes | 2h axe, 2h sword, 1h axe, 1h + shield, crossbow: OK | collar gap when leaning forward (not reproducible outside the game) |

## Mage (Magier)

| Figure | Kind | Names | Controlled | Weapon types tested and result | Known issues |
|---|---|---|---|---|---|
| Andriel | standard hero |  | yes | staff: OK |  |
| Gandalf | legend |  | yes | two staves: OK |  |
| Radagast | figure |  | yes | two staves: OK | robe hides the feet and is stiff in attacks |
| Elrond | figure |  | yes | two staves: OK | wide coat sides lift in light and heavy attacks; small bright spot on the back below the right shoulder |
| Arwen | figure |  | yes | two staves: OK | no feet below the hem when running, seen from behind (legs are hidden under the dress); short cloth pouch behind the forearm |
| Silanna | figure |  | yes | two staves: OK |  |
| Agandaur | figure |  | yes | two staves: OK |  |
| Hexenmeister | figure |  | yes | two staves: OK | robe flares wide when running |
| Ork-Schamane | figure | Ufthak, Muzgash | yes | two staves: OK | black shadow under the shoulder plate (painted in the game's own texture); split screen: aim camera 34 cm sideways, 30 cm up, seen |

## Ranger (Waldläufer)

| Figure | Kind | Names | Controlled | Weapon types tested and result | Known issues |
|---|---|---|---|---|---|
| Eradan | standard hero |  | yes | 2h sword, 1h: OK |  |
| Aragorn | legend |  | yes | 2h sword, 1h sword, 1h axe, bow: OK; 1h + shield: OK when relaxed, walking and running | combat poses with shield were mostly outside the picture (camera too close), no fault visible |
| Legolas | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK | hair recoloured blond (`tools/blond.py`) |
| Elladan | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK |  |
| Elrohir | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK |  |
| Uruk | figure | Ugluk, Mauhur, Lugdush | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK | split screen: aim camera 20 cm sideways, seen |
| Uruk-Bogenschuetze | figure | Lurtz | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK | aim camera 20 cm sideways like Uruk, not tried as a split-screen player |
| Bolg | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK | head above the picture edge when aiming; split screen: aim camera fix needed (30 cm sideways), seen |
| Mordor-Ork | figure | Gorbag, Radbug, Lagduf | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK | black shadow under the shoulder plate (painted in the game's own texture); split screen: aim camera 20 cm sideways, seen |
| Dunkler Mensch | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK |  |
| Schwarzer Reiter | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK | horned helmet and fur cape, not a hooded rider |
| Untoter Krieger | figure |  | yes | 2h sword, 1h sword, 1h axe, 1h + shield, bow: OK |  |

## Removed

- **Beschwoerer** (mage): head and hood sat far in front of the hunched body, and the corrected models crashed the game
  while loading.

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
  "Hexenmeister": "mage", "Ork-Schamane": "mage",
  "Legolas": "ranger", "Elladan": "ranger", "Elrohir": "ranger", "Uruk": "ranger", "Uruk-Bogenschuetze": "ranger",
  "Bolg": "ranger", "Mordor-Ork": "ranger", "Dunkler Mensch": "ranger", "Schwarzer Reiter": "ranger",
  "Untoter Krieger": "ranger"
}
```

The names of the table go into the `names` list of the figure's `race.json`.

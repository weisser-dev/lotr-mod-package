# Figures and classes

Every figure belongs to **exactly one class** and can be in a team **once**. The class is the hero slot of the game
(warrior, mage, ranger), so it also decides skills, weapons and base animations.

Terms used by the Hero Editor: **Standardheld** (standard hero) is the game's own hero, **Legende** (legend) a known
figure that can be picked ready-made, **Vorlage** (template) the body an own hero is built on.

Figure files are not part of this repository; you build them from your own game files (see
[hero-editor/README.md](hero-editor/README.md#build-figures-yourself)). "Tested in game": movement test in Fornost without enemies (stand, walk, attacks,
roll, run) without a crash; "controlled" = played once with the start weapons, "companion only" = so far only seen as an
AI companion, TODO = not recorded yet.

## Warrior (Krieger)

| Figure | Kind | Names | Tested in game | All weapon types |
|---|---|---|---|---|
| Farin | standard hero | | TODO | test running |
| Gimli | legend | | TODO | test running |
| Zwergen-Hauptmann | figure | | controlled, start weapons | test running |
| Zwergen-Edelmann | figure | | controlled, start weapons | test running |
| Frodo | figure | | controlled, start weapons | test running |
| Bilbo | figure | | controlled, start weapons | test running |
| Hobbit | figure | | controlled, start weapons | test running |
| Ork | figure | Gothmog, Shagrat, Golfimbul | controlled, start weapons | test running |
| Goblin | figure | Grishnakh, Snaga | companion only | test running |
| Azog | figure | | companion only | test running |
| Gundabad-Krieger | figure | Yazneg, Fimbul, Narzug | companion only | test running |
| Reiter-Hauptmann | figure | | companion only | test running |

## Mage (Magier)

| Figure | Kind | Names | Tested in game | All weapon types |
|---|---|---|---|---|
| Andriel | standard hero | | TODO | test running |
| Gandalf | legend | | TODO | test running |
| Radagast | figure | | companion only | test running |
| Elrond | figure | | controlled, start weapons | test running |
| Arwen | figure | | controlled, start weapons | test running |
| Silanna | figure | | companion only | test running |
| Agandaur | figure | | companion only | test running |
| Hexenmeister | figure | | controlled, start weapons | test running |
| Beschwoerer | figure | | companion only | test running |
| Ork-Schamane | figure | Ufthak, Muzgash | controlled, start weapons | test running |

## Ranger (Waldläufer)

| Figure | Kind | Names | Tested in game | All weapon types |
|---|---|---|---|---|
| Eradan | standard hero | | TODO | test running |
| Aragorn | legend | | TODO | test running |
| Legolas | figure | | controlled, start weapons | test running |
| Elladan | figure | | controlled, start weapons | test running |
| Elrohir | figure | | controlled, start weapons | test running |
| Uruk | figure | Ugluk, Mauhur, Lugdush | controlled, start weapons | test running |
| Uruk-Bogenschuetze | figure | Lurtz | controlled, start weapons | test running |
| Bolg | figure | | controlled, start weapons | test running |
| Mordor-Ork | figure | Gorbag, Radbug, Lagduf | controlled, start weapons | test running |
| Dunkler Mensch | figure | | controlled, start weapons | test running |
| Schwarzer Reiter | figure | | controlled, start weapons | test running |
| Untoter Krieger | figure | | controlled, start weapons | test running |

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

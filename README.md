# Biomotor Unitron (Kikou Seiki Unitron) — traduction française

**Biomotor Unitron** (Neo Geo Pocket Color, Yumekobo / SNK, 1999), entièrement en français : tous les
dialogues de la ville, de l'Arène et des donjons, les deux voix du ou de la partenaire, les combats, les pièces,
objets, monstres, attaques et techniques avec leurs descriptions, les menus de l'atelier et de la boutique,
l'aide, les options, la sauvegarde, le prologue et les fins, l'introduction et l'écran titre.

<p align="center">
  <img src="screenshots/titre.png" alt="Écran titre en français" width="240">
  <img src="screenshots/garage.png" alt="Dialogue au garage" width="240">
  <img src="screenshots/reglages.png" alt="Réglages de l'Unitron" width="240">
</p>

- **Partie 1 (français)** : jouer en français — le patch et comment l'appliquer.
- **Part 2 (English)** : the translation kit — tools and guide to translate the game into another language.

---

# Partie 1 — Jouer en français

## 1.1 Ce qu'il vous faut

Le patch : `patch/Biomotor_Unitron_FR_v1.0.ips`.

**Votre propre** copie de la cartouche **américaine / européenne**, non modifiée et sans en-tête. Aucune ROM
n'est fournie ici. Vérifiez-la :

| | ROM d'origine attendue |
|---|---|
| Nom (par exemple) | `Biomotor Unitron (USA, Europe).ngc` |
| Taille | 1 048 576 octets |
| CRC32 | `3807DF4F` |
| MD5 | `f4bbe8cf42074b75c8a911bf7b0562d5` |
| SHA-1 | `ff74d5877bf58164419710888923e46b9cfb415e` |

Le patch s'applique à la version **anglaise** (c'est elle qui sert de base technique), mais le texte a été
traduit depuis la version **japonaise**. Avec la ROM japonaise, une ROM déjà modifiée ou un autre dump, le
patch donnera un jeu cassé.

## 1.2 Méthode A — patch appliqué à la volée par l'émulateur

L'émulateur applique le patch en mémoire à chaque lancement : la ROM d'origine n'est **pas modifiée**.
Posez le fichier `.ips` à côté de la ROM, **sous le même nom**, puis lancez la ROM normalement :

```
Biomotor Unitron (USA, Europe).ngc
Biomotor Unitron (USA, Europe).ips
```

Ce patch **agrandit** la ROM (1 Mio → 2 Mio). En cas de souci avec l'application à la volée, utilisez la
méthode B.

## 1.3 Méthode B — créer une ROM française (console, ou tout autre émulateur)

Fabriquez une fois pour toutes une ROM patchée :

- avec un outil IPS courant : **Rom Patcher JS** (dans le navigateur), **Flips** ou **Lunar IPS** ;
  choisissez la ROM, puis le `.ips`, et enregistrez le résultat ;
- ou avec l'outil fourni (Python 3) :

  ```
  python tools/ips.py apply "Biomotor Unitron (USA, Europe).ngc" patch/Biomotor_Unitron_FR_v1.0.ips Biomotor_Unitron_FR.ngc
  ```

La ROM obtenue doit avoir ces empreintes, quel que soit l'outil :

| | ROM française obtenue |
|---|---|
| Taille | 2 097 152 octets |
| CRC32 | `8280D599` |
| SHA-1 | `693162ef571cb5074d0404518292e52097b0634b` |

## 1.4 Sauvegarde

La ROM française démarre **sans sauvegarde**. Le jeu d'origine enregistre sa partie à un endroit fixe de
la cartouche ; la ROM traduite étant deux fois plus grande, la sauvegarde est rangée à l'endroit
correspondant de la nouvelle taille. Une sauvegarde faite avec la version anglaise n'est pas reprise.

## 1.5 Ce qui a été vérifié, ce qui ne l'a pas été (v1.0)

Vérifié à l'émulateur : introduction et écran titre, menu principal, options, création du personnage
(pilote, partenaire, race, nom), prologue, ville (tous les lieux et habitants du début), garage (réglages,
développement, objets, pièces, accessoires, stats, échange, aide, sauvegarde et chargement, y compris après
redémarrage), boutique (achat), carte du monde, premier donjon (menu de camp, sortie), combats (attaque,
armes et coût en EP, objets, dégâts, victoire, gains), inscription à l'Arène et choix du rang. Les effets
chiffrés des accessoires et objets ont été vérifiés dans le code du jeu.

Tout le texte est contrôlé automatiquement (largeur et nombre de lignes de chaque boîte, place des menus,
caractères disponibles).

Pas encore vu à l'écran en situation : les combats de l'Arène, les donjons suivants, les boss et les fins
(leurs textes sont contrôlés automatiquement). Un retour est bienvenu si un texte déborde ou se coupe. La ROM n'a pas encore été essayée sur une
vraie console.

## 1.6 Choix de traduction

- Traduit depuis le **japonais** : la version anglaise résume, perd du contexte et a fusionné des répliques.
  On **adapte** plutôt qu'on ne traduit mot à mot : chaque réplique doit avoir du sens dite par ce
  personnage, dans son registre.
- Le ou la **partenaire** retrouve ses **deux voix** du japonais : répliques différentes selon que c'est un
  garçon ou une fille (l'anglais n'en gardait qu'une).
- Noms : orthographe anglaise officielle, sauf quand l'anglais avait renommé le personnage (**Jean**,
  **Sirius**, **Kalmia**) ; le robot noir s'appelle **Satanachia**. Rangs de l'Arène : Recrue, Vicomte,
  Marquis, Duc, Seigneur, Grand Maître, Maître des Maîtres.
- Noms d'objets et de pièces limités à **6 lettres** comme en anglais (abréviations listées dans
  `lang/fr/GLOSSAIRE.md`) ; les dialogues gardent le nom complet.
- Corrections par rapport à l'anglais : les objets à effet temporaire donnent **30 %** (et non 15 %), comme
  dans le japonais et dans le code du jeu.
- Lettres accentuées ajoutées à la police (é è ê ë à â ç î ï ô ù û œ É È Ê À Ç Ô). Images redessinées :
  « Il y a 199 ans », « Planète Elscea », « APPUYEZ SUR A ». Laissés tels quels : le logo et le nom
  de l'éditeur.

## 1.7 Crédits

- **Traduction française, lettres accentuées, images, outils** : **Tixul**, sous **licence MIT** (fichier
  `LICENSE`) pour les outils et les fichiers de traduction.
- *Biomotor Unitron* © 1999 Yumekobo / SNK. Ce projet de fans n'est ni affilié ni approuvé par les ayants
  droit. Il ne contient **ni ROM, ni BIOS, ni texte d'origine** : le patch ne contient que des octets
  modifiés, et le texte anglais ou japonais n'est obtenu qu'en l'extrayant de sa propre ROM.

---

# Part 2 — Translation kit (English)

Everything needed to translate the game into **another Latin-alphabet language**. You edit text files; the
tools rebuild the ROM (2 MiB, relocated strings, accented font, name tables, redrawn intro and title
lettering, moved save) and refuse to build while a rule is broken.

| Folder / file | Content |
|---|---|
| `lang/fr/` | the French translation (`lot_*.tsv`, `tables/`), style guide `CONSIGNES.md`, glossary `GLOSSAIRE.md` — use it as your template |
| `tools/` | extract the text, pair it with the Japanese text, check a translation, build the ROM and the IPS patch |
| `tools/data/` | addresses only: hand-checked English↔Japanese pairings, partner-variant sites |
| `patch/` | the released French patch |
| `screenshots/` | the screenshots shown at the top of this file |
| `FORMAT.md` | technical notes on the ROM: text, font, tables, images, saves (in French) |

## 2.1 Requirements
- Python 3.9 or later (no other package needed).
- The **US/Europe ROM** `Biomotor Unitron (USA, Europe).ngc` (hashes in section 1.1): the game is rebuilt
  from it. The build checks it and refuses any other file.
- To translate from the Japanese text (recommended), the **Japanese ROM** `Biomotor Unitron (Japan).ngc`.

## 2.2 Steps
1. **Extract and pair the text** from *your own* ROMs (it is not distributed):
   ```
   python tools/extraire.py "Biomotor Unitron (USA, Europe).ngc"
   python tools/apparier.py "Biomotor Unitron (USA, Europe).ngc" "Biomotor Unitron (Japan).ngc"
   python tools/lots.py "Biomotor Unitron (Japan).ngc"
   ```
   This writes `out/src/lot_NN.tsv` (`key · room · English · Japanese`), in script order.
2. **Copy** `lang/fr` to `lang/<code>` (e.g. `lang/es`) and translate the `lot_*.tsv` files and
   `tables/*.tsv` (rules below).
3. **Check, then build** the ROM and the patch, and test in an emulator:
   ```
   python tools/controle.py --lang <code>
   python tools/tables.py --rom "Biomotor Unitron (USA, Europe).ngc" --lang <code>
   python tools/build.py --rom "Biomotor Unitron (USA, Europe).ngc" --lang <code> --ips
   ```
   Output: `out/<code>.ngc` and `out/<code>.ips` (checked by re-applying it).
   ⚠️ Distribute the **.ips** only, never the ROM.

## 2.3 File format and rules

`lang/<code>/lot_*.tsv` — one line per string: `@ADDRESS<TAB>text` (UTF-8, file address in hex);
`@EN/JP` = boy / girl partner variant; `#` starts a comment line.
- `{n}` new line, `{b}` new box, `{w}` wait for a key, `{J}` hero name, `{P}` partner name (count 6 each),
  `{B0}` enemy name (8), `{B1}`-`{B4}` attack names (8), `{A1}` item name (10), `{91}`/`{93}` numbers (4),
  `{xx}` raw byte (`{00}` = space that survives editors stripping trailing spaces).
- Dialogue boxes: **18 columns × 3 lines**, strict. A first line of exactly 18 characters wraps by itself:
  the build removes the `{n}` after it; with `{J}`/`{P}` keep that line at 17 at most.
- Keep the English start and end of each string (`{b}` at the start, `{w}{b}` / `{w}` at the end); add
  boxes freely in between. Menu labels must not exceed the English width (grid menus: exactly 6).
- "Question? Yes No" prompts: 16 columns, "yes" word at column 9 and "no" word at column 13 (the build
  moves the cursor, see `CURSEURS` in `tools/build.py`).

`lang/<code>/tables/noms.tsv` — `table<TAB>number<TAB>text`: names 6 characters, descriptions 18 (parts,
items, monsters, monster attacks, bodies / legs / backs / arms, techniques, ranks, races).
`lang/<code>/tables/en_place.tsv` — strings without a usable pointer, rewritten in place (never longer than
the English).

Characters: `A-Z a-z 0-9`, `. , ; : ! ? ' " ( ) - + % / & [ ] ★ ♥ …` and
`é è ê ë à â ç î ï ô ù û œ É È Ê À Ç Ô`, drawn on unused font codes (`ACCENTS` in `tools/table.py`,
glyph drawings in `tools/police.py`: change them there for your language).

Language-specific data living in the tools (edit them for your language): `tools/attract.py` (intro and
title lettering: `TEXTE1`, `TEXTE2`, `T_TEXTE` and the hand-drawn letters).

## 2.4 Credits and legal
- French translation, accented letters, graphics and tools: **Tixul**, released under the **MIT License**
  (see `LICENSE`).
- *Biomotor Unitron* © 1999 Yumekobo / SNK. This fan project is not affiliated with or endorsed by the rights
  holders. It contains **no ROM, no BIOS and no original game text**; the English and Japanese text is only
  obtained by extracting it from your own ROMs.

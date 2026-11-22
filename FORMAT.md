# Biomotor Unitron — notes techniques (ROM, texte, police, tables, images, sauvegarde)

Tout ce qui suit a été mesuré sur la ROM **US/Europe** (1 Mio, `B.M.Unitron1`, logiciel 0x0053), qui sert de
base au patch ; le texte est traduit depuis la ROM **japonaise**. Adresses **fichier** sauf mention ; la
cartouche est vue en CPU 0x200000 (fichier 0 = CPU 0x200000). La ROM traduite fait 2 Mio : les ajouts sont en
fichier 0x100000+ = CPU 0x300000+.

## Chaîne de construction
`tools/build.py` : ROM US/EU (contrôlée) → 2 Mio, sauvegarde déplacée → police accentuée (`police.py`) →
curseurs des invites Oui/Non et boîte de titre de la sauvegarde (`CURSEURS`) → images de l'intro et du titre
(`attract.py`) → tables de noms et chaînes réécrites en place (`tables.py`) → chaînes traduites relogées
(`lang/<code>/lot_*.tsv`) → variantes garçon / fille → patch IPS depuis la ROM d'origine, revérifié.

## Texte anglais (1 octet = 1 caractère, police 8×8 à chasse fixe)
- 0x00 espace, 0x01-0x1A a-z, 0x21-0x3A A-Z, 0x41-0x4A 0-9 ; ponctuation 0x4F ' · 0x50 " · 0x54/0x55 ( ) ·
  0x58 - · 0x59 tiret long · 0x5A . · 0x5F : · 0x60 ; · 0x64 ? · 0x71 ! · 0x74 , · 0x65 ★ · 0x66 ♥ ·
  0x4C/0x4D [ ] · 0x78 ▶. Table complète : `tools/table.py`.
- Commandes : FF fin, FE ligne `{n}`, FD boîte `{b}`, FA attente `{w}`, FC nom du héros `{J}`, FB nom du
  partenaire `{P}`, B0 nom de l'ennemi, B1-B4 attaques, A1 objet, 91/93 nombres.
- Police : glyphe(c) = 0xC8DA9 + 16 × (c − 1) (routine 0x207073), 128 glyphes. Les cases vides 0x1B-0x20,
  0x3B-0x40, 0x79-0x80 reçoivent les lettres accentuées (`ACCENTS` dans `tools/police.py`).
- Boîte de dialogue : **18 colonnes × 3 lignes**. Une 1re ligne de 18 caractères pile passe toute seule à la
  ligne : le `{n}` qui suit créerait une ligne vide (l'anglais n'a jamais ce cas) ; `build.py` le retire.
- Noms `{J}` / `{P}` : 6 caractères au plus (`ld B,6` en 0x20F635 ; noms en RAM 0x5013 / 0x502F), non complétés
  par des espaces (largeur variable).

## Où est le texte, comment il est référencé
- Pointeurs 32 bits : dans le code (`ld XRR,imm32`, `add`/`cp imm32`) et dans des tables de pointeurs
  (zones 0xD000-0xE200, 0x15000-0x29000, 0x49000-0x5F000). `tools/extraire.py` les recense (catalogue).
- Une chaîne traduite est **relogée** (copie neuve en 0x100000+) et ses références réécrites ; l'original reste.
  Des chaînes qui se chevauchent (référence au milieu d'une autre) forment un groupe : chaque membre traduit
  est relogé seul. Validation : `--tout-en-saut` reloge tout le texte anglais et doit donner le même jeu.
- ⚠ Un `ld XHL,imm32` suivi d'un `mul`/`lda (XHL+WA)` est la **base d'une table indexée**, pas une chaîne :
  ne jamais la reloger (ex. 0x25E48F = base des races, 1-indexée).
- Dialogues : 0x49800-0x5A000 ; combat : 0x25400-0x25BFF ; prologue et fins : 0x25C3D-0x26B22 ; saisie du
  nom : 0x26C12-0x26DCE ; menu principal : 0xD0C3 ; ville : 0x25BE2-0x25C36 ; donjons : 0x274D7-0x275B1 ;
  boutique, atelier, échange : 0x5A012-0x5AB87 ; aide : 0x5E6DF-0x5EF80.

- Quelques chaînes échappent à l'extracteur (elles commencent par un code d'insertion, ex. annonces d'attaque
  0x25494 / 0x2549E / 0x254A8) ou ne sont lues que par un pointeur de table jugé « faible » (titre d'inscription
  à l'Arène 0x49BBC / 0x49BC3) : leurs références, vérifiées à la main, sont dans `tools/data/refs_sup.tsv`.
- Menus à curseur : le curseur occupe la 1re colonne ; les libellés anglais commencent par une espace
  (« ␣Leave », « ␣RankE ») et la traduction doit faire de même, à largeur égale (`{00}` pour compléter).

## Variantes garçon / fille du partenaire
Le japonais a deux répliques (garçon おれ / fille わたし) là où l'anglais charge deux fois le même texte :
tables à deux entrées par réplique, et dans l'atelier `ld XHL,texte_garçon ; ld XDE,texte_fille`. La clé
`@EN/JP` d'une traduction désigne la variante ; `tools/data/variantes.tsv` (adresses seules, produit par
`tools/apparier.py`) donne les sites du code à repointer.

## Tables à enregistrements fixes (`tools/tables.py`, écrites en place)
Accesseurs `ld H,0 ; dec 1,HL ; mul XHL,taille ; add XHL,base ; ret` (0x208276-0x2083F4, 1re entrée = base).

| table | base | taille | nb | copies |
|---|---|---|---|---|
| pièces / objets | 0x70E15 | 7 | 71 | 0x5ABAC (accès 0x21B8E8, index 0) |
| descriptions | 0x71006 | 19 | 71 | 0x5AD9D |
| monstres | 0x21530 | 7 | 118 | |
| attaques des monstres | 0x22466 | 7 | 87 | |
| corps / jambes / dos / bras | 0x7188C | 7 | 227 | 0x5B623 |
| descriptions | 0x71EC1 | 19 | 227 | 0x5BC58 |
| techniques | 0x21120 | 7 | 20 | 0x49FF4 (bourrée d'espaces, 0x215FB3) |
| descriptions | 0x211AC | 19 | 20 | |
| rangs | 0x5E457 | 7 | 9 | (accès 0x21B9C2, base 0x5E450) |
| races | 0x5E496 | 7 | 5 | (accès 0x21B9D0, base 0x5E48F) |

Noms : 6 caractères ; descriptions : 18. Effets réels des accessoires (pour les descriptions) : routines
0x20894F-0x2089C6 (HP, EP, AP, SP, RP, MP +), 0x207ADC-0x207B0C (critique +5/8/10, consommation d'EP
−10/20/30 %, récupération d'EP +15/30/50 %) ; objets temporaires 0x20CE3F : multiplicateur 100 ± 30
(le japonais dit 30 %, l'anglais 15 % à tort). La paire (valeur, type) de 0x5B495 n'est pas utilisée.

## Invites et boîtes
- Invites « Question? Yes No » : fenêtre de 16 colonnes, Yes en colonne 10, No en 14 ; « Non » ne tient pas.
  La VF met Oui en 9 et Non en 13 et décale le curseur de 8 px : sauvegarde 0x20E14A (x = 0x58 + 32 × choix),
  donjons 0x210D1A, 0x212432, 0x2130D1 (`ld BC,0x58` / `0x78`).
- Boîte de titre Charger / Sauvegarde / Effacer : `ld C,0x0A` en 0x20DDC2 → 0x0D, réserve de tuiles de la
  fenêtre suivante `addw (XIZ+14),8` en 0x20DDF4 → 11, invite `add HL,0x98` en 0x20DF8A → 0x9B. Les titres
  sont complétés à 11 caractères (sinon d'anciennes tuiles restent visibles).
- Menus en grille (rue, plan) : chaque libellé a exactement la largeur anglaise (6), complété par `{00}`.

## Images (`tools/attract.py`, `tools/lzss.py`)
- Compression LZSS : fenêtre de 1 Kio remplie de 0, départ 0x3EE, drapeau 1 = littéral, référence 2 octets
  (position = b0 | (b1 >> 4) << 8, longueur = (b1 & 15) + 3). Bloc de tuiles (0x207226) : u16 nombre de
  tuiles puis flux.
- « 199 years ago » / « Planet "Elscea" » : bloc 0xDE017 (palette, carte 20×19), 65 tuiles en 0xDE3A7,
  chargées à partir de la tuile 0x0C. Écran 2 : cases du bas x 64-71 et 136-143 forcées vides.
- « PRESS A BUTTON » : 14 sprites (tuiles 0xD8-0xE5) = 14 dernières tuiles du bloc titre (218 tuiles, u16 en
  0xE42CE, pointeur imm32 en 0xE875). Le flux recompressé, plus long, est relogé en 0x1F4000.

## Mémoire vive utile pour les essais
Étape de l'histoire 0x5060 (2 = garage ouvert, 3 = boutique ouverte et inscription à l'Arène) ; curseur du
menu de ville 0x5DF4, des sous-menus 0x52C0 ; inventaire : pièces 0x507F + n°, corps et armes 0x517F + n°
(0x80 = possédé, + quantité) ; équipement 0x5045-0x504D (A1/A2 = 0x504C/0x504D), stats à partir de 0x504E.

## Sauvegarde
Le jeu efface le bloc flash 17 et écrit en 0xFA000 (valeurs codées en dur, 4 + 7 sites). La ROM de 2 Mio
utilise le bloc 33 / 0x1FA000 (`patch_sauvegarde`, gabarit recopié). Vérifié à l'émulateur : écriture,
puis relecture après redémarrage.

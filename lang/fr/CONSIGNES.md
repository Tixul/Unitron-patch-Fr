# Biomotor Unitron (Kikou Seiki Unitron) — consignes de traduction française

Jeu : RPG de robots (Yumekobo/SNK, Neo Geo Pocket Color, 1999). Le héros `{J}` pilote un Unitron (robot de
combat) avec son/sa partenaire ingénieur(e), monte en grade à l'Arène, explore 4 donjons élémentaires, affronte
le mystérieux Unitron noir (Satanachia). Ton : aventure chaleureuse, humour, personnages de ville hauts en couleur.
**Qualité attendue = une vraie VF commerciale** (même barre que les patchs Faselei, Dive Alert, Unitron 2).

## 1. Source = le JAPONAIS, l'anglais n'est qu'une aide
- Tixul (22/11) : « les versions anglaises sont souvent moins précises et on perd du contexte ». Le sens, le
  ton, les détails viennent du japonais (colonne 4). L'anglais (colonne 3) aide à découper les kana et donne
  des noms officiels, mais il résume, aplatit, et a FUSIONNÉ des variantes : ne pas le suivre quand il diverge.
- Le japonais est tout en kana : bien découper les mots, lire les lignes voisines (le lot suit l'ordre du script).

## 2. ADAPTER, pas traduire
- Chaque boîte doit avoir du sens SEULE, dite par CE personnage, comme un Français le dirait à l'oral.
- Pas de calque ni d'ordre des mots « traduit » ; relire chaque ligne : « un natif le dirait-il ? ».
- Tics, jeux de mots, gags : équivalent français qui garde la FONCTION de la réplique.
- « …… » japonais : garder quand ils portent une émotion, alléger sinon.

## 3. Contraintes techniques (contrôlées par tools/controle.py)
- Chasse fixe : 1 caractère = 1 case. **Boîte = 18 caractères × 3 lignes, STRICT** (un 19e caractère écrase le
  début de la ligne). `{n}` = ligne suivante, `{b}` = boîte suivante (on peut en AJOUTER librement : mieux vaut
  2 boîtes naturelles qu'une boîte télégraphique), `{w}` = attente d'une touche.
- Garder la STRUCTURE de l'anglais pour le début et la fin de chaîne : si l'anglais commence par `{b}`, la VF
  aussi ; s'il finit par `{w}{b}` ou `{w}`, la VF aussi. Entre les deux, liberté totale (boîtes, lignes).
  Chaque boîte se termine par `{w}` avant le `{b}` suivant (comme l'anglais).
- **1re ligne d'une boîte à 18 caractères pile** : la boîte passe déjà à la ligne toute seule, le `{n}` suivant
  ferait une ligne vide. `tools/build.py` retire ce `{n}` automatiquement (mise_en_page) ; une 1re ligne qui
  contient `{J}`/`{P}` doit faire **17** au plus (nom compté à 6), sinon ligne vide avec un nom long.
- Libellés de menu (`Nc`) : N = place de l'anglais ; ne pas dépasser, ou signaler en fin de lot.
- Invites « Question? Oui Non » (16 colonnes) : `Oui` en colonne 9, `Non` en colonne 13 (le curseur est décalé
  par `tools/build.py`, liste `CURSEURS`) : « Sauver?  Oui Non », « Charger? Oui Non ».
- Caractères : a-z A-Z 0-9, `é è ê ë à â ç î ï ô ù û œ É È Ê À Ç Ô …`, ponctuation `. , ; : ! ? ' " ( ) - + % / & ★ ♥`.
  Pas d'autres accents (pas de ü, Î, Œ…). **Pas d'espace avant ! ? : ;** (place comptée).
- Codes à recopier tels quels : `{J}` nom du héros (compter **6** cases : affichage limité à 6, routine 0x20F635), `{P}` nom du partenaire (6),
  `{B0}` nom de l'ennemi (compter 8), `{B1}`-`{B4}` noms d'attaque (8), `{A1}` nom d'objet (10),
  `{91}`/`{93}` nombre (4), `{4C}`/`{4D}` crochets [ ] du jeu. Une phrase à insertion doit se lire juste
  une fois l'insertion faite (« {B0} est KO! », pas un ordre japonais).

## 4. Personnages
- **`{J}` le héros** (nom saisi, Rod par défaut) : garçon par défaut mais le joueur choisit nom et race →
  rester **ÉPICÈNE** quand c'est facile (« Tu as l'air en forme »), sans contorsions.
- **Le/la partenaire** (ingénieur(e) de l'Unitron ; Rena par défaut) : ses répliques existent en **deux
  variantes** (clé `@EN/JP`) : **garçon** (おれ, « …ぜ », franc et copain) et **fille** (わたし, « …なの », enjouée,
  « ★ »). Traduire CHAQUE variante depuis SON japonais, avec sa voix. Quand une seule clé `@EN` existe, la réplique
  est commune aux deux : la garder épicène.
- **Registre = celui du japonais** : relâché (ちょー, じゃん, オレ…) → familier permis (« t'as », « y a ») ;
  neutre ou poli → français standard et complet (« ne » de la négation, « il y a »). Jamais de phrase bancale
  pour gagner de la place : ajouter une ligne ou une boîte.
- Autres : suivre le japonais (registre, tutoiement/vouvoiement, tics). Les PNJ de ville ont souvent un tic
  (ivrogne « hic », diseuse de bonne aventure…) : le rendre en français.

## 5. Rendu
- Fichier `lang/fr/lot_NN.tsv` : `CLÉ<TAB>FRANÇAIS`, une ligne par clé du lot source (`out/src/lot_NN.tsv`).
- Tables de noms (objets, pièces, monstres, techniques, rangs, races) : `lang/fr/tables/noms.tsv` (6 caractères
  par nom, 18 par description) ; chaînes réécrites en place : `lang/fr/tables/en_place.tsv`.

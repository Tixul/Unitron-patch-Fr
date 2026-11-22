"""Grave les lettres accentuées dans les cases vides de la police (table.CASES_LIBRES).

    python -I -B tools/police.py ROM_ENTREE ROM_SORTIE     (ou appelé par build.py : graver(rom))
Glyphe = 8 lignes de 8 pixels 2 bits (mot 16 bits petit-boutiste, pixel 0 = bits 15-14).
Valeurs : 1 = fond de boîte, 3 = encre. Minuscules : lignes 2-6 (accent en 0-1) ; capitales : lignes 1-6
(accent en ligne 0, une ligne).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import table as T  # noqa: E402

BASE = 0xC8DA9


def lire(rom, c):
    a = BASE + 16 * (c - 1)
    g = []
    for y in range(8):
        w = rom[a + 2 * y] | rom[a + 2 * y + 1] << 8
        g.append([(w >> (14 - 2 * x)) & 3 for x in range(8)])
    return g


def ecrire(rom, c, g):
    a = BASE + 16 * (c - 1)
    for y in range(8):
        w = 0
        for x in range(8):
            w |= g[y][x] << (14 - 2 * x)
        rom[a + 2 * y] = w & 0xFF; rom[a + 2 * y + 1] = w >> 8


def motif(lignes):
    return [[3 if ch == '#' else 1 for ch in l] for l in lignes]


ACC2 = {  # accents sur 2 lignes (minuscules)
    'aigu': ['....#...', '...#....'],
    'grave': ['..#.....', '...#....'],
    'circ': ['...#....', '..#.#...'],
    'trema': ['........', '.#...#..'],
}
ACC1 = {  # accents sur 1 ligne (capitales)
    'aigu': '....##..', 'grave': '..##....', 'circ': '..###...',
}


def code(ch):
    return T.ENC[ch]


def graver(rom):
    def mini(base, acc, decal=0):
        g = lire(rom, code(base))
        a = motif(ACC2[acc])
        if decal:
            a = [l[-decal:] + l[:-decal] for l in a]
        return a + g[2:]

    def capitale(base, acc):
        g = lire(rom, code(base))
        return [motif([ACC1[acc]])[0]] + g[1:]

    G = {
        'é': mini('e', 'aigu'), 'è': mini('e', 'grave'), 'ê': mini('e', 'circ'), 'ë': mini('e', 'trema'),
        'à': mini('a', 'grave'), 'â': mini('a', 'circ'),
        'ô': mini('o', 'circ'), 'ù': mini('u', 'grave'), 'û': mini('u', 'circ'),
    }
    # i : point d'origine en ligne 1, fût en lignes 3-6 (colonnes 2-3)
    gi = lire(rom, code('i'))
    G['î'] = motif(['...#....', '..#.#...', '........']) + gi[3:]
    G['ï'] = motif(['........', '.#..#...', '........']) + gi[3:]
    gc = lire(rom, code('c'))
    G['ç'] = gc[:7] + motif(['...##...'])
    G['œ'] = motif(['........', '........', '.##.##..', '#..#..#.', '#..####.', '#..#....', '.##.###.', '........'])
    G['É'] = capitale('E', 'aigu'); G['È'] = capitale('E', 'grave'); G['Ê'] = capitale('E', 'circ')
    G['À'] = capitale('A', 'grave'); G['Ô'] = capitale('O', 'circ')
    gC = lire(rom, code('C'))
    G['Ç'] = gC[:7] + motif(['...##...'])
    G['…'] = motif(['........'] * 6 + ['#..#..#.', '........'])
    for ch, g in G.items():
        ecrire(rom, code(ch), g)
    return len(G)


if __name__ == '__main__':
    rom = bytearray(open(sys.argv[1], 'rb').read())
    print(graver(rom), 'glyphes')
    Path(sys.argv[2]).write_bytes(rom)

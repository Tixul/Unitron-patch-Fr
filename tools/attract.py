"""Écrans d'intro « 199 years ago » / « Planet "Elscea" » : texte DESSINÉ en tuiles (Courier gras).

Bloc à 0xDE017 : palette, carte 20x19 brute (0xDE033), puis à 0xDE3A7 u16 = 65 tuiles + flux LZSS
(tools/lzss.py) ; tuiles chargées à partir de la tuile 0x0C ; tuile 0 du bloc = fond.
Écran 1 : tuiles 0x0D-0x1B (haut) / 0x1C-0x2A (bas), colonnes 2-16 -> bande 120x16.
Écran 2 : 0x2B-0x3C (haut, 18) / 0x3D-0x44 + FOND + 0x45-0x4C + FOND (bas) -> bande 144x16 ;
les cases du bas en x 64-71 et 136-143 restent FORCÉMENT vides (fond) : y mettre un espace.
On redessine les mêmes tuiles avec des lettres découpées dans l'image d'origine ; I et è fabriqués.

    python -I -B tools/attract.py ROM_EN apercu.png      # aperçu seul
    graver(rom) depuis build.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lzss import depack, pack   # noqa: E402

NB = 65
FLUX = 0xDE3A9
FIN_FLUX = 0xDE645            # premier octet après le flux d'origine
M1 = [[0xD + i for i in range(15)], [0x1C + i for i in range(15)]]
M2 = [[0x2B + i for i in range(18)],
      [0x3D + i for i in range(8)] + [0xC] + [0x45 + i for i in range(8)] + [0xC]]
TEXTE1 = 'Il y a 199 ans'
TEXTE2 = 'Planète Elscea'
# (bande, x début, x fin) : découpe des lettres dans l'image anglaise
SOURCES = {'1': (1, 1, 8), '9': (1, 10, 18), 'y': (1, 37, 45), 'e': (1, 46, 55),
           'a': (1, 56, 64), 's': (1, 74, 82), 'P': (2, 3, 11), 'l': (2, 13, 20),
           'n': (2, 30, 38), 't': (2, 49, 57), 'E': (2, 77, 85), 'c': (2, 105, 113)}


def tuiles(r):
    t, _ = depack(r, FLUX, NB * 16)
    return bytearray(t)


def lire_bande(t, m):
    W = len(m[0]) * 8
    g = [[3] * W for _ in range(16)]
    for y in range(16):
        for x in range(W):
            ti = m[y // 8][x // 8] - 0xC
            w = t[ti * 16 + 2 * (y % 8)] | t[ti * 16 + 2 * (y % 8) + 1] << 8
            g[y][x] = (w >> (14 - 2 * (x % 8))) & 3
    return g


def ecrire_bande(t, m, g):
    for y in range(16):
        for x in range(len(g[0])):
            ti = m[y // 8][x // 8] - 0xC
            if ti == 0:
                assert g[y][x] == 3, 'encre sur une case forcée vide x=%d y=%d' % (x, y)
                continue
            o = ti * 16 + 2 * (y % 8)
            w = t[o] | t[o + 1] << 8
            sh = 14 - 2 * (x % 8)
            w = (w & ~(3 << sh)) | (g[y][x] << sh)
            t[o], t[o + 1] = w & 0xFF, w >> 8


def glyphes(t):
    b = {1: lire_bande(t, M1), 2: lire_bande(t, M2)}
    G = {}
    for c, (k, a, z) in SOURCES.items():
        G[c] = [row[a:z + 1] for row in b[k]]
    l = G['l']
    # I majuscule : barre du haut = barre du bas du l, fût du l
    G['I'] = [row[:] for row in l]
    G['I'][0] = [3] * len(l[0])
    G['I'][1] = [3 if v == 3 else 2 for v in l[10]]       # bord haut adouci
    G['I'][2] = l[10][:]
    G['I'][3] = l[9][:]
    # è : e + accent grave (lignes 0-2)
    e = [row[:] for row in G['e']]
    w = len(e[0])
    m = w // 2
    for y, xs in ((0, (m - 2, m - 1)), (1, (m - 1, m)), (2, (m,))):
        for x in xs:
            e[y][x] = 0
    e[1][m - 2] = 2
    e[2][m - 1] = 2
    G['è'] = e
    return G


def composer(G, texte, W, x0, esp=9, av=9):
    g = [[3] * W for _ in range(16)]
    x = x0
    for c in texte:
        if c == ' ':
            x += esp
            continue
        gl = G[c]
        cols = [i for i in range(len(gl[0])) if any(gl[y][i] < 3 for y in range(16))]
        a, z = cols[0], cols[-1]
        dx = x + (av - (z - a + 1)) // 2 - a
        for y in range(16):
            for i in range(a, z + 1):
                v = gl[y][i]
                if v < 3:
                    g[y][dx + i] = min(g[y][dx + i], v)
        x += av
    return g


def nouvelles_tuiles(r):
    t = tuiles(r)
    G = glyphes(t)
    b1 = composer(G, TEXTE1, 120, 1, esp=6)
    b2 = composer(G, TEXTE2, 144, 1)
    # vider le texte anglais des tuiles puis écrire
    for m, g in ((M1, b1), (M2, b2)):
        ecrire_bande(t, m, g)
    return bytes(t), b1, b2


def graver(rom):
    t, _, _ = nouvelles_tuiles(rom)
    flux = pack(t)
    assert depack(flux, 0, NB * 16)[0] == t
    place = FIN_FLUX - FLUX
    assert len(flux) <= place, 'flux trop long : %d > %d' % (len(flux), place)
    rom[FLUX:FLUX + len(flux)] = flux
    return len(flux), place


# ---------------- Écran titre : « PRESS A BUTTON » -> « APPUYEZ SUR A » ----------------
# 14 sprites (tuiles 0xD8-0xE5, x 0x18..0x80, y 0x58) = 14 DERNIÈRES tuiles du bloc titre :
# u16 = 218 tuiles à 0xE42CE, flux LZSS 0xE42D0-0xE4D3C. Bande continue 112x8 ;
# valeurs : 0 transparent, 1 remplissage, 3 contour.
T_FLUX, T_FIN, T_NB, T_PREM = 0xE42D0, 0xE4D3D, 218, 204
T_TEXTE = 'APPUYEZ SUR A'
T_PTR = 0xE875                 # imm32 de « ld XHL,0x2E42CE » avant l'appel au décompresseur
T_RELOGE = 0x1F4000            # si le flux ne tient plus en place (zone réservée, cf. build.AJOUT_FIN)
# Lettres reprises de l'anglais : leur REMPLISSAGE (composante 8-connexe de 1), repérée par une
# colonne qui la traverse ; le contour (3) est régénéré autour (voisinage 4), comme l'original.
T_SOURCES = {'P': 2, 'R': 11, 'E': 19, 'S': 27, 'A': 51, 'U': 71}
T_DESSINS = {          # remplissage seul, lignes 2 à 6
    'Y': ['..    ..',
          ' ..  .. ',
          '  ....  ',
          '   ..   ',
          '   ..   '],
    'Z': ['.......',
          '    .. ',
          '   ..  ',
          '  ..   ',
          '.......'],
}
T_ESPACE = 4           # colonnes vides en plus pour une espace


def t_bande(t):
    g = [[0] * 112 for _ in range(8)]
    for y in range(8):
        for x in range(112):
            o = (T_PREM + x // 8) * 16 + 2 * y
            w = t[o] | t[o + 1] << 8
            g[y][x] = (w >> (14 - 2 * (x % 8))) & 3
    return g


def t_ecrire(t, g):
    for y in range(8):
        for x in range(112):
            o = (T_PREM + x // 8) * 16 + 2 * y
            w = t[o] | t[o + 1] << 8
            sh = 14 - 2 * (x % 8)
            w = (w & ~(3 << sh)) | (g[y][x] << sh)
            t[o], t[o + 1] = w & 0xFF, w >> 8


def t_remplissages(b):
    """Composantes connexes (voisinage 8) des pixels de remplissage de la bande."""
    vu = set(); comps = []
    for x0 in range(112):
        for y0 in range(8):
            if b[y0][x0] != 1 or (y0, x0) in vu:
                continue
            pile = [(y0, x0)]; vu.add((y0, x0)); c = []
            while pile:
                y, x = pile.pop(); c.append((y, x))
                for yy, xx in [(y + i, x + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]:
                    if 0 <= yy < 8 and 0 <= xx < 112 and b[yy][xx] == 1 and (yy, xx) not in vu:
                        vu.add((yy, xx)); pile.append((yy, xx))
            comps.append(c)
    return comps


def t_glyphes(t):
    b = t_bande(t)
    comps = t_remplissages(b)
    G = {}
    for c, col in T_SOURCES.items():
        cc = [k for k in comps if any(x == col for _, x in k)]
        assert len(cc) == 1, (c, len(cc))
        x0 = min(x for _, x in cc[0])
        G[c] = sorted((y, x - x0) for y, x in cc[0])
    for c, d in T_DESSINS.items():
        G[c] = [(2 + y, x) for y, row in enumerate(d) for x, ch in enumerate(row) if ch == '.']
    return G


def t_composer(t):
    G = t_glyphes(t)
    larg_g = {c: max(x for _, x in G[c]) + 1 for c in G}
    # remplissages séparés de 2 colonnes (contour + contour), comme P/R/E/S d'origine
    total = sum(larg_g[c] + 2 for c in T_TEXTE if c != ' ') - 2 + T_ESPACE * T_TEXTE.count(' ')
    x = (112 - total) // 2
    g = [[0] * 112 for _ in range(8)]
    for c in T_TEXTE:
        if c == ' ':
            x += T_ESPACE
            continue
        for y, i in G[c]:
            g[y][x + i] = 1
        x += larg_g[c] + 2
    for y in range(8):
        for x in range(112):
            if g[y][x] == 0 and any(0 <= yy < 8 and 0 <= xx < 112 and g[yy][xx] == 1
                                    for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1))):
                g[y][x] = 3
    return g, total + 2


def t_graver(rom):
    t, _ = depack(rom, T_FLUX, T_NB * 16)
    t = bytearray(t)
    g, _ = t_composer(t)
    t_ecrire(t, g)
    flux = pack(bytes(t))
    assert depack(flux, 0, T_NB * 16)[0] == bytes(t)
    if len(flux) <= T_FIN - T_FLUX:
        rom[T_FLUX:T_FLUX + len(flux)] = flux
        return len(flux), 'en place'
    bloc = rom[T_FLUX - 2:T_FLUX] + flux
    assert rom[T_RELOGE:T_RELOGE + len(bloc)] == bytes([0xFF]) * len(bloc)
    rom[T_RELOGE:T_RELOGE + len(bloc)] = bloc
    assert rom[T_PTR:T_PTR + 4] == (0x200000 + T_FLUX - 2).to_bytes(4, 'little')
    rom[T_PTR:T_PTR + 4] = (0x200000 + T_RELOGE).to_bytes(4, 'little')
    return len(flux), 'relogé 0x%X' % T_RELOGE


def main():
    from PIL import Image
    r = Path(sys.argv[1]).read_bytes()
    t, b1, b2 = nouvelles_tuiles(r)
    pal = [(255, 255, 255), (187, 187, 187), (102, 102, 102), (34, 34, 34)]
    im = Image.new('RGB', (144, 36), (40, 40, 40))
    for k, (g, ox, oy) in enumerate(((b1, 8, 1), (b2, 0, 19))):
        for y in range(16):
            for x in range(len(g[0])):
                v = g[y][x]
                im.putpixel((ox + x, oy + y), pal[v])
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(sys.argv[2])
    flux = pack(t)
    print('flux', len(flux), 'place', FIN_FLUX - FLUX)
    tt = bytearray(depack(r, T_FLUX, T_NB * 16)[0])
    g, larg = t_composer(tt)
    t_ecrire(tt, g)
    print('titre : largeur', larg)
    for row in g:
        print(''.join(' .?#'[v] for v in row))
    print('titre flux', len(pack(bytes(tt))), 'place', T_FIN - T_FLUX)


if __name__ == '__main__':
    main()

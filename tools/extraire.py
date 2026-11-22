"""Catalogue du texte de Biomotor Unitron (US/EU).

    python -I -B tools/extraire.py ROM            -> out/catalogue.tsv + résumé

Une chaîne = suite d'octets texte (0x00-0x7F, FA FB FC FD FE, commandes 8x/9x/Ax/Bx tolérées) terminée par FF.
Références = mots 32 bits little-endian égaux à 0x200000 + début :
  CODE   : précédé d'un opcode qui charge/ajoute un imm32 (40-47 ld XRR ; E8-EF C8 add ; E8-EF CF cp)
  TABLE  : au moins un voisin à ±4 est lui aussi un pointeur 0x2xxxxx
  FAIBLE : autre (ignorée par la fabrication, signalée)
"""
import struct
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import table as T  # noqa: E402

ICI = Path(__file__).resolve().parent.parent
CMD_OK = {0xFA, 0xFB, 0xFC, 0xFD, 0xFE} | set(range(0x80, 0xC0))
# zones de données où l'on cherche des chaînes (fichier). Code = 0x0000-0x1F000 environ.
ZONES = [(0x0D000, 0x0E200), (0x17000, 0x29000), (0x49000, 0x5F000), (0x6F000, 0x73000)]
EXCLURE = set()
# tables de pointeurs : seulement dans les zones de texte (au-delà = cartes de tuiles 0x22xx qui imitent des pointeurs)
ZONES_TABLES = [(0x0D000, 0x0E200), (0x15000, 0x29000), (0x49000, 0x5F000)]
import re
MOT1 = re.compile(rb'[\x01-\x1a\x21-\x3a][\x01-\x1a]{2}')
MOT2 = re.compile(rb'[\x21-\x3a]{2}')


def lire(rom):
    return open(rom, 'rb').read()


def chaine(r, a, maxi=5000):
    """fin (index du FF) si a commence une chaîne plausible, sinon None"""
    i = a; let = 0
    while i < len(r) and r[i] != 0xFF:
        c = r[i]
        if not (c < 0x80 or c in CMD_OK):
            return None
        if 1 <= c <= 0x1A or 0x21 <= c <= 0x3A:
            let += 1
        i += 1
        if i - a > maxi:
            return None
    n = i - a
    seuil = 0.15 if (0xFA in r[a:i] or 0xFD in r[a:i]) else 0.3   # répliques ponctuées (« But...I...!!?? »)
    if n < 1 or let < max(1, n * seuil):
        return None
    # au moins un « mot » : 3 lettres d'affilée dont 2 minuscules, ou 2 majuscules (HP, EP)
    s = r[a:i]
    if not (re.search(MOT1, s) or re.search(MOT2, s)):
        return None
    return i


def est_ptr(r, o):
    if o < 0 or o + 4 > len(r):
        return False
    v = struct.unpack_from('<I', r, o)[0]
    return 0x200000 <= v < 0x300000


def genre_source(r, o, cibles):
    """cibles = ensemble des débuts de chaîne ; voisin = pointeur vers une cible à un pas de 4..16"""
    p = r[o - 1] if o >= 1 else -1
    q = r[o - 2] if o >= 2 else -1
    if 0x40 <= p <= 0x47 and o < 0x30000:
        return 'CODE'
    if p in (0xC8, 0xCF) and 0xE8 <= q <= 0xEF and o < 0x30000:
        return 'CODE'
    if not any(z0 <= o < z1 for z0, z1 in ZONES_TABLES):
        return 'FAIBLE'
    moi = struct.unpack_from('<I', r, o)[0] - 0x200000

    def bon(v):
        if 0 <= v and v + 4 <= len(r) and r[v + 3] == 0:
            w = struct.unpack_from('<I', r, v)[0] - 0x200000
            return w if (w in cibles and r[w - 1] == 0xFF and w != moi) else None
        return None
    for k in range(4, 17):
        if r[moi - 1] == 0xFF:
            if bon(o - k) is not None or bon(o + k) is not None:
                return 'TABLE'
        else:
            # cible collée derrière des données (1re entrée d'une liste) : 2 voisins au même pas, distincts
            a, b = bon(o + k), bon(o + 2 * k)
            c = bon(o - k)
            if (a is not None and b is not None and a != b) or (a is not None and c is not None and a != c):
                return 'TABLE'
    return 'FAIBLE'


def catalogue(r):
    # index de toutes les valeurs 32 bits 0x2xxxxx
    refs = defaultdict(list)
    for o in range(0, len(r) - 3):
        if r[o + 3] == 0 and r[o + 2] in (0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x29, 0x2A, 0x2B, 0x2C, 0x2D, 0x2E, 0x2F):
            v = struct.unpack_from('<I', r, o)[0]
            refs[v - 0x200000].append(o)
    debuts = set()
    for a0, a1 in ZONES:
        i = a0
        while i < a1:
            if r[i - 1] == 0xFF and chaine(r, i):
                debuts.add(i)
            i += 1
    # cibles référencées (même au milieu d'une chaîne)
    for a in list(refs):
        if any(z0 <= a < z1 for z0, z1 in ZONES) and chaine(r, a):
            debuts.add(a)
    out = []
    cibles = {a for a in debuts if a in refs}
    for a in sorted(debuts - EXCLURE):
        f = chaine(r, a)
        src = [(o, genre_source(r, o, cibles)) for o in refs.get(a, [])]
        out.append({'adr': a, 'fin': f, 'src': src})
    return out


def main():
    r = lire(sys.argv[1])
    cat = catalogue(r)
    (ICI / 'out').mkdir(exist_ok=True)
    with open(ICI / 'out' / 'catalogue.tsv', 'w', encoding='utf-8') as f:
        for e in cat:
            s = ' '.join('%s:%06X' % (g[0], o) for o, g in e['src'])
            f.write('%06X\t%d\t%s\t%s\n' % (e['adr'], e['fin'] - e['adr'], s, T.dec(r, e['adr'], e['fin'] - e['adr'])))
    from collections import Counter
    c = Counter()
    for e in cat:
        g = {x[1] for x in e['src']}
        k = 'CODE' if 'CODE' in g else 'TABLE' if 'TABLE' in g else 'FAIBLE' if g else 'AUCUNE'
        c[k] += 1
    print(len(cat), 'chaînes', dict(c))


if __name__ == '__main__':
    main()

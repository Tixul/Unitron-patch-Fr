"""Apparie chaque chaîne anglaise (ROM US/EU) à sa chaîne japonaise (ROM JP) par le CONTEXTE de leurs
références : même instruction / même enregistrement de table, octets voisins identiques (pointeurs masqués).

    python tools/apparier.py ROM_EN ROM_JP        -> out/paires.tsv, out/variantes.tsv, out/sans_jp.tsv

JP : texte sur 2 octets par caractère (octet haut 0), FFFF fin, FFFE ligne, FFFD boîte, FFFA attente,
codes bas = table d'Unitron 2 (kana).
"""
import struct
import sys
from collections import defaultdict, Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import extraire as X  # noqa: E402
import table as T     # noqa: E402
import jp             # noqa: E402

ICI = Path(__file__).resolve().parent.parent
AV, AP = 2, 2


def masque(r, o):
    """contexte autour de o (exclu les 4 octets du pointeur), pointeurs voisins masqués"""
    a, b = max(0, o - AV), min(len(r), o + 4 + AP)
    m = bytearray(r[a:b])
    for k in range(a, b - 3):
        if r[k + 3] == 0 and 0x20 <= r[k + 2] <= 0x2F:
            for t in range(4):
                if a <= k + t < b:
                    m[k + t - a] = 0xEE
    pos = o - a
    return bytes(m[:pos]) + b'|' + bytes(m[pos + 4:])


def index_jp(j):
    idx = defaultdict(list)
    for o in range(0, len(j) - 3):
        if j[o + 3] == 0 and 0x20 <= j[o + 2] <= 0x2F:
            v = struct.unpack_from('<I', j, o)[0] - 0x200000
            if jp.est_chaine(j, v):
                idx[masque(j, o)].append((o, v))
    return idx


def sites_jp(j):
    out = []
    for o in range(0, len(j) - 3):
        if j[o + 3] == 0 and 0x20 <= j[o + 2] <= 0x2F:
            v = struct.unpack_from('<I', j, o)[0] - 0x200000
            if v % 2 == 0 and jp.est_chaine(j, v):
                out.append((o, v))
    return out


def main():
    import difflib
    e = X.lire(sys.argv[1]); j = X.lire(sys.argv[2])
    cat = X.catalogue(e)
    par_adr = {x['adr']: x for x in cat}
    se = sorted((o, x['adr']) for x in cat for o, g in x['src'] if g in ('CODE', 'TABLE'))
    sj = sites_jp(j)
    global AV, AP
    votes = defaultdict(Counter)
    for w in (10, 6, 4, 3, 2):            # plusieurs fenêtres de contexte, votes cumulés
        AV = AP = w
        te = [masque(e, o) for o, _ in se]
        tj = [masque(j, o) for o, _ in sj]
        sm = difflib.SequenceMatcher(None, te, tj, autojunk=False)
        for a, b, n in sm.get_matching_blocks():
            for k in range(n):
                votes[se[a + k][1]][sj[b + k][1]] += 1
    brut = {}
    for a, c in votes.items():
        (v, n), *reste = c.most_common(2)
        if not (reste and reste[0][1] == n):
            brut[a] = v
    # chaîne monotone la plus longue (ordre des textes identique dans les deux ROM)
    ks = sorted(brut)
    import bisect
    queue, prec, idxq = [], [None] * len(ks), []
    for i, a in enumerate(ks):
        p = bisect.bisect_left([brut[ks[q]] for q in idxq], brut[a])
        if p > 0:
            prec[i] = idxq[p - 1]
        if p == len(idxq):
            idxq.append(i)
        else:
            idxq[p] = i
    chaine_m = []
    i = idxq[-1] if idxq else None
    while i is not None:
        chaine_m.append(ks[i]); i = prec[i]
    paires = {a: brut[a] for a in chaine_m}
    amb = len(brut) - len(paires)       # rejetées (non monotones)
    # combler : entre deux ancres, autant de chaînes EN que de chaînes JP -> appariement dans l'ordre
    en_tous = sorted(x['adr'] for x in cat if any(g in ('CODE', 'TABLE') for _, g in x['src']))
    jp_tous = sorted({v for _, v in sj})
    anc = sorted(paires.items())
    for (a1, b1), (a2, b2) in zip(anc, anc[1:]):
        me = [a for a in en_tous if a1 < a < a2]
        mj = [b for b in jp_tous if b1 < b < b2]
        if me and len(me) == len(mj):
            for a, b in zip(me, mj):
                paires[a] = b
    # 2e comblement : chaînes CONSÉCUTIVES (toutes, référencées ou non) entre deux ancres voisines
    def suite_en(a1, a2):
        out = []; i = a1
        while i < a2:
            k = e.index(b'\xff', i)
            out.append(i); i = k + 1
        return out if i == a2 else None

    def suite_jp(b1, b2):
        out = []; i = b1
        while i < b2:
            k = i
            while struct.unpack_from('<H', j, k)[0] != 0xFFFF:
                k += 2
            out.append(i); i = k + 2
        return out if i == b2 else None
    for _ in range(3):
        anc = sorted(paires.items())
        for (a1, b1), (a2, b2) in zip(anc, anc[1:]):
            if not (0 < a2 - a1 < 0x2000 and 0 < b2 - b1 < 0x4000):
                continue
            me, mj = suite_en(a1, a2), suite_jp(b1, b2)
            if me and mj and len(me) == len(mj):
                for a, b in zip(me, mj):
                    if a in par_adr:
                        paires.setdefault(a, b)
    # 3e passe : alignement par programmation dynamique dans les trous, sur le squelette des chaînes
    def sq_en(a):
        out = []; i = a
        while e[i] != 0xFF:
            c = e[i]
            t = {0xFD: 'b', 0xFE: 'n', 0xFA: 'w', 0xFC: 'J', 0x64: '?', 0x71: '!'}.get(c)
            if t is None and 0x80 <= c < 0xC0:
                t = 'F%X' % c
            if t:
                out.append(t)
            i += 1
        return out, i - a

    def sq_jp(b):
        out = []; i = b; n = 0
        while True:
            w = struct.unpack_from('<H', j, i)[0]
            if w == 0xFFFF:
                break
            t = {0xFFFD: 'b', 0xFFFE: 'n', 0xFFFA: 'w', 0xFFFC: 'J', 0xE1: '?', 0xEE: '!'}.get(w)
            if t is None and 0xFE00 <= w < 0xFE40:     # FE0x nombre / FE1x objet / FE2x nom = EN 9x / Ax / Bx
                t = 'F%X' % (0x90 + (w & 0xF) + ((w >> 4) & 3) * 0x10)
            if t:
                out.append(t)
            i += 2; n += 1
        return out, n

    def sim(a, b):
        (x, lx), (y, ly) = sq_en(a), sq_jp(b)
        if not x and not y:
            return 0.0                          # étiquettes sans code : pas d'appariement au squelette
        s = difflib.SequenceMatcher(None, x, y).ratio()
        r = min(lx, ly * 2) / max(lx, ly * 2, 1)          # 1 kana ~ 2 lettres
        return 0.7 * s + 0.3 * r

    def suite_en_libre(a1, a2):
        out = []; i = a1
        while i < a2:
            k = e.index(b'\xff', i); out.append(i); i = k + 1
        return [a for a in out if a in par_adr and any(g in ('CODE', 'TABLE') for _, g in par_adr[a]['src'])]

    def suite_jp_libre(b1, b2):
        out = []; i = b1
        while i < b2:
            k = i
            while struct.unpack_from('<H', j, k)[0] != 0xFFFF:
                k += 2
            if jp.est_chaine(j, i):
                out.append(i)
            i = k + 2
        return out
    anc = sorted(paires.items())
    deja = set(paires.values())
    for (a1, b1), (a2, b2) in zip(anc, anc[1:]):
        if not (0 < a2 - a1 < 0x3000 and 0 < b2 - b1 < 0x6000):
            continue
        me = [a for a in suite_en_libre(a1, a2) if a not in paires]
        mj = [b for b in suite_jp_libre(b1, b2) if b not in deja]
        if not me or not mj or len(me) * len(mj) > 40000:
            continue
        S = [[sim(a, b) for b in mj] for a in me]
        n, m = len(me), len(mj)
        D = [[0.0] * (m + 1) for _ in range(n + 1)]
        for x in range(n - 1, -1, -1):
            for y in range(m - 1, -1, -1):
                D[x][y] = max(D[x + 1][y], D[x][y + 1], D[x + 1][y + 1] + S[x][y] - 0.45)
        x = y = 0
        while x < n and y < m:
            if D[x][y] == D[x + 1][y + 1] + S[x][y] - 0.45:
                if S[x][y] >= 0.55:
                    paires[me[x]] = mj[y]
                x += 1; y += 1
            elif D[x][y] == D[x + 1][y]:
                x += 1
            else:
                y += 1
    # 4e passe : TABLES ENTIÈRES (suites de pointeurs à pas constant) appariées index par index.
    # Sert surtout aux répliques du partenaire : 2 entrées par réplique (garçon / fille) ; le japonais a
    # deux textes, l'anglais pointe souvent les deux entrées vers UN texte -> la VF rétablit les variantes.
    def suites(r, ok_site):
        ptr = {}
        for o in range(0, len(r) - 3):
            if r[o + 3] == 0 and 0x20 <= r[o + 2] <= 0x2F and ok_site(o):
                ptr[o] = struct.unpack_from('<I', r, o)[0] - 0x200000
        vus = set(); out = []
        for o in sorted(ptr):
            if o in vus:
                continue
            for pas in (4, 6, 8, 10, 12, 16):
                ch = [o]
                while ch[-1] + pas in ptr:
                    ch.append(ch[-1] + pas)
                if len(ch) >= 3:
                    out.append((pas, ch)); vus.update(ch); break
        return ptr, out
    pe, ru_e = suites(e, lambda o: any(z0 <= o < z1 for z0, z1 in X.ZONES_TABLES))
    pj, ru_j = suites(j, lambda o: True)
    site_j = {}                                    # EN chaîne -> JP chaîne déjà connus : votes de sites
    pos_j = {}
    for pas, ch in ru_j:
        for i, o in enumerate(ch):
            pos_j[o] = (pas, ch, i)
    inv_j = defaultdict(list)
    for o, v in pj.items():
        inv_j[v].append(o)
    sites = {}                                     # site EN -> site JP
    for pas, ch in ru_e:
        votes_r = Counter()
        for i, o in enumerate(ch):
            v = paires.get(pe[o])
            for oj in inv_j.get(v, []):
                if oj in pos_j and pos_j[oj][0] == pas:
                    _, chj, ij = pos_j[oj]
                    votes_r[(chj[0], ij - i)] += 1
        if not votes_r:
            continue
        (d0, dec), n = votes_r.most_common(1)[0]
        if n < 2:
            continue
        chj = pos_j[d0][1]
        for i, o in enumerate(ch):
            if 0 <= i + dec < len(chj):
                sites[o] = chj[i + dec]
    # sites de CODE (ld XHL/XDE,imm32) : contexte d'instruction identique dans les deux ROM.
    # Atelier : `ld XHL,garçon ; ld XDE,fille` -> l'anglais charge 2 fois le même texte.
    ce = sorted(o for x in cat for o, g in x['src'] if g == 'CODE')
    cj = sorted(o for o, v in sj if o < 0x30000)
    jet = lambda r, o: (r[o - 1], r[o + 4])     # registre chargé + opcode suivant
    sm = difflib.SequenceMatcher(None, [jet(e, o) for o in ce], [jet(j, o) for o in cj], autojunk=False)
    for a0, b0, n in sm.get_matching_blocks():
        if n >= 2:
            for k in range(n):
                cible = struct.unpack_from('<I', e, ce[a0 + k])[0] - 0x200000
                if 0x59700 <= cible < 0x5A800:          # zone vérifiée (atelier, boutique) ; ailleurs = faux
                    sites.setdefault(ce[a0 + k], cj[b0 + k])
    var = {}                                       # (chaîne EN) -> {chaîne JP: [sites EN]}
    for o, oj in sites.items():
        a = struct.unpack_from('<I', e, o)[0] - 0x200000
        b = struct.unpack_from('<I', j, oj)[0] - 0x200000
        if a in par_adr and jp.est_chaine(j, b):
            d = var.setdefault(a, {})
            texte = jp.dec(j, b)
            cle = next((k for k in d if jp.dec(j, k) == texte), b)      # copies identiques = 1 variante
            d.setdefault(cle, []).append(o)
    n_var = 0
    with open(ICI / 'out' / 'variantes.tsv', 'w', encoding='utf-8') as f:
        for a in sorted(var):
            if len(var[a]) > 1:
                n_var += 1
                for b, os_ in sorted(var[a].items()):
                    f.write('%06X\t%06X\t%s\t%s\t%s\n' % (a, b, ' '.join('%06X' % o for o in os_),
                                                       T.dec(e, a, par_adr[a]['fin'] - a), jp.dec(j, b)))
            else:
                b = next(iter(var[a]))
                paires.setdefault(a, b)
    print('tables appariées : %d sites ; %d chaînes EN à plusieurs variantes JP (out/variantes.tsv)' % (len(sites), n_var))
    sans = [x['adr'] for x in cat if any(g in ('CODE', 'TABLE') for _, g in x['src']) and x['adr'] not in paires]
    with open(ICI / 'out' / 'paires.tsv', 'w', encoding='utf-8') as f:
        for a in sorted(paires):
            ent = par_adr[a]
            f.write('%06X\t%06X\t%s\t%s\n' % (a, paires[a], T.dec(e, a, ent['fin'] - a), jp.dec(j, paires[a])))
    with open(ICI / 'out' / 'sans_jp.tsv', 'w', encoding='utf-8') as f:
        for a in sans:
            f.write('%06X\t%s\n' % (a, T.dec(e, a, par_adr[a]['fin'] - a)))
    print('%d sites EN, %d sites JP ; %d chaînes appariées, %d rejetées (hors ordre), %d sans jumeau'
          % (len(se), len(sj), len(paires), amb, len(sans)))


if __name__ == '__main__':
    main()

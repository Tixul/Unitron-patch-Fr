"""Prépare les lots de traduction à partir de out/paires.tsv et out/variantes.tsv (tools/apparier.py).

    python tools/lots.py "Biomotor Unitron (Japan).ngc" [TAILLE]   -> out/src/lot_NN.tsv  (CLÉ  PLACE  EN  JP)

PLACE : `18x3` = dialogue (boîtes de 18 caractères × 3 lignes, {b} = boîte suivante) ;
        `Nc`   = libellé de menu, N = longueur anglaise (à ne pas dépasser sans le signaler).
La traduction se rend dans lang/<lang>/lot_NN.tsv : `CLÉ<TAB>FR` (une ligne par clé).
"""
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent.parent
TAILLE = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 3500     # caractères japonais par lot
# tables de noms à enregistrements fixes : traitées à part (tables.py), pas dans les lots
HORS_LOTS = [(0x21000, 0x23000), (0x5AB00, 0x5D000), (0x70000, 0x73000)]


def lisible_en(s):
    """codes anglais -> notation commune ({n} {b} {w} {J} …)"""
    for a, b in (('{FE}', '{n}'), ('{FD}', '{b}'), ('{FA}', '{w}'), ('{FC}', '{J}'), ('{FB}', '{P}'),
                 ('{59}', '—')):
        s = s.replace(a, b)
    return s


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    unites = []
    var_en = set()
    p = ICI / 'out' / 'variantes.tsv'
    for l in p.read_text(encoding='utf-8').splitlines():
        a, b, sites, en, jp = l.split('\t')
        var_en.add(a)
        unites.append((int(a, 16), '@%s/%s' % (a, b), en, jp))
    for l in (ICI / 'out' / 'paires.tsv').read_text(encoding='utf-8').splitlines():
        a, b, en, jp = l.split('\t')
        if a in var_en:
            continue
        unites.append((int(a, 16), '@' + a, en, jp))
    # corrections d'appariement vérifiées à la main (tools/data/paires_corr.tsv) : ADR_EN -> ADR_JP
    corr = {}
    pc = ICI / 'tools' / 'data' / 'paires_corr.tsv'
    if pc.exists():
        sys.path.insert(0, str(Path(__file__).parent))
        import jp as JPM
        jrom = Path(sys.argv[1]).read_bytes()
        for l in pc.read_text(encoding='utf-8').splitlines():
            if l.strip() and not l.startswith('#'):
                a, b = l.split()[:2]
                corr['@' + a] = JPM.dec(jrom, int(b, 16))
    unites = [(u[0], u[1], u[2], corr.get(u[1], u[3])) for u in unites]
    unites = [u for u in unites if not any(a <= u[0] < b for a, b in HORS_LOTS)]
    unites.sort()
    d = ICI / 'out' / 'src'
    d.mkdir(parents=True, exist_ok=True)
    paquets, cur, tot = [], [], 0
    for u in unites:
        cur.append(u); tot += len(u[3])
        if tot >= TAILLE:
            paquets.append(cur); cur, tot = [], 0
    if cur:
        paquets.append(cur)
    for old in d.glob('lot_*.tsv'):
        old.unlink()
    n = 0
    for paquet in paquets:
        n += 1
        with open(d / ('lot_%02d.tsv' % n), 'w', encoding='utf-8') as f:
            f.write('# CLÉ\tPLACE\tANGLAIS (aide)\tJAPONAIS (source)\n')
            for adr, cle, en, jp in paquet:
                dial = any(c in en for c in ('{FD}', '{FE}', '{FA}'))
                place = '18x3' if dial else '%dc' % len(lisible_en(en).replace('{b}', ''))
                f.write('%s\t%s\t%s\t%s\n' % (cle, place, lisible_en(en), jp))
    print(len(unites), 'unités,', n, 'lots')


if __name__ == '__main__':
    main()

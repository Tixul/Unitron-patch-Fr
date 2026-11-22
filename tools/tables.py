"""Tables de noms à enregistrements fixes : écrit lang/<lang>/tables/noms.tsv EN PLACE (même taille
d'enregistrement), dans la table principale ET ses copies (FORMAT.md). Appelé par build.py ; seul = contrôle.

    python tools/tables.py --rom "Biomotor Unitron (USA, Europe).ngc" [--lang fr]
"""
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ICI / 'tools'))
import table as T   # noqa: E402

# nom : (base fichier, taille, nombre, [(copie, taille, bourrage)])  — bourrage = octet après le texte
TABLES = {
    'pieces':       (0x70E15, 7, 71, [(0x5ABAC, 7, 0xFF)]),
    'desc_pieces':  (0x71006, 19, 71, [(0x5AD9D, 19, 0xFF)]),
    'monstres':     (0x21530, 7, 118, []),
    'att_monstres': (0x22466, 7, 87, []),
    'corps':        (0x7188C, 7, 227, [(0x5B623, 7, 0xFF)]),
    'desc_corps':   (0x71EC1, 19, 227, [(0x5BC58, 19, 0xFF)]),
    'techniques':   (0x21120, 7, 20, [(0x49FF4, 7, 0x00)]),   # copie bourrée d'espaces (0x215FB3)
    'desc_tech':    (0x211AC, 19, 20, []),
    'rangs':        (0x5E457, 7, 9, []),    # 0x21B9C2 : base 0x5E450, index 1 = « ------ »
    'races':        (0x5E496, 7, 5, []),    # 0x21B9D0 : base 0x5E48F, index 1 = Human
}


def lire(dossier):
    d = {}
    for ligne in (dossier / 'tables' / 'noms.tsv').read_text(encoding='utf-8').splitlines():
        if not ligne.strip() or ligne.startswith('#'):
            continue
        nom, n, txt = ligne.split('\t')
        d[(nom, int(n))] = txt
    return d


def controle(d):
    err = []
    for nom, (base, taille, nb, _) in TABLES.items():
        for i in range(1, nb + 1):
            if (nom, i) not in d:
                err.append('%s %d manquant' % (nom, i)); continue
            try:
                e = T.enc(d[(nom, i)])
            except Exception as x:
                err.append('%s %d : %s' % (nom, i, x)); continue
            if len(e) > taille - 1:
                err.append('%s %d trop long (%d > %d) : %s' % (nom, i, len(e), taille - 1, d[(nom, i)]))
    for k in d:
        if k[0] not in TABLES:
            err.append('table inconnue %s' % k[0])
    return err


def graver(rom, en, dossier):
    d = lire(dossier)
    err = controle(d)
    if err:
        raise SystemExit('tables.py :\n  ' + '\n  '.join(err))
    n = 0
    for nom, (base, taille, nb, copies) in TABLES.items():
        for i in range(1, nb + 1):
            e = T.enc(d[(nom, i)])
            o = base + (i - 1) * taille
            assert en[o + taille - 1] == 0xFF, (nom, i)
            rom[o:o + taille] = e + b'\xff' * (taille - len(e))
            for c, tc, bour in copies:
                oc = c + (i - 1) * tc
                assert en[oc + tc - 1] == 0xFF, (nom, i, 'copie')
                rom[oc:oc + tc] = e + bytes([bour]) * (tc - 1 - len(e)) + b'\xff'
            n += 1
    e2, n2 = en_place(en, dossier, rom)
    if e2:
        raise SystemExit('tables.py :\n  ' + '\n  '.join(e2))
    return n + n2


def en_place(en, dossier, ecrire=None):
    """lang/<lang>/tables/en_place.tsv :@ADR<TAB>texte ; réécrit la chaîne d'origine (jusqu'à son FF) sans la rallonger."""
    err, n = [], 0
    for ligne in (dossier / 'tables' / 'en_place.tsv').read_text(encoding='utf-8').splitlines():
        if not ligne.strip() or ligne.startswith('#'):
            continue
        cle, txt = ligne.split('\t')
        a = int(cle[1:], 16)
        lg = en.index(0xFF, a) - a
        e = T.enc(txt)
        if len(e) > lg:
            err.append('en place @%06X trop long (%d > %d)' % (a, len(e), lg)); continue
        if ecrire is not None:
            ecrire[a:a + lg + 1] = e + b'\xff' * (lg + 1 - len(e))
        n += 1
    return err, n


def main():
    a = sys.argv
    if '--rom' not in a:
        raise SystemExit(__doc__)
    dossier = ICI / 'lang' / (a[a.index('--lang') + 1] if '--lang' in a else 'fr')
    d = lire(dossier)
    err = controle(d)
    print('\n'.join(err) if err else 'tables : %d entrées, 0 erreur' % len(d))
    en = Path(a[a.index('--rom') + 1]).read_bytes()
    e2, n = en_place(en, dossier)
    print('\n'.join(e2) if e2 else 'en place : %d chaînes, 0 erreur' % n)


if __name__ == '__main__':
    main()

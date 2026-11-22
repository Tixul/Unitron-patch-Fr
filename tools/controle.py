"""Contrôle des traductions : python tools/controle.py [--lang fr] [lang/fr/lot_NN.tsv ...]  (défaut : tous)

Vérifie pour chaque ligne `CLÉ<TAB>FR` :
- caractères encodables (tools/table.py) ;
- dialogues (source 18x3) : ≤ 18 cases par ligne, ≤ 3 lignes par boîte (noms insérés comptés au pire) ;
- même début ({b} ou non) et même fin ({w}{b} / {w} / rien) que l'anglais ;
- libellés (source Nc) : ≤ N cases (avertissement seulement) ;
- clé présente dans les sources (out/src/, préparées par tools/lots.py).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import table as T  # noqa: E402

ICI = Path(__file__).resolve().parent.parent
LARG = {'{J}': 6, '{P}': 6, '{B0}': 8, '{B1}': 8, '{B2}': 8, '{B3}': 8, '{B4}': 8, '{A1}': 10,
        '{91}': 4, '{93}': 4}
MAXL, MAXB = 18, 3


def sources():
    s = {}
    for p in sorted((ICI / 'out' / 'src').glob('lot_*.tsv')):
        for l in p.read_text(encoding='utf-8').splitlines():
            if l.startswith('#') or not l.strip():
                continue
            cle, place, en, jp = l.split('\t')
            s[cle] = (place, en, jp)
    return s


_CAT = {}


def catalogue_en():
    if not _CAT:
        sys.path.insert(0, str(Path(__file__).parent))
        import lots
        for l in (ICI / 'out' / 'catalogue.tsv').read_text(encoding='utf-8').splitlines():
            a, n, src, txt = l.split('\t')
            _CAT['@' + a] = lots.lisible_en(txt)
        # chaînes hors catalogue relogées via refs_sup.tsv : texte anglais relu dans le catalogue de la ROM
        sup = ICI / 'tools' / 'data' / 'refs_sup.tsv'
        if sup.exists():
            for l in sup.read_text(encoding='utf-8').splitlines():
                if l.strip() and not l.startswith('#'):
                    a = l.split(chr(9))[0]
                    if '@' + a not in _CAT:
                        _CAT['@' + a] = '{b}x{n}x'    # annonce de combat : boîte de dialogue, pas de fin imposée
    return _CAT


def largeur(ligne):
    n = 0
    for m in re.finditer(r'\{[0-9A-Fa-f]{2}\}|\{[A-Za-z]\}|.', ligne):
        t = m.group(0)
        if t in LARG:
            n += LARG[t]
        elif t in ('{w}',):
            pass
        else:
            n += 1
    return n


def fin(s):
    for f in ('{w}{b}', '{w}', '{b}'):
        if s.endswith(f):
            return f
    return ''


def controler(cle, fr, src):
    err = []; av = []
    try:
        T.enc(fr)
    except ValueError as e:
        err.append(str(e))
    if cle not in src:
        cat = catalogue_en()
        if cle in cat:                        # chaîne du catalogue sans jumeau japonais : libellé ou dialogue
            en = cat[cle]
            dial = any(c in en for c in ('{b}', '{n}', '{w}'))
            src = dict(src); src[cle] = ('18x3' if dial else '%dc' % len(en), en, '')
        else:
            err.append('clé inconnue')
            return err, av
    place, en, _ = src[cle]
    if place == '18x3':
        if en.startswith('{b}') != fr.startswith('{b}'):
            err.append('début : l\'anglais %s par {b}' % ('commence' if en.startswith('{b}') else 'ne commence pas'))
        if fin(en) != fin(fr):
            err.append('fin : anglais « %s », français « %s »' % (fin(en), fin(fr)))
        if '{b}' not in en and fr.count('{n}') > en.count('{n}'):
            err.append('fenêtre sans {b} : %d lignes max (comme en anglais)' % (en.count('{n}') + 1))
        for k, boite in enumerate(fr.split('{b}')):
            lignes = boite.replace('{w}', '').split('{n}')
            if len(lignes) > 1 and lignes[-1] == '':
                lignes = lignes[:-1]          # saut de ligne final (textes d'aide de menu)
            max_en = max(len([x for x in be.replace('{w}', '').split('{n}')]) for be in en.split('{b}'))
            if 0x5E6DF <= int(cle[1:7], 16) < 0x5EF80:
                max_en = 17                    # fiches d'aide : page plein écran
            if len(lignes) > max(MAXB, max_en):
                err.append('boîte %d : %d lignes' % (k + 1, len(lignes)))
            for l in lignes:
                if largeur(l) > MAXL:
                    err.append('ligne trop longue (%d) : %s' % (largeur(l), l))
    else:
        n = int(place[:-1])
        if largeur(fr) > n:
            av.append('libellé %d > %d : %s' % (largeur(fr), n, fr))
    return err, av


def main():
    src = sources()
    a = sys.argv[1:]
    code = 'fr'
    if '--lang' in a:
        code = a[a.index('--lang') + 1]
        a = [x for x in a if x not in ('--lang', code)]
    fichiers = [Path(x) for x in a] or sorted((ICI / 'lang' / code).glob('lot_*.tsv'))
    ne = na = 0
    for p in fichiers:
        for i, l in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
            if l.startswith('#') or not l.strip():
                continue
            cle, _, fr = l.partition('\t')
            err, av = controler(cle, fr, src)
            for e in err:
                print('ERREUR %s:%d %s : %s' % (p.name, i, cle, e)); ne += 1
            for a in av:
                print('avert. %s:%d %s : %s' % (p.name, i, cle, a)); na += 1
    print('%d erreur(s), %d avertissement(s)' % (ne, na))
    return ne


if __name__ == '__main__':
    sys.exit(1 if main() else 0)

"""Fabrication de la ROM traduite de Biomotor Unitron (base : ROM US/EU, 1 Mio).

    python tools/build.py --rom "Biomotor Unitron (USA, Europe).ngc" [--lang fr] [--ips]

Sortie : out/<lang>.ngc (2 Mio) et, avec --ips, out/<lang>.ips (vérifié en le réappliquant).
Traductions lues dans lang/<lang>/*.tsv (format `@ADRESSE<TAB>texte`, adresse fichier hexadécimale ;
`@EN/JP` = variante garçon / fille) et lang/<lang>/tables/ (tables de noms, chaînes réécrites en place).

Règles (détails : FORMAT.md) :
- ROM portée à 2 Mio. Sauvegarde : bloc 17/0xFA000 -> bloc 33/0x1FA000.
- Ajouts en fichier 0x100000-0x1F3FFF (CPU 0x300000+) ; 0x1F4000-0x1F7FFF = graphismes (attract.py).
- Chaîne relogée : copie neuve, références du code et des tables réécrites ; l'original reste en place.
- Chaînes qui se chevauchent (une référence au milieu d'une autre) = un GROUPE relogé d'un bloc.

Options de contrôle : --ref (ROM 2 Mio + sauvegarde déplacée seulement), --tout-en-saut (reloge tout le
texte anglais d'origine : doit donner exactement le même jeu que --ref).
"""
import hashlib
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import extraire as X  # noqa: E402
import table as T     # noqa: E402
import police         # noqa: E402
import attract        # noqa: E402
import tables         # noqa: E402

ICI = Path(__file__).resolve().parent.parent
MD5_EN = 'f4bbe8cf'   # début du MD5 de « Biomotor Unitron (USA, Europe).ngc » (1 048 576 octets)
LANGUE = ICI / 'lang' / 'fr'
TAILLE = 0x200000
AJOUT_DEBUT, AJOUT_FIN = 0x100000, 0x1F4000   # 0x1F4000-0x1F7FFF : graphismes relogés (attract.py)


def patch_sauvegarde(rom):
    n_blocs = n_adr = 0
    for o in range(0x0, 0x30000):
        # ld B,0x11 ; call 0x20776F  (effacement)
        if rom[o:o + 2] == b'\x22\x11' and rom[o + 2:o + 6] == b'\x1d\x6f\x77\x20':
            rom[o + 1] = 0x21; n_blocs += 1
        if rom[o:o + 4] == b'\x00\xa0\x0f\x00' and (rom[o - 1] in (0x42, 0x43) or rom[o - 1] == 0xC8):
            rom[o + 2] = 0x1F; n_adr += 1
    rom[0x1FA000:0x1FC000] = rom[0xFA000:0xFC000]
    if (n_blocs, n_adr) != (4, 7):
        raise SystemExit('sauvegarde : %d blocs / %d adresses (attendu 4 / 7)' % (n_blocs, n_adr))


# Invites « Question? Oui Non » (fenêtre 16 colonnes) : en anglais Yes en colonne 10, No en 14 ; « Non » ne
# tient pas -> texte FR avec Oui en colonne 9 et Non en 13, et curseur décalé de 8 px vers la gauche (22/11).
CURSEURS = [(0x0E14C, 0x58, 0x50),   # sauvegarde/chargement : x = 0x58 + (choix-1)*32 (0x20E14A)
            (0x10D1B, 0x58, 0x50), (0x10D20, 0x78, 0x70),   # donjon (0x210D1A)
            (0x12433, 0x58, 0x50), (0x12438, 0x78, 0x70),   # donjon (0x212432)
            (0x130D2, 0x58, 0x50), (0x130D7, 0x78, 0x70),   # donjon (0x2130D1)
            (0x0DDC3, 0x0A, 0x0D),   # boîte de titre Charger/Sauvegarde/Effacer : 8 -> 11 colonnes (0x20DDC2)
            (0x0DDF7, 0x08, 0x0B),   # ... et réserve de tuiles de la fenêtre suivante décalée d'autant (0x20DDF4)
            (0x0DF8C, 0x98, 0x9B)]   # ... et celle de l'invite Oui/Non (0x20DF8A), sinon elle déborde sur l'emplacement 3


def patch_curseurs(rom):
    for o, avant, apres in CURSEURS:
        assert rom[o] == avant, hex(o)
        rom[o] = apres


def groupes(cat):
    """regroupe les chaînes qui se chevauchent ; renvoie [(debut, fin, [entrées])]"""
    gs = []
    for e in sorted(cat, key=lambda e: e['adr']):
        if gs and e['adr'] <= gs[-1][1]:
            gs[-1][1] = max(gs[-1][1], e['fin']); gs[-1][2].append(e)
        else:
            gs.append([e['adr'], e['fin'], [e]])
    return gs


def _larg(ligne):
    """largeur affichée ; None si la ligne contient un nom (largeur variable)"""
    if re.search(r'\{[JP]\}', ligne):
        return None
    return len(re.sub(r'\{[0-9A-Fa-f]{2}\}', 'x', ligne))


def mise_en_page(v):
    """1re ligne d'une boîte de 18 caractères pile : la boîte (18 colonnes) passe déjà à la ligne toute seule ;
    le {n} qui suit ajouterait une LIGNE VIDE (vu à l'écran 22/11 ; l'anglais n'a jamais ce cas). On le retire."""
    if '{b}' not in v and '{w}' not in v:
        return v
    morceaux = re.split(r'(\{b\})', v)
    for i in range(0, len(morceaux), 2):
        m = morceaux[i]
        tete, sep, reste = m.partition('{n}')
        if sep and _larg(tete) == 18 and reste and not reste.startswith(('{n}', '{w}', '{b}')) and '{w}' not in tete:
            morceaux[i] = tete + reste
    return ''.join(morceaux)


def lire_trad():
    tr = {}
    for p in sorted(list(LANGUE.glob('lot_*.tsv')) + list(LANGUE.glob('zz_*.tsv'))):
        for n, l in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
            if not l.strip() or l.startswith('#'):
                continue
            k, _, v = l.partition('\t')
            if not k.startswith('@'):
                raise SystemExit('%s:%d clé sans @' % (p.name, n))
            cle = k[1:]
            if '/' in cle:                      # @EN/JP = variante (répliques garçon / fille du partenaire)
                a, b = cle.split('/')
                tr[(int(a, 16), int(b, 16))] = mise_en_page(v)
            else:
                tr[int(cle, 16)] = mise_en_page(v)
    return tr


def ajouter_refs_sup(cat, r):
    """tools/data/refs_sup.tsv : références vérifiées à la main, ajoutées au catalogue comme références fortes
    (chaînes absentes du catalogue, ou pointeurs de table jugés « faibles » par l'extracteur)."""
    sup = ICI / 'tools' / 'data' / 'refs_sup.tsv'
    if not sup.exists():
        return
    par_adr = {e['adr']: e for e in cat}
    for l in sup.read_text(encoding='utf-8').splitlines():
        if not l.strip() or l.startswith('#'):
            continue
        a, refs = l.split(chr(9))
        a = int(a, 16)
        offs = [int(o, 16) for o in refs.split()]
        for o in offs:
            assert struct.unpack_from('<I', r, o)[0] == 0x200000 + a, hex(o)
        e = par_adr.get(a)
        if e is None:
            e = {'adr': a, 'fin': r.index(0xFF, a), 'src': []}
            cat.append(e); par_adr[a] = e
        e['src'] = [(o, g) for o, g in e['src'] if o not in offs] + [(o, 'TABLE') for o in offs]
    cat.sort(key=lambda e: e['adr'])


def lire_variantes():
    """tools/data/variantes.tsv (adresses seules, tiré de tools/apparier.py) : site EN -> (chaîne EN, chaîne JP)"""
    v = {}
    p = ICI / 'tools' / 'data' / 'variantes.tsv'
    if p.exists():
        for l in p.read_text(encoding='utf-8').splitlines():
            a, b, sites = l.split('\t')[:3]
            for o in sites.split():
                v[int(o, 16)] = (int(a, 16), int(b, 16))
    return v


def arg(nom, defaut=None):
    if nom in sys.argv:
        return sys.argv[sys.argv.index(nom) + 1]
    return defaut


def main():
    global LANGUE
    src = arg('--rom')
    if not src:
        raise SystemExit(__doc__)
    code = arg('--lang', 'fr')
    LANGUE = ICI / 'lang' / code
    if not LANGUE.is_dir():
        raise SystemExit('dossier introuvable : %s' % LANGUE)
    (ICI / 'out').mkdir(exist_ok=True)
    sortie = arg('--out', str(ICI / 'out' / (code + '.ngc')))
    tout = '--tout-en-saut' in sys.argv
    ref = '--ref' in sys.argv
    r = X.lire(src)
    if len(r) != 0x100000 or not hashlib.md5(r).hexdigest().startswith(MD5_EN):
        raise SystemExit('ROM inattendue : il faut « Biomotor Unitron (USA, Europe).ngc », 1 048 576 octets, '
                         'non modifiée (voir README)')
    rom = bytearray(r) + b'\xff' * (TAILLE - len(r))
    patch_sauvegarde(rom)
    if ref:
        Path(sortie).write_bytes(rom); print('référence écrite'); return
    cat = X.catalogue(r)
    ajouter_refs_sup(cat, r)
    tr = {} if tout else lire_trad()
    if not tout:
        police.graver(rom)
        patch_curseurs(rom)
        print('intro 199 ans : flux %d / %d' % attract.graver(rom))
        print('titre APPUYEZ SUR A : flux %d, %s' % attract.t_graver(rom))
        print('tables de noms : %d entrées' % tables.graver(rom, r, LANGUE))
    libre = AJOUT_DEBUT
    n_rel = n_src = 0
    forts = [e for e in cat if any(g in ('CODE', 'TABLE') for _, g in e['src'])]
    poses = set()
    for g0, g1, membres in groupes(forts):
        fortes = [(e, o) for e in membres for o, g in e['src'] if g in ('CODE', 'TABLE')]
        if not fortes:
            continue
        chef = membres[0]
        if tout:
            octets = bytes(r[g0:g1 + 1])          # groupe entier + FF final
        elif len(membres) == 1 and chef['adr'] in tr:
            octets = T.enc(tr[chef['adr']]) + b'\xff'
        else:
            # groupe : chaque membre TRADUIT est relogé seul (ses références visent son début)
            for e in membres:
                if e['adr'] in tr:
                    octets = T.enc(tr[e['adr']]) + b'\xff'
                    rom[libre:libre + len(octets)] = octets
                    for o, g in e['src']:
                        if g in ('CODE', 'TABLE'):
                            struct.pack_into('<I', rom, o, 0x200000 + libre); n_src += 1
                    libre += len(octets); n_rel += 1
                    poses.add(e['adr'])
            continue
        if libre + len(octets) > AJOUT_FIN:
            raise SystemExit('plus de place')
        rom[libre:libre + len(octets)] = octets
        for e, o in fortes:
            struct.pack_into('<I', rom, o, 0x200000 + libre + (e['adr'] - g0))
            n_src += 1
        libre += len(octets); n_rel += 1
        poses.update(e['adr'] for e in membres)
    # variantes : une copie par variante traduite, ses sites repointés dessus
    if not tout:
        var = lire_variantes()
        for cle, texte in tr.items():
            if not isinstance(cle, tuple):
                continue
            sites = [o for o, k in var.items() if k == cle]
            if not sites:
                print('AVERTISSEMENT : variante inconnue @%06X/%06X' % cle); continue
            octets = T.enc(texte) + b'\xff'
            rom[libre:libre + len(octets)] = octets
            for o in sites:
                struct.pack_into('<I', rom, o, 0x200000 + libre); n_src += 1
            libre += len(octets)
            poses.add(cle)
    for a in sorted((k for k in tr if k not in poses), key=str):
        print('AVERTISSEMENT : traduction non posée @%s (pas de référence forte, ou groupe de plusieurs chaînes)'
              % ('%06X' % a if isinstance(a, int) else '%06X/%06X' % a))
    tmp = Path(sortie + '.tmp')
    tmp.write_bytes(rom)
    tmp.replace(sortie)
    print('%d groupes relogés, %d références réécrites, %d octets ajoutés' % (n_rel, n_src, libre - AJOUT_DEBUT))
    print('ROM : %s' % sortie)
    if '--ips' in sys.argv:
        import ips
        p = ips.fabrique(r, bytes(rom))
        if ips.applique(r, p) != bytes(rom):
            raise SystemExit('ERREUR : le patch ne redonne pas la ROM')
        sortie_ips = str(Path(sortie).with_suffix('.ips'))
        Path(sortie_ips + '.tmp').write_bytes(p)
        Path(sortie_ips + '.tmp').replace(sortie_ips)
        print('patch : %s (%d octets, vérifié)' % (sortie_ips, len(p)))


if __name__ == '__main__':
    main()

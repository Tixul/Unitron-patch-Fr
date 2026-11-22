"""Table de caractères de Biomotor Unitron (ROM US/EU) + accents français.

Police 8x8 2 bpp : glyphe(c) = fichier 0xC8DA9 + 16*(c-1), 128 glyphes (codes 1..0x80) ; code 0 = espace.
Relevé sur la police le 22/11 (out/police.png). Commandes (>= 0x80) : FF fin, FE ligne, FD boîte,
FA attente, FC nom du joueur, FB nom du partenaire (?), B0 nom de l'ennemi, B1-B4 noms (attaques ?),
A1 nom d'objet, 91/93 nombres.
Format lisible : {xx} = octet brut (commande ou glyphe sans équivalent).
"""
import re

DEC = {0: ' '}
for i in range(26):
    DEC[1 + i] = chr(97 + i)
    DEC[0x21 + i] = chr(65 + i)
for i in range(10):
    DEC[0x41 + i] = chr(48 + i)
DEC.update({0x4C: '[', 0x4D: ']', 0x4E: '‘', 0x4F: "'", 0x50: '"', 0x51: '#', 0x52: '%', 0x53: '&',
            0x54: '(', 0x55: ')', 0x56: '*', 0x57: '+', 0x58: '-', 0x5A: '.', 0x5B: '/',
            0x5F: ':', 0x60: ';', 0x61: '<', 0x62: '=', 0x63: '>', 0x64: '?', 0x65: '★', 0x66: '♥',
            0x71: '!', 0x74: ','})
# 0x59 = tiret long (« -- » anglais), lu {59}

# accents gravés dans les cases vides (tools/police.py)
ACCENTS = 'éèêëàâçîïôùûœÉÈÊÀÇÔ…'
CASES_LIBRES = [0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x20, 0x3B, 0x3C, 0x3D, 0x3E, 0x3F, 0x40,
                0x79, 0x7A, 0x7B, 0x7C, 0x7D, 0x7E, 0x7F, 0x80]
for c, k in zip(ACCENTS, CASES_LIBRES):
    DEC[k] = c

ENC = {v: k for k, v in DEC.items()}
ENC['—'] = 0x59
CMD = {'n': 0xFE, 'b': 0xFD, 'w': 0xFA, 'J': 0xFC, 'P': 0xFB}   # {n} ligne {b} boîte {w} attente {J} joueur {P} partenaire


def dec(b, i, n):
    out = []
    for k in range(i, i + n):
        c = b[k]
        out.append(DEC.get(c, '{%02X}' % c) if c != 0x59 else '{59}')
    return ''.join(out)


def enc(s):
    """texte lisible -> octets (sans le FF final). {xx} = octet brut, {n}{b}{w}{J}{P} = commandes."""
    out = bytearray()
    for m in re.finditer(r'\{([0-9A-Fa-f]{2}|n|b|w|J|P)\}|(.)', s, re.S):
        if m.group(1):
            g = m.group(1)
            out.append(CMD[g] if g in CMD else int(g, 16))
        else:
            ch = m.group(2)
            if ch not in ENC:
                raise ValueError('caractère sans glyphe : %r dans %r' % (ch, s))
            out.append(ENC[ch])
    return bytes(out)

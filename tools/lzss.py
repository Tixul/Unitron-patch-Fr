"""LZSS du jeu (routine 0x207232) : fenêtre 1024 octets remplie de 0, départ 0x3EE,
drapeau 1 = littéral ; référence 2 octets : pos = b0 | (b1>>4)<<8 (masquée 0x3FF), long = (b1&15)+3.
Bloc tuiles (0x207226) : u16 nombre de tuiles, puis flux ; sortie = nb*16 octets."""


def depack(r, o, taille):
    win = bytearray(1024); p = 0x3EE; out = bytearray(); i = o
    while len(out) < taille:
        fl = r[i]; i += 1
        for b in range(8):
            if len(out) >= taille:
                break
            if fl >> b & 1:
                c = r[i]; i += 1
                out.append(c); win[p] = c; p = (p + 1) & 0x3FF
            else:
                b0, b1 = r[i], r[i + 1]; i += 2
                pos = (b0 | (b1 >> 4) << 8) & 0x3FF; n = (b1 & 15) + 3
                for k in range(n):
                    c = win[(pos + k) & 0x3FF]
                    out.append(c); win[p] = c; p = (p + 1) & 0x3FF
                    if len(out) >= taille:
                        break
    return bytes(out[:taille]), i - o


def pack(data):
    """Compresseur glouton (recherche simple) compatible avec depack."""
    win = bytearray(1024); p = 0x3EE; out = bytearray(); i = 0; n = len(data)
    while i < n:
        fpos = len(out); out.append(0); fl = 0
        for b in range(8):
            if i >= n:
                break
            best = (0, 0)
            for s in range(1024):
                L = 0
                # simulation : copie depuis la fenêtre avec recouvrement
                tmp = {}
                while L < 18 and i + L < n:
                    q = (s + L) & 0x3FF
                    d = (p + L) & 0x3FF
                    c = tmp.get(q, win[q])
                    if c != data[i + L]:
                        break
                    tmp[d] = c
                    L += 1
                if L > best[0]:
                    best = (L, s)
                    if L == 18:
                        break
            if best[0] >= 3:
                L, s = best
                out += bytes([s & 0xFF, ((s >> 8) << 4) | (L - 3)])
                for k in range(L):
                    win[p] = data[i]; p = (p + 1) & 0x3FF; i += 1
            else:
                fl |= 1 << b
                out.append(data[i]); win[p] = data[i]; p = (p + 1) & 0x3FF; i += 1
        out[fpos] = fl
    return bytes(out)

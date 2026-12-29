#!/usr/bin/env python3
"""Lista entradas de zip remoto via HTTP range (índice central) e baixa
entradas pequenas (XML/txt) p/ inspeção — sem baixar o zip inteiro.
Não executa nada do conteúdo."""
import struct, subprocess, sys, zlib

URL = "https://drumgizmo.org/kits/Aasimonster/aasimonster2_1.zip"
SIZE = 2416291882


def fetch(start, end):
    return subprocess.run(["curl", "-s", "-r", f"{start}-{end}", URL],
                          capture_output=True, check=True).stdout


def entries():
    tail = fetch(SIZE - 65536, SIZE - 1)
    i = tail.rfind(b"PK\x05\x06")
    assert i >= 0
    n, cd_size, cd_off = struct.unpack("<H", tail[i+10:i+12])[0], \
        struct.unpack("<I", tail[i+12:i+16])[0], \
        struct.unpack("<I", tail[i+16:i+20])[0]
    if cd_off == 0xFFFFFFFF:  # zip64
        j = tail.rfind(b"PK\x06\x06")
        cd_size, cd_off = struct.unpack("<QQ", tail[j+40:j+56])
        n = struct.unpack("<Q", tail[j+32:j+40])[0]
    print(f"entradas={n} cd_size={cd_size} cd_off={cd_off}", file=sys.stderr)
    cd = fetch(cd_off, cd_off + cd_size - 1)
    out, p = [], 0
    while p < len(cd) and cd[p:p+4] == b"PK\x01\x02":
        method, csize, usize = struct.unpack("<H", cd[p+10:p+12])[0], \
            struct.unpack("<I", cd[p+20:p+24])[0], \
            struct.unpack("<I", cd[p+24:p+28])[0]
        nlen, elen, clen = struct.unpack("<HHH", cd[p+28:p+34])
        lhoff = struct.unpack("<I", cd[p+42:p+46])[0]
        name = cd[p+46:p+46+nlen].decode("utf-8", "replace")
        extra = cd[p+46+nlen:p+46+nlen+elen]
        # zip64 extra
        q = 0
        while q + 4 <= len(extra):
            tag, sz = struct.unpack("<HH", extra[q:q+4])
            if tag == 0x0001:
                vals = struct.unpack("<" + "Q" * (sz // 8), extra[q+4:q+4+sz])
                k = 0
                if usize == 0xFFFFFFFF: usize = vals[k]; k += 1
                if csize == 0xFFFFFFFF: csize = vals[k]; k += 1
                if lhoff == 0xFFFFFFFF: lhoff = vals[k]; k += 1
            q += 4 + sz
        out.append(dict(name=name, method=method, csize=csize,
                        usize=usize, lhoff=lhoff))
        p += 46 + nlen + elen + clen
    return out


def read_entry(e):
    head = fetch(e["lhoff"], e["lhoff"] + 30 + 512)
    assert head[:4] == b"PK\x03\x04"
    nlen, elen = struct.unpack("<HH", head[26:30])
    start = e["lhoff"] + 30 + nlen + elen
    data = fetch(start, start + e["csize"] - 1)
    if e["method"] == 8:
        data = zlib.decompress(data, -15)
    elif e["method"] != 0:
        raise ValueError(f"método {e['method']}")
    assert len(data) == e["usize"], (len(data), e["usize"])
    return data


if __name__ == "__main__":
    es = entries()
    for e in es:
        print(f"{e['usize']:>12} {e['name']}")

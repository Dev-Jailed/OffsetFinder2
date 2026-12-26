#!/usr/bin/env python3
# OffsetFinder2 - patch_zero_seed.py
# Constantin Clerc (c22dev) - 0.1.0
"""turn a compiled extended-format seed (compile_seed) into a zero carrier

maps m01/m00 to planes 105/106 (types 0x80002/0x80001) and t0/t1 to planes
103/104, all retargeted to the m00 / t0 symbol groups, like the h18 zero
template. untested on hardware, RUN TESTS the result.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ane_offset_finder as h


def patch(src, dst):
    d = bytearray(open(src, "rb").read())
    _subtype, rt, symtab = h.parse_model(bytes(d))
    _addr, size, foff, reloff, nreloc = rt
    symoff, nsyms, stroff, _strsize = symtab
    names = []
    for i in range(nsyms):
        entry = symoff + i * 16
        strx = struct.unpack_from("<I", d, entry)[0]
        names.append(d[stroff + strx:d.index(b"\0", stroff + strx)].decode("latin1"))

    rel_by_addr = {}
    for i in range(nreloc):
        a = struct.unpack_from("<I", d, reloff + i * 8)[0]
        rel_by_addr[a] = reloff + i * 8

    def retarget(rt_off, field, symbol):
        entry = rel_by_addr[rt_off + field]
        info = struct.unpack_from("<I", d, entry + 4)[0]
        assert info >> 24 == 0x0D, hex(info)
        struct.pack_into("<I", d, entry + 4, 0x0D000000 | symbol)
        struct.pack_into("<I", d, foff + rt_off + field, symbol)

    maps = h.find_maps(bytes(d), rt, symtab)
    m01, m00, t0, t1 = (next(m for m in maps if m["group"] == g)
                        for g in ("m01", "m00", "t0", "t1@output"))
    t0_sym, m00_sym = names.index("t0"), names.index("m00")

    for m, mtype, plane, sym in (
        (m01, 0x00080002, 105, m00_sym),
        (m00, 0x00080001, 106, m00_sym),
        (t0, 0x00060001, 103, t0_sym),
        (t1, 0x00070002, 104, t0_sym),
    ):
        fo = m["file"]
        struct.pack_into("<I", d, fo + 0x34, mtype)
        struct.pack_into("<I", d, fo + 0x64, plane)
        struct.pack_into("<I", d, fo + 0x9C, 0)
        struct.pack_into("<I", d, fo + 0xB8, 0)
        retarget(m["rt"], 0x58, sym)
        retarget(m["rt"], 0xD8, sym)

    open(dst, "wb").write(bytes(d))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: patch_zero_seed.py seed.hwx out.hwx")
    patch(sys.argv[1], sys.argv[2])

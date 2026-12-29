#!/usr/bin/env python3
"""Lua scripts of War in the North (.s2.lua).

The game stores Lua 5.1 bytecode whose header claims an 8-byte size_t while the
strings use 4-byte lengths. This tool converts between that form and what a
stock luac5.1 on a 64-bit machine reads and writes.

    luatool.py list   FILE.s2.lua              disassemble (needs luac5.1)
    luatool.py build  SOURCE.lua OUT.s2.lua [NAME=PATH ...]
                      compile SOURCE; NAME=PATH lists scripts the game must load
                      with it (the script itself, included scripts), for example
                      bree=scripts\\bree
    luatool.py wrap   SOURCE.lua ORIGINAL.s2.lua OUT.s2.lua [NAME=PATH ...]
                      compile SOURCE around an original script: the original
                      becomes the first function of SOURCE, which must begin
                      with  local original = function(...) end
    luatool.py check  FILE.s2.lua              test: rebuild the file, compare
"""
import struct, subprocess, sys, tempfile, os

HEADER = 12
ALIGN = 128   # the script starts on such a boundary after the table


def convert(data, src, dst):
    """Rewrite a chunk from string-length format src to dst ('I' or 'Q')."""
    out = bytearray(data[:HEADER]); pos = [HEADER]

    def take(fmt):
        v = struct.unpack_from('<' + fmt, data, pos[0]); pos[0] += struct.calcsize('<' + fmt); return v[0]

    def copy(fmt):
        v = take(fmt); out.extend(struct.pack('<' + fmt, v)); return v

    def string():
        n = take(src); out.extend(struct.pack('<' + dst, n)); out.extend(data[pos[0]:pos[0] + n]); pos[0] += n

    def function():
        string(); copy('i'); copy('i'); copy('4s')
        n = copy('i'); out.extend(data[pos[0]:pos[0] + 4 * n]); pos[0] += 4 * n
        for _ in range(copy('i')):
            t = copy('B')
            if t == 1: copy('B')
            elif t == 3: copy('d')
            elif t == 4: string()
            elif t != 0: raise SystemExit('unknown constant type %d' % t)
        for _ in range(copy('i')): function()
        n = copy('i'); out.extend(data[pos[0]:pos[0] + 4 * n]); pos[0] += 4 * n
        for _ in range(copy('i')): string(); copy('i'); copy('i')
        for _ in range(copy('i')): string()

    function()
    return bytes(out), pos[0]


def split(path):
    d = open(path, 'rb').read(); at = d.index(b'\x1bLuaQ')
    return d, at


def list_(path):
    d, at = split(path); std, _ = convert(d[at:], 'I', 'Q')
    with tempfile.NamedTemporaryFile(suffix='.luac', delete=False) as f: f.write(std)
    try: subprocess.run(['luac5.1', '-l', '-l', f.name])
    finally: os.unlink(f.name)


def container(chunk, deps):
    """File around a chunk: 128 bytes of header, the table of scripts the game must load with it, the chunk."""
    table = b''
    if deps:
        strings = b''; entries = b''; base = 0x10 + 0x30 * len(deps)
        for name, path, kind in deps:
            n = name.encode() + b'\0'; q = path.encode() + b'\0'
            n_at = base + len(strings); strings += n + b'\0' * (-len(n) % 4)
            q_at = base + len(strings); strings += q + b'\0' * (-len(q) % 4)
            entries += struct.pack('<6Q', n_at, len(n), q_at, len(q), kind, 0)
        table = struct.pack('<2Q', 0x10, len(deps)) + entries + strings
    table += b'\0' * (-len(table) % ALIGN)
    main = struct.pack('<I', 4) + chunk
    head = b'pc\0\0' + struct.pack('<f3I', 1.0, len(main), 12 if deps else 8, 128 + len(table))
    return head + b'\0' * (128 - len(head)) + table + main


def build(source, out, *deps):
    with tempfile.NamedTemporaryFile(suffix='.luac', delete=False) as f: tmp = f.name
    try:
        subprocess.run(['luac5.1', '-s', '-o', tmp, source], check=True); std = open(tmp, 'rb').read()
    finally: os.unlink(tmp)
    game, _ = convert(std, 'Q', 'I')
    open(out, 'wb').write(container(game, [tuple(d.split('=', 1)) + (0x11,) for d in deps]))
    print('%s: %d bytes of script, %d scripts listed' % (out, len(game), len(deps)))


def first_child(chunk):
    """(start, end) of the first nested function of a chunk in the game's format."""
    pos = [HEADER]

    def take(fmt):
        v = struct.unpack_from('<' + fmt, chunk, pos[0])[0]; pos[0] += struct.calcsize('<' + fmt); return v

    n = take('I'); pos[0] += n + 12; n = take('i'); pos[0] += 4 * n
    for _ in range(take('i')):
        t = take('B')
        if t == 1: pos[0] += 1
        elif t == 3: pos[0] += 8
        elif t == 4: n = take('I'); pos[0] += n
    if take('i') < 1: raise SystemExit('the wrapper has no function')
    start = pos[0]; _, used = convert(chunk[:HEADER] + chunk[start:], 'I', 'I')
    return start, start + used - HEADER


def tables(d):
    deps = []
    if struct.unpack_from('<I', d, 12)[0] == 12:
        _, count = struct.unpack_from('<2Q', d, 128)
        for i in range(count):
            n_at, n_len, q_at, q_len, kind, _ = struct.unpack_from('<6Q', d, 144 + 48 * i)
            deps.append((d[128 + n_at:128 + n_at + n_len - 1].decode(), d[128 + q_at:128 + q_at + q_len - 1].decode(), kind))
    return deps


def wrap(source, original, out, *deps):
    """Compile SOURCE and put the whole ORIGINAL script into it as its first function.
    SOURCE must begin with:  local original = function(...) end   and call original(...) itself."""
    with tempfile.NamedTemporaryFile(suffix='.luac', delete=False) as f: tmp = f.name
    try:
        subprocess.run(['luac5.1', '-s', '-o', tmp, source], check=True); std = open(tmp, 'rb').read()
    finally: os.unlink(tmp)
    mine, _ = convert(std, 'Q', 'I')
    d, at = split(original); _, used = convert(d[at:], 'I', 'I')
    start, end = first_child(mine)
    chunk = mine[:start] + d[at + HEADER:at + used] + mine[end:]
    convert(chunk, 'I', 'I')   # must still parse
    listed = tables(d); listed += [tuple(x.split('=', 1)) + (0x11,) for x in deps if tuple(x.split('=', 1)) not in [l[:2] for l in listed]]
    open(out, 'wb').write(container(chunk, listed))
    print('%s: original %d bytes inside a wrapper of %d bytes, %d resources listed' % (out, used, len(mine), len(listed)))


def check(path):
    """Rebuild the container of an existing file and compare: a test of the format."""
    d, at = split(path); start = struct.unpack_from('<I', d, 16)[0]; deps = tables(d)
    _, used = convert(d[at:], 'I', 'I')
    same = container(d[at:at + used], deps) == d
    print(path, 'scripts listed:', deps, '| rebuilt identical:', same, '| chunk %d of %d, lua at %d, start %d' % (used, len(d) - at, at, start))


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == 'list': list_(a[1])
    elif len(a) >= 3 and a[0] == 'build': build(*a[1:])
    elif len(a) >= 4 and a[0] == 'wrap': wrap(*a[1:])
    elif len(a) == 2 and a[0] == 'check': check(a[1])
    else: raise SystemExit(__doc__)

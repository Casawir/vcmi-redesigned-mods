"""Reads the pictures of the player's own game: DEF animations inside H3sprite.lod."""
import functools
import struct
import zlib

from PIL import Image

LOD = [None]      # set by build.py


@functools.lru_cache(maxsize=None)
def _table(path):
    with open(path, "rb") as f:
        f.seek(8)
        count = struct.unpack("<I", f.read(4))[0]
        f.seek(92)
        rows = [f.read(32) for _ in range(count)]
    return {r[:16].split(b"\0")[0].decode("latin1").lower(): struct.unpack("<IIII", r[16:32]) for r in rows}


def _read(name):
    off, size, _, packed = _table(LOD[0])[name.lower()]
    with open(LOD[0], "rb") as f:
        f.seek(off)
        return zlib.decompress(f.read(packed)) if packed else f.read(size)


@functools.lru_cache(maxsize=None)
def _groups(name):
    """-> (data, palette, {group: offsets of its frames})"""
    data = _read(name + ".def")
    blocks = struct.unpack_from("<IIII", data, 0)[3]
    p, groups = 784, {}
    for _ in range(blocks):
        gid, count = struct.unpack_from("<II", data, p)
        p += 16 + 13 * count
        groups[gid] = struct.unpack_from(f"<{count}I", data, p)
        p += 4 * count
    return data, data[16:784], groups


@functools.lru_cache(maxsize=None)
def _frame(name, group, index):
    data, pal, groups = _groups(name)
    off = groups[min(groups) if group is None else group][index]
    _size, kind, full_w, full_h, w, h, left, top = struct.unpack_from("<IIIIIIii", data, off)
    base = off + 32
    out = bytearray(w * h)
    if kind == 0:
        out[:] = data[base:base + w * h]
    elif kind == 1:
        for y, start in enumerate(struct.unpack_from(f"<{h}I", data, base)):
            q, x = base + start, 0
            while x < w:
                code, n = data[q], data[q + 1] + 1
                q += 2
                if code == 255:
                    out[y * w + x:y * w + x + n] = data[q:q + n]
                    q += n
                else:
                    out[y * w + x:y * w + x + n] = bytes([code]) * n
                x += n
    else:
        if kind == 2:
            spans = [(y, 0, w) for y in range(h)]
            starts = struct.unpack_from(f"<{h}H", data, base)
        else:
            spans = [(y, b * 32, b * 32 + 32) for y in range(h) for b in range(w // 32)]
            starts = struct.unpack_from(f"<{h * (w // 32)}H", data, base)
        for (y, x, end), start in zip(spans, starts):
            q = base + start
            while x < end:
                code, n = data[q] >> 5, (data[q] & 31) + 1
                q += 1
                if code == 7:
                    out[y * w + x:y * w + x + n] = data[q:q + n]
                    q += n
                else:
                    out[y * w + x:y * w + x + n] = bytes([code]) * n
                x += n
    rgba = bytearray()
    for c in out:     # palette entry 0 is transparency, 1 and 4 are shadow
        rgba += bytes((0, 0, 0, 96)) if c in (1, 4) else bytes((*pal[3 * c:3 * c + 3], 255 if c else 0))
    im = Image.new("RGBA", (full_w, full_h))
    im.paste(Image.frombytes("RGBA", (w, h), bytes(rgba)), (left, top))
    return im


def frame(name, index=0, group=None):
    """one frame of a DEF; without a group, of its first group"""
    return _frame(name, group, index).copy()


def frames(name):
    groups = _groups(name)[2]
    return [frame(name, i) for i in range(len(groups[min(groups)]))]

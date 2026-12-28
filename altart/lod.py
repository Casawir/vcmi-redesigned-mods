"""Reads files out of the player's own H3sprite.lod, or another LOD archive of the game."""
import functools
import struct
import zlib

PATH = [None]     # set by altart.setup()


@functools.lru_cache(maxsize=None)
def table(path):
    with open(path, "rb") as f:
        f.seek(8)
        count = struct.unpack("<I", f.read(4))[0]
        f.seek(92)
        rows = [f.read(32) for _ in range(count)]
    return {r[:16].split(b"\0")[0].decode("latin1").lower(): struct.unpack("<IIII", r[16:32]) for r in rows}


def read(name, archive=None):
    archive = archive or PATH[0]
    off, size, _, packed = table(archive)[name.lower()]
    with open(archive, "rb") as f:
        f.seek(off)
        return zlib.decompress(f.read(packed)) if packed else f.read(size)

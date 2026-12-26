"""DEF reading and writing in palette indices, so every edited frame stays a normal game sprite."""
import struct


def read_def(data):
    """-> dict(type, w, h, palette, groups=[(gid, [name...])], frames={name: Frame})"""
    kind, w, h, blocks = struct.unpack_from("<IIII", data, 0)
    pal = [tuple(data[16 + 3 * i:19 + 3 * i]) for i in range(256)]
    p, groups, frames = 784, [], {}
    for _ in range(blocks):
        gid, count = struct.unpack_from("<II", data, p)
        p += 16
        names = [data[p + 13 * i:p + 13 * i + 13].split(b"\0")[0].decode("latin1") for i in range(count)]
        p += 13 * count
        offsets = struct.unpack_from(f"<{count}I", data, p)
        p += 4 * count
        for off in offsets:
            if off not in frames:
                frames[off] = _frame(data, off)
        groups.append((gid, list(zip(names, offsets))))
    return dict(type=kind, w=w, h=h, palette=pal, groups=groups, frames=frames)


def _frame(data, off):
    """-> (full width, full height, bytearray of palette indices over the full canvas)"""
    _size, comp, fw, fh, w, h, lm, tm = struct.unpack_from("<IIIIIIii", data, off)
    base = off + 32
    if comp == 1 and w > fw and h > fh:  # old SoD defs without margins
        w, h, lm, tm, base = fw, fh, 0, 0, base - 16
    out = bytearray(w * h)
    if comp == 0:
        out[:] = data[base:base + w * h]
    elif comp == 1:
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
        if comp == 2:
            spans = [(y, 0, w) for y in range(h)]
            starts = struct.unpack_from(f"<{h}H", data, base)
        else:
            starts = struct.unpack_from(f"<{h * (w // 32)}H", data, base)
            spans = [(y, b * 32, b * 32 + 32) for y in range(h) for b in range(w // 32)]
        for (y, x, end), start in zip(spans, starts):
            q = base + start
            while x < end:
                v = data[q]
                q += 1
                code, n = v >> 5, (v & 31) + 1
                if code == 7:
                    out[y * w + x:y * w + x + n] = data[q:q + n]
                    q += n
                else:
                    out[y * w + x:y * w + x + n] = bytes([code]) * n
                x += n
    full = bytearray(fw * fh)
    for y in range(h):
        if 0 <= y + tm < fh:
            row = out[y * w:(y + 1) * w][:fw - lm]
            full[(y + tm) * fw + lm:(y + tm) * fw + lm + len(row)] = row
    return fw, fh, full


def write_def(sprite):
    """Compression 1, frames cropped to their pixels; shared frames stay shared."""
    head = bytearray(struct.pack("<IIII", sprite["type"], sprite["w"], sprite["h"], len(sprite["groups"])))
    for c in sprite["palette"]:
        head += bytes(c)
    table = sum(16 + 17 * len(items) for _, items in sprite["groups"])
    pos, blobs, where = len(head) + table, [], {}
    for off, (fw, fh, px) in sprite["frames"].items():
        blob = _encode(fw, fh, px)
        where[off] = pos
        blobs.append(blob)
        pos += len(blob)
    for gid, items in sprite["groups"]:
        head += struct.pack("<IIII", gid, len(items), 0, 0)
        for name, _ in items:
            head += name.encode("latin1")[:12].ljust(13, b"\0")
        for _, off in items:
            head += struct.pack("<I", where[off])
    return bytes(head) + b"".join(blobs)


def _encode(fw, fh, px):
    rows = [y for y in range(fh) if any(px[y * fw:(y + 1) * fw])]
    if not rows:
        top, bottom, left, right = 0, 0, 0, 0
    else:
        top, bottom = rows[0], rows[-1]
        left = min(next(x for x in range(fw) if px[y * fw + x]) for y in rows)
        right = max(next(x for x in range(fw - 1, -1, -1) if px[y * fw + x]) for y in rows)
    w, h = right - left + 1, bottom - top + 1
    lines, body = [], bytearray()
    for y in range(top, bottom + 1):
        lines.append(4 * h + len(body))
        row, x = px[y * fw + left:y * fw + left + w], 0
        while x < w:
            n = 1
            if row[x] < 8:
                while x + n < w and n < 256 and row[x + n] == row[x]:
                    n += 1
                body += bytes([row[x], n - 1])
            else:
                while x + n < w and n < 256 and row[x + n] >= 8:
                    n += 1
                body += bytes([255, n - 1]) + row[x:x + n]
            x += n
    data = struct.pack(f"<{h}I", *lines) + body
    return struct.pack("<IIIIIIii", len(data), 1, fw, fh, w, h, left, top) + data

"""The Inquisition Hound of the Cathedral: the Patrol Hound of Cathedral Town in black and ivory, its dog in a cloth coat.

The coat is painted from the light and dark of the dog itself, so it moves with the dog. COAT says where it lies on each
battle frame, in front of whatever hides it: `edge` is its outline, and pixels left of `man` belong to the handler.
build() is given repaint(), which moves one colour to the materials of the unit in gen.py."""
import io
import zipfile

from PIL import Image, ImageDraw

from . import defio, engine
from .engine import luma
from .units import ramp

FOLDER = "balans/cathedral/dogs-alt"

STAND = [(205, 215), (236, 215), (237, 226), (240, 236), (241, 245), (233, 247), (224, 248), (205, 248)]


def walk(dy):
    return [(x, y + dy) for x, y in ((200, 215), (239, 215), (240, 226), (242, 236), (242, 245), (232, 248), (222, 249), (200, 249))]


# frames: (man, edge). An edge that crosses the dog gets the red hem; the others lie outside it
COAT = {
    "0.0": (212, walk(0)), "0.1": (211, walk(1)), "0.2": (214, walk(1)), "0.3": (215, walk(1)), "0.4": (215, walk(0)),
    "0.5": (213, walk(1)), "0.6": (215, walk(1)), "0.7": (214, walk(1)), "0.8": (214, walk(0)), "0.9": (212, walk(0)),
    "1.0 1.1 1.2 1.3 1.4 1.5 1.6 2.0 2.1 2.2 2.3 2.4 2.5 2.6 7.0 8.2 9.0 10.2": (221, STAND),
    "3.0 4.0 5.0": (221, [(205, 226), (228, 230), (232, 238), (231, 246), (226, 249), (205, 251)]),
    "3.1 4.1": (220, [(205, 226), (227, 232), (230, 240), (229, 247), (225, 249), (205, 251)]),
    "3.2 4.2": (222, [(205, 226), (228, 228), (233, 236), (231, 243), (205, 251)]),
    "3.3 4.3": (221, [(205, 220), (228, 228), (229, 238), (230, 246), (205, 250)]),
    "3.4 4.4": (221, [(205, 215), (230, 222), (231, 236), (231, 246), (229, 250), (205, 252)]),
    "3.5 4.5": (221, [(205, 215), (234, 218), (234, 232), (235, 246), (231, 249), (224, 250), (205, 250)]),
    "3.6 4.6": (221, [(205, 215), (236, 218), (237, 232), (240, 238), (241, 246), (233, 248), (224, 249), (205, 249)]),
    "5.1": (217, [(205, 225), (228, 225), (228, 238), (230, 250), (226, 254), (205, 256)]),
    "5.2": (209, [(200, 222), (228, 222), (228, 240), (229, 249), (222, 253), (200, 254)]),
    "5.3": (213, [(205, 232), (228, 232), (229, 248), (230, 259), (216, 259), (214, 250), (205, 244)]),
    "5.4": (212, [(212, 240), (229, 240), (229, 272), (218, 272), (217, 254), (212, 252)]),
    "5.5": (212, [(212, 246), (229, 246), (229, 278), (217, 278), (217, 262), (212, 258)]),
    "7.1 8.1 9.1 10.1": (215, [(200, 215), (230, 220), (230, 232), (233, 240), (234, 249), (226, 252), (200, 252)]),
    "7.2 8.0 9.2 10.0": (222, [(222, 216), (232, 216), (232, 249), (224, 249), (224, 240), (226, 232), (222, 226)]),
    "11.0": (203, [(218, 228), (223, 233), (233, 234), (234, 242), (226, 243), (219, 246), (212, 248), (200, 243), (200, 230)]),
    "11.1": (202, [(217, 232), (222, 237), (231, 238), (231, 246), (224, 247), (218, 250), (211, 252), (199, 247), (199, 234)]),
    "11.2": (200, [(214, 203), (219, 209), (226, 209), (232, 208), (232, 222), (228, 228), (222, 234), (214, 236), (202, 233), (202, 216)]),
    "11.3": (200, [(216, 193), (221, 199), (231, 199), (235, 210), (230, 216), (226, 223), (220, 230), (212, 231), (200, 226), (204, 208)]),
    "11.4": (200, [(213, 207), (220, 212), (225, 214), (231, 214), (232, 225), (229, 229), (223, 235), (216, 238), (202, 236), (200, 224)]),
    "11.5": (200, [(216, 219), (222, 226), (232, 226), (234, 236), (230, 240), (222, 241), (214, 241), (202, 238), (202, 224)]),
    "11.6": (201, [(216, 216), (222, 221), (225, 223), (233, 223), (235, 234), (231, 238), (222, 240), (213, 239), (202, 235), (202, 222)]),
    "12.0": (203, [(190, 222), (231, 222), (231, 236), (234, 243), (235, 250), (222, 250), (210, 251), (190, 251)]),
    "12.1": (203, [(190, 224), (230, 224), (231, 238), (233, 244), (233, 252), (221, 254), (210, 254), (190, 254)]),
    "12.2": (202, [(190, 208), (224, 206), (227, 216), (232, 220), (238, 221), (239, 231), (235, 236), (226, 240), (214, 242), (190, 242)]),
    "12.3": (202, [(190, 203), (226, 198), (229, 208), (233, 213), (242, 214), (244, 224), (240, 229), (232, 232), (211, 234), (190, 236)]),
    "12.4": (202, [(190, 210), (229, 208), (231, 219), (236, 223), (241, 224), (242, 232), (238, 237), (230, 240), (210, 241), (190, 241)]),
    "12.5": (203, [(190, 220), (235, 220), (236, 232), (239, 240), (241, 245), (238, 248), (228, 249), (212, 250), (190, 248)]),
    "12.6": (203, [(190, 218), (238, 218), (238, 231), (241, 237), (243, 244), (240, 247), (229, 248), (212, 247), (190, 247)]),
    "12.7": (203, [(190, 216), (236, 216), (237, 230), (241, 237), (242, 243), (239, 246), (229, 248), (212, 244), (190, 242)]),
    "13.0": (200, [(210, 217), (218, 220), (227, 231), (222, 237), (219, 244), (219, 252), (212, 254), (209, 246), (208, 232)]),
    "13.1": (200, [(210, 221), (218, 224), (226, 234), (221, 241), (218, 248), (219, 255), (212, 257), (209, 249), (208, 235)]),
    "13.2": (200, [(209, 214), (219, 214), (221, 222), (225, 227), (233, 227), (236, 238), (222, 243), (213, 241), (208, 238)]),
    "13.3": (200, [(209, 208), (218, 209), (221, 218), (225, 223), (235, 222), (239, 231), (231, 237), (222, 239), (212, 238), (208, 234)]),
    "13.4": (200, [(208, 212), (219, 214), (219, 231), (224, 237), (234, 237), (237, 243), (222, 246), (212, 244), (207, 240)]),
    "13.5": (200, [(210, 217), (218, 219), (226, 230), (220, 238), (219, 247), (223, 254), (214, 258), (211, 250), (209, 236)]),
    "13.6": (200, [(210, 215), (219, 218), (225, 228), (220, 235), (219, 245), (224, 252), (214, 256), (211, 248), (209, 234)]),
    "13.7": (200, [(210, 213), (219, 216), (224, 226), (220, 233), (219, 243), (224, 250), (214, 254), (211, 246), (209, 232)]),
}
PLACE = {key: coat for keys, coat in COAT.items() for key in keys.split()}

WOOL = ramp((44, 37, 31), (100, 89, 73), (162, 149, 125), (208, 197, 172), (238, 231, 211))
HEM = ramp((44, 8, 8), (92, 14, 12), (142, 22, 18), (182, 36, 28), (212, 62, 48))
DARK, LIGHT = 14, 126         # luma of the dog's flank in shadow and in the light, the same for every frame


def inside(edge, w, h, thin=False):
    """The pixels of the outline -> 1 on its rim, 2 within."""
    area = Image.new("L", (w, h))
    ImageDraw.Draw(area).polygon(edge, fill=1)
    px = area.load()
    whole = {(x, y) for y in range(h) for x in range(w) if px[x, y]}
    rim = {(x, y) for x, y in whole if any(p not in whole for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))}
    if not thin:
        rim |= {(x, y) for x, y in whole if any(p in rim for p in ((x, y + 1), (x + 1, y)))}
    return {p: 1 if p in rim else 2 for p in whole}


def fur(c):
    return c[0] <= c[1] * 1.42 + 4 and c[1] <= c[0] * 1.35 + 6 and c[2] <= c[0] * 1.35 + 6 and luma(c) < 168


def coat(layer, plain, free, edge, thin=False):
    """Paint the coat on the recoloured `layer`; `plain` is the frame before recolouring, `free` the columns without the handler."""
    parts = {p: v for p, v in inside(edge, plain.w, plain.h, thin).items() if p[0] in free}
    cloth = {p for p in parts if (c := plain.rgb(*p)) and fur(c)}
    # a few pixels of the dog have the colour of the chain
    cloth |= {(x, y) for x, y in parts if plain.solid(x, y) and (x, y) not in cloth and luma(plain.rgb(x, y)) < 100
              and sum((x + i, y + j) in cloth for i in (-1, 0, 1) for j in (-1, 0, 1)) > 6}
    # the leash is one or two pixels wide: only what fills a square of three by three is cloth, with the pixels along its edge
    around = lambda x, y: [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    wide = {p for x, y in cloth if all(q in cloth for q in around(x, y)) for p in around(x, y)}
    cloth = {(x, y) for x, y in cloth if (x, y) in wide or sum(p in wide for p in around(x, y)) > 2}
    cloth = {p for part in engine.parts_of(cloth) if len(part) > 11 for p in part}
    for x, y in cloth:
        t = max(0.0, min(1.0, 0.04 + 0.96 * (luma(plain.rgb(x, y)) - DARK) / (LIGHT - DARK)))
        layer.put(x, y, (HEM if parts[x, y] == 1 else WOOL)(t))
    for x, y in cloth:          # the hem hangs one pixel below the belly
        if (x, y + 1) in parts and not plain.solid(x, y + 1):
            layer.put(x, y + 1, HEM(0.2))


def reds(layer, plain, free):
    """Red cloth is pale now, by its palette entries. The fire, the face and the dog's eyes share some of them and stay red."""
    solid = {(x, y): c for y in range(plain.h) for x in range(plain.w) if (c := plain.rgb(x, y))}
    near = lambda p, r, rule: any((c := solid.get((p[0] + i, p[1] + j))) and rule(c) for i in range(-r, r + 1) for j in range(-r, r + 1))
    for p, c in solid.items():
        if c[0] > 195 and max(c[1:]) < 62:
            stays = (near(p, 5, lambda c: c[0] > 195 and c[1] > 130 and c[2] < 62)              # yellow of the fire
                     or near(p, 1, lambda c: c[0] > 220 and 80 < c[1] < 160 and c[2] > 45))       # skin
            layer.put(*p, c if stays else WOOL(0.95))
    for eye in engine.parts_of(p for p, c in solid.items() if c[0] > 110 and c[0] > 2 * max(c[1:]) and p[0] in free):
        ring = {(x + i, y + j) for x, y in eye for i in (-1, 0, 1) for j in (-1, 0, 1)} - eye
        if len(eye) < 7 and sum(p in solid and fur(solid[p]) for p in ring) > 0.7 * len(ring):
            for p in eye:
                layer.put(*p, [v * 1.15 for v in solid[p]])


def recoloured(sprite, repaint):
    """The first eight entries stand for shadow and outline."""
    return dict(sprite, palette=[*sprite["palette"][:8], *(repaint(*c) for c in sprite["palette"][8:])])


def battle(data, repaint):
    before = defio.read_def(data)
    after, layers = recoloured(before, repaint), {}
    for group, items in before["groups"]:
        for number, (_, off) in enumerate(items):
            if off not in layers:
                w, h, px = before["frames"][off]
                layers[off] = engine.Layer(w, h, bytearray(px), after["palette"])
                plain = engine.Layer(w, h, px, before["palette"])
                man, edge = PLACE[f"{group}.{number}"]
                reds(layers[off], plain, range(man, w))
                coat(layers[off], plain, range(man, w), edge)
    return engine.finish(after, layers)


MAP_EDGE = [(42, 34), (54, 34), (54, 52), (47, 52), (42, 51)]


def map_figure(data, repaint):
    """On the map the dog looks to the left and stands still: only the flame moves."""
    before = defio.read_def(data)
    after, layers = recoloured(before, repaint), {}
    for off, (w, h, px) in before["frames"].items():
        px = engine.no_outline(px, before["palette"])
        layers[off] = engine.Layer(w, h, bytearray(px), after["palette"])
        plain = engine.Layer(w, h, px, before["palette"])
        reds(layers[off], plain, range(50))
        coat(layers[off], plain, range(50), MAP_EDGE, thin=True)
    return engine.finish(after, layers, 24)


# on the large portrait: the clothes of the handler, the dog, and the coat
CLOTHES = [(0, 23), (6, 23), (9, 22), (13, 26), (17, 26), (20, 24), (24, 28), (24, 63), (0, 63), (0, 46), (6, 45), (6, 31), (0, 31)]
DOG = [(24, 52), (29, 50), (33, 50), (34, 42), (36, 37), (38, 36), (40, 32), (41, 35), (45, 35), (49, 39), (54, 39), (54, 43), (48, 49),
       (43, 51), (38, 51), (37, 54), (36, 63), (24, 63)]
FLANK = [(20, 40), (31, 48), (35, 54), (35, 70), (20, 70)]
# and on the small one, which has no scenery
SMALL_FLANK = [(10, 20), (20, 20), (22, 25), (21, 40), (10, 40)]
COAL = ramp((12, 12, 15), (33, 34, 40), (62, 64, 73), (108, 111, 122))      # lighter than in battle: the scenery is dark
KEY = 0, 255, 255


def portrait(data, repaint, clothes, dog, flank, man):
    """clothes, dog: outlines, or None for the whole picture."""
    image = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = image.size
    plain = {(x, y): c for y in range(h) for x in range(w) if (c := image.getpixel((x, y))) != KEY}
    out = Image.new("RGBA", (w, h))
    for p, c in plain.items():
        out.putpixel(p, (*c, 255))
    worn = inside(clothes, w, h) if clothes else {p for p in plain if p[0] < man}
    beast = inside(dog, w, h) if dog else {p for p in plain if p[0] >= man}
    parts = inside(flank, w, h, thin=True)
    for p in worn:
        if not (c := plain.get(p)):
            continue
        new = WOOL(0.95) if c[0] > 195 and max(c[1:]) < 62 else repaint(*c)
        if new[0] > 1.5 * new[1] and luma(new) < 70:       # what is left of the red in the folds
            new = [v * 0.25 + luma(new) * 0.75 * k for v, k in zip(new, (1.08, 1.0, 0.9))]
        out.putpixel(p, (*(round(v) for v in new), 255))
    for p in beast:
        c = plain.get(p)
        if not c or not fur(c):
            continue
        t = (luma(c) - DARK) / (LIGHT - DARK)
        cloth = p in parts and p[0] >= man
        tone = (HEM if parts[p] == 1 else WOOL)(max(0.0, min(1.0, 0.1 + t))) if cloth else COAL(max(0.0, min(1.0, t)))
        out.putpixel(p, (*(round(v) for v in tone), 255))
    data = io.BytesIO()
    out.save(data, "PNG")
    return data.getvalue()


def build(sources, repaint):
    """-> {path below content/: bytes}"""
    with zipfile.ZipFile(sources / "cathedral-town.zip") as archive:
        names = {n.rsplit("/", 1)[-1]: n for n in archive.namelist() if "/creatures/" in n}
        read = lambda name: archive.read(names[name])
        files = {
            "hound.def": battle(read("CATHL1U.def"), repaint),
            "map.def": map_figure(read("AVWCATH02.def"), repaint),
            "iconLarge.png": portrait(read("CRCT002.png"), repaint, CLOTHES, DOG, FLANK, 24),
            "iconSmall.png": portrait(read("CRCT002S.png"), repaint, None, None, SMALL_FLANK, 15),
        }
    return {f"sprites/{FOLDER}/{name}": data for name, data in files.items()}

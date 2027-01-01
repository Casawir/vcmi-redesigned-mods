"""The added elements of the alternative units of Atlantis. Every part is cut out of a picture of the game or of the town.

Each function draws on `layer` at the head (x, y) turned by `angle`; `size` is 1 on the battle field, less on the
adventure map and more on a portrait. atlantis_anchors.json has the head of every battle frame."""
import functools
import io

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from . import defio, pieces
from .engine import Frame, noise
from .more import turned

BATTLE = "sprites/atlantis/battle/"


def masked(im, polygon):
    """The part of the picture inside the polygon, as large as the polygon."""
    mask = Image.new("L", im.size)
    ImageDraw.Draw(mask).polygon(polygon, fill=255)
    out = Image.new("RGBA", im.size)
    out.paste(im, mask=mask)
    return out.crop(out.getchannel("A").getbbox()), out.getchannel("A").getbbox()


@functools.lru_cache(maxsize=None)
def fin(town):
    """The wing of the Hippocampus, its root at the lower right."""
    im, box = masked(town.picture(BATTLE + "hippocampus/hold-00.png"), [
        (174, 196), (186, 183), (197, 188), (207, 193), (217, 202), (226, 213), (233, 222), (230, 229), (224, 234),
        (219, 232), (217, 234), (213, 230), (209, 233), (205, 224), (197, 218), (199, 212), (189, 213), (191, 205), (183, 201)])
    return im, (229 - box[0], 224 - box[1])


@functools.lru_cache(maxsize=None)
def harpoon(town):
    """The harpoon the town's Harpooner throws, point up, held at its lower end."""
    im = town.picture(BATTLE + "missiles/harpoon-0.png")
    im = im.crop(im.getchannel("A").getbbox())
    return im, (im.width / 2, im.height - 1)


@functools.lru_cache(maxsize=None)
def unicorn_horn():
    """The horn of the Helm of the Alabaster Unicorn, artifact 19, turned to lean right, its root at the lower left."""
    im, _ = masked(pieces.pose("artifact.def", 0, 19), [(4, 1), (7, 1), (18, 16), (18, 19), (14, 20), (10, 13)])
    im = ImageOps.mirror(im)
    # it is a pixel or two wide and would break up when scaled and turned, so two darker copies back it
    thick = Image.new("RGBA", (im.width + 2, im.height))
    for dx, light in ((2, 0.55), (1, 0.8), (0, 1.0)):
        thick.paste(ImageEnhance.Brightness(im).enhance(light), (dx, 0), im)
    return thick, (1, thick.height - 1)


@functools.lru_cache(maxsize=None)
def bolt():
    """The blade of the Titan's lightning, artifact 135: from its upper right end to the lower left."""
    im = pieces.pose("artifact.def", 0, 135)
    return pieces.cut(im, (0, 0, 44, 44), lambda x, y, c: c[2] > c[0] + 15), (28, 16)


def stamp(layer, piece, scale, angle, at, **how):
    im, pivot = piece
    layer.stamp(im, scale, angle, pivot, at, **how)


def skirmisher(layer, x, y, angle, town, size, key):
    """A red fin on his back."""
    stamp(layer, pieces.tinted(fin(town), (214, 92, 70), 0.85), 0.6 * size, angle + 8, turned((x, y), -4 * size, 10 * size, angle), behind=True, cover=0.4)


def impaler(layer, x, y, angle, town, size, key):
    """Three harpoons on her back."""
    for lean, dx in ((-52, -10), (-34, -7), (-16, -3)):
        stamp(layer, harpoon(town), 1.15 * size, angle + lean, turned((x, y), dx * size, 18 * size, angle), behind=True, cover=0.3, shade=False)


def hippocampus(layer, x, y, angle, town, size, key):
    """A golden unicorn's horn on the sea horse."""
    stamp(layer, pieces.tinted(unicorn_horn(), (246, 198, 92), 0.8), 1.25 * size, angle - 4, turned((x, y), -4 * size, 4 * size, angle), cover=0.3)


@functools.lru_cache(maxsize=None)
def mirror():
    """The round shield of artifact 15 as a silver face in a golden frame."""
    face = pieces.pose("artifact.def", 0, 15)
    face = pieces.tinted((face.crop(face.getchannel("A").getbbox()), None), (170, 200, 240), 0.65)[0]
    alpha = Image.new("L", (face.width + 6, face.height + 6))
    alpha.paste(face.getchannel("A"), (3, 3))
    rim, outline = (alpha.filter(ImageFilter.MaxFilter(size)) for size in (5, 7))
    # the light falls from the upper left, so the lower right half of the frame is the darker one
    lower = Image.new("L", alpha.size)
    lower.putdata([255 if x + y > (alpha.width + alpha.height) / 2 else 0 for y in range(alpha.height) for x in range(alpha.width)])
    out = Image.new("RGBA", alpha.size)
    out.paste((52, 36, 20, 255), mask=outline)
    out.paste((214, 168, 84, 255), mask=rim)
    out.paste((133, 105, 52, 255), mask=ImageChops.darker(rim, lower))
    out.alpha_composite(face, (3, 3))
    return out, (out.width / 2, out.height / 2)


def praetorian(layer, x, y, angle, town, size, key):
    """A great mirror behind his shoulders."""
    stamp(layer, mirror(), 1.35 * size, angle * 0.5, turned((x, y), -8 * size, 4 * size, angle), behind=True, shade=False)


def oracle(layer, x, y, angle, town, size, key):
    """Lightning around her, another shape on every frame."""
    for number, (lean, dx, dy) in enumerate(((-78, -12, 10), (-38, -9, -4), (12, -3, -14), (62, 8, -6))):
        wobble = noise("bolt", key, number)
        stamp(layer, bolt(), (0.62 + 0.3 * wobble) * size, lean + 132 + angle + 24 * (wobble - 0.5),
              turned((x, y), dx * size, dy * size, angle), behind=True, shade=False, cover=0.3)


def kraken(layer, x, y, angle, town, size, key):
    """The horns of an Arch Devil, yellow as old bone so they stand apart from the crystals."""
    stamp(layer, pieces.tinted(pieces.bull_horns(), (214, 192, 140), 0.9), 1.6 * size, angle - 12, turned((x, y), -6 * size, -9 * size, angle), cover=0.4)


def leviathan(layer, x, y, angle, town, size, key):
    """A great green fin behind its neck."""
    stamp(layer, pieces.tinted(fin(town), (96, 190, 150), 0.8), 1.1 * size, angle * 0.3 + 6, turned((x, y), -14 * size, 30 * size, angle * 0.3), behind=True, cover=0.4)


def battle(draw):
    def drawn(key, layer, plain, ctx):
        x, y, angle, _ = ctx.at
        draw(layer, x, y, angle, ctx.town, 1.0, key)
    return drawn


STILL = {"tritonSkirmisher": skirmisher, "tideImpaler": impaler, "stormHippocampus": hippocampus,
         "mirrorPraetorian": praetorian, "stormOracle": oracle, "inkKraken": kraken, "maelstromLeviathan": leviathan}
UNITS = {unit: battle(draw) for unit, draw in STILL.items()}


#        the head in the pictures of the adventure map: the figure and the pictures of its attack
HEADS = {
    "tritonSkirmisher": {"map": (41, 25), "Right": (23, 32), "Left": (39, 32)},
    "tideImpaler": {"map": (32, 21), "Right": (26, 26), "Left": (36, 26)},
    "stormHippocampus": {"map": (45, 20), "Right": (38, 38), "Left": (22, 38)},
    "mirrorPraetorian": {"map": (42, 22), "Right": (30, 31), "Left": (34, 31)},
    "stormOracle": {"map": (37, 18), "Right": (18, 26), "Left": (43, 26)},
    "inkKraken": {"map": (23, 33), "Right": (23, 39), "Left": (40, 39)},
    "maelstromLeviathan": {"map": (42, 23), "Right": (48, 49), "Left": (11, 49)},
}
SMALL = 0.55        # the size of the element on the pictures of the adventure map


def still(alt_id, kind, image, solid, town):
    """The element on a picture that is not part of a battle animation. solid: the alpha of the creature in it;
    kind "Left" is a picture of a unit that looks to the left."""
    x, y = HEADS[alt_id][kind]
    if kind == "Left":
        mirrored = drawn(alt_id, ImageOps.mirror(image), ImageOps.mirror(solid), (image.width - 1 - x, y), SMALL, town)
        return ImageOps.mirror(mirrored)
    return drawn(alt_id, image, solid, (x, y), SMALL, town)


def drawn(alt_id, image, solid, head, size, town):
    figure = image.convert("RGBA")
    figure.putalpha(solid)
    layer = Frame(figure)
    STILL[alt_id](layer, *head, 0, town, size, "still")
    out = image.convert("RGBA")
    for (x, y), colour in layer.new.items():
        out.putpixel((x, y), (*colour, 255))
    return out


# ------------------------------------------------------------------------------- the look of the town
#        The pictures of the town are smooth paintings in full colour. Next to the pictures of the game they get the
#        same treatment: a palette, a little warmer and duller, and on the creatures no half-transparent pixels.
COLOURS, SATURATION, CONTRAST, SEPIA = 64, 0.85, 1.08, 0.14


def toned(image):
    rgb = ImageEnhance.Color(image.convert("RGB")).enhance(SATURATION)
    rgb = rgb.point(lambda v: max(0, min(255, round((v - 110) * CONTRAST + 110))))
    grey = rgb.convert("L")
    sepia = Image.merge("RGB", [grey.point(lambda v, k=k: min(255, round(v * k))) for k in (1.10, 0.96, 0.74)])
    return Image.blend(rgb, sepia, SEPIA)


def aged_def(data):
    """The same tone on the palette of a DEF. Its first eight entries mark the shadow and the outline."""
    sprite = defio.read_def(data)
    strip = Image.new("RGB", (len(sprite["palette"]), 1))
    strip.putdata([tuple(c) for c in sprite["palette"]])
    return defio.write_def(dict(sprite, palette=[*sprite["palette"][:8], *list(toned(strip).getdata())[8:]]))


def aged(files, colours=COLOURS, hard=True):
    """files: {name: PNG} of one animation, portrait or set of paintings. Returns them toned, all with one palette, so
    that no colour flickers from frame to frame. hard: every pixel becomes opaque or clear."""
    pictures = {}
    for name, data in files.items():
        image = Image.open(io.BytesIO(data)).convert("RGBA")
        alpha = image.getchannel("A")
        pictures[name] = toned(image), alpha.point(lambda a: 255 if a >= 128 else 0) if hard else alpha
    sample = [c for rgb, alpha in pictures.values() for c, a in zip(rgb.getdata(), alpha.getdata()) if a][::3]
    strip = Image.new("RGB", (len(sample), 1))
    strip.putdata(sample)
    palette = strip.quantize(colours, Image.Quantize.MEDIANCUT, kmeans=4, dither=Image.Dither.NONE)
    out = {}
    for name, (rgb, alpha) in pictures.items():
        image = rgb.quantize(palette=palette, dither=Image.Dither.NONE).convert("RGBA")
        image.putalpha(alpha)
        buffer = io.BytesIO()
        image.save(buffer, "PNG")
        out[name] = buffer.getvalue()
    return out


# ------------------------------------------------------------------------------- icons and portraits
#        The icons of the game show the creature of the battle field in front of its town, so the icons here are cut
#        from the standing frame of each unit. For the large and the small one: the middle of the part shown, and how
#        much the figure is shrunk.
VIEWS = {
    "triton": ((198, 199, 1.0), (196, 195, 0.9)),           "tritonLegionary": ((200, 199, 1.0), (199, 193, 0.9)),
    "harpooner": ((198, 207, 1.0), (199, 196, 0.9)),        "leviathanHunter": ((192, 208, 1.0), (187, 199, 0.9)),
    "hippocampus": ((222, 198, 0.85), (230, 188, 0.8)),     "warHippocampus": ((221, 190, 0.8), (231, 185, 0.62)),
    "orichalcumGuard": ((201, 200, 1.0), (202, 190, 0.9)),  "orichalcumPraetorian": ((198, 192, 0.9), (207, 188, 0.85)),
    "oracle": ((196, 199, 1.0), (189, 192, 0.9)),           "greatOracle": ((199, 192, 0.9), (198, 187, 0.95)),
    "kraken": ((214, 217, 0.78), (221, 217, 0.62)),         "deepKraken": ((211, 210, 0.74), (220, 216, 0.62)),
    "leviathan": ((231, 194, 0.85), (236, 184, 0.65)),      "ancientLeviathan": ((228, 191, 0.85), (233, 182, 0.65)),
}


def opened_png(data):
    return Image.open(io.BytesIO(data)).convert("RGBA")


def png_of(image):
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def outline(frame):
    """The selection outline of a battle frame as the town mod has it: every clear pixel that touches the figure."""
    alpha = opened_png(frame).getchannel("A").point(lambda v: 255 if v >= 128 else 0)
    image = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
    image.putalpha(ImageChops.subtract(alpha.filter(ImageFilter.MaxFilter(3)), alpha))
    return png_of(image)


def framed(picture, border):
    """`picture` inside the outer line of `border`, a picture of the same size."""
    out = opened_png(border)
    inner = (1, 1, out.width - 1, out.height - 1)
    out.paste(picture.convert("RGBA").crop(inner), inner)
    return out


def scenery(background, border):
    """The town behind a creature on its icon: its rocks and dome, cut out of the background of the town screen."""
    image = opened_png(background).convert("RGB").crop((0, 0, 260, 288)).resize((100, 111), Image.LANCZOS)
    return png_of(framed(ImageEnhance.Color(image).enhance(1.3).crop((12, 24, 70, 88)), border))


def icons(unit, frame, behind, large, small):
    """The large and the small icon of `unit` from its standing frame. large, small: the icons they replace, whose
    outer line stays."""
    figure = opened_png(frame)
    brighter = ImageEnhance.Color(ImageEnhance.Brightness(figure.convert("RGB")).enhance(1.1)).enhance(1.1).convert("RGBA")
    brighter.putalpha(figure.getchannel("A"))
    backdrop = opened_png(behind)
    made = []
    for (cx, cy, scale), size, border in zip(VIEWS[unit], ((58, 64), (32, 32)), (large, small)):
        w, h = size[0] / scale, size[1] / scale
        part = brighter.crop((round(cx - w / 2), round(cy - h / 2), round(cx + w / 2), round(cy + h / 2)))
        part = part.resize(size, Image.LANCZOS)
        part.putalpha(part.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
        picture = backdrop.crop((0, 0, 58, 64) if size == (58, 64) else (13, 8, 45, 40))
        picture.alpha_composite(part)
        picture = picture.convert("RGB").quantize(96, Image.Quantize.MEDIANCUT, kmeans=4).convert("RGB")
        made.append(png_of(framed(picture, border)))
    return made


def specialty(large, old_large, old_small, small):
    """The specialty icons of a hero who leads a creature, from the icons of that creature."""
    upper = opened_png(large).crop((0, 0, 58, 58)).resize((44, 44), Image.LANCZOS)
    return png_of(framed(upper, old_large)), png_of(framed(opened_png(small), old_small))


def hero(data):
    """A portrait of a hero next to those of the game: the face larger, brighter, stronger colours, a painted grain."""
    image = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = image.size
    # without the frame line, which the portraits of the game do not have
    box = (6, 5, 52, 56) if (w, h) == (58, 64) else (3, 2, w - 3, h - 2)
    image = image.crop(box).resize((w, h), Image.LANCZOS)
    image = ImageEnhance.Brightness(image).enhance(1.12)
    image = ImageEnhance.Color(ImageEnhance.Contrast(image).enhance(1.18)).enhance(1.15)
    image = image.filter(ImageFilter.UnsharpMask(1, 60, 2))
    return png_of(image.quantize(96, Image.Quantize.MEDIANCUT, kmeans=4, dither=Image.Dither.FLOYDSTEINBERG))

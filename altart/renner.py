"""Pictures of Renner, the hero of the Asylum whose specialty is the Apparition.

The icons of the specialty show the Apparition as souleater.py draws it, on the leather of the town's other icons. The
portraits keep the hood and the slanted green eyes of the mod's own picture, which was black between them: a skull now
looks out of the hood. The skull is a photograph, see painted/sources.txt.
"""
import io
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import defio

HERO = "asylum-town:e_renner"
MOD = "sprites/asylum/heroes/"
PORTRAIT = MOD + "renner/HPL004PF.png"
ICONS = {"specialtyLarge": "un44t", "specialtySmall": "un32t"}      # how the names of the town's icons begin
SKULL = Path(__file__).with_name("painted") / "skull.png"

STANDS = 2, 2               # group and number of the battle picture on the icons: the unit as it stands in a battle
SAME = 7                    # leather of two icons differs by at most this in red, green and blue

SIZE, SMALL = (58, 64), (48, 32)
Z = 8
CUT = (3, 12, 54, 46)       # what the small portrait shows

# outlines in pixels of the large portrait
INSIDE = [(17, 0), (22, 0), (26, 6), (33, 16), (40, 26), (44, 35), (45, 46), (38, 55), (28, 61), (14, 64), (8, 58), (4, 50),
          (2, 40), (2, 26), (6, 19), (11, 13), (15, 7)]
GLOVE = [(-2, 34), (3, 34), (4, 50), (9, 57), (14, 66), (-2, 66)]
EYES = [(15.0, 23.6), (16.5, 23.7), (18.7, 25.1), (20.9, 26.6), (20.7, 28.0), (19.1, 28.4), (17.2, 27.4), (15.6, 25.7)], \
    [(35.0, 23.5), (34.8, 25.5), (33.1, 27.6), (30.8, 28.6), (28.9, 28.4), (28.2, 27.1), (29.8, 25.5), (32.3, 24.3)]

# the skull: pixels of the portrait to one of the photograph, and the socket that comes to a point of the portrait
SCALE, SOCKET, AT = 0.176, (40, 143.75), (17.5, 26.5)
BONE = (0, (3, 4, 10)), (70, (26, 32, 48)), (130, (84, 96, 108)), (190, (156, 164, 160)), (255, (226, 226, 204))
CLOTH = (0, (2, 3, 9)), (60, (26, 34, 62)), (130, (92, 110, 150)), (200, (178, 192, 212)), (255, (238, 242, 246))
FOLD = (0, (3, 4, 10)), (255, (96, 112, 150))


# ------------------------------------------------------------------------------------ the icons of the specialty
def alike(a, b):
    return max(abs(i - j) for i, j in zip(a, b)) <= SAME


def leather(icons):
    """The empty background of the town's icons: the colour at least three of them share. Where an object covers it in the
    others, the nearest leather of the same row, or of a row close to it, fills the hole."""
    side = icons[0].width
    pixels, known = [icon.load() for icon in icons], {}
    for y in range(side):
        for x in range(side):
            border = min(x, y) < 2 or max(x, y) > side - 3
            seen = [p[x, y] for p in pixels]
            colour = max(seen, key=lambda c: sum(alike(c, other) for other in seen if border or sum(other) > 40))
            red, green, blue = colour
            brown = 50 < sum(colour) and max(green, blue) * 1.3 <= red < 100
            if sum(alike(colour, other) for other in seen) >= 3 and (border or brown):
                known[x, y] = colour
    inner = {(x, y) for x, y in known if 2 < x < side - 3 and 2 < y < side - 3}
    out = Image.new("RGB", (side, side))
    for y in range(side):
        for x in range(side):
            near = ((x + sign * far, y + row) for far in range(side) for row in (0, 3, -3, 7, -7) for sign in (1, -1))
            out.putpixel((x, y), known.get((x, y)) or known[next(place for place in near if place in inner)])
    return out


def unit(battle):
    """The unit alone, without its shadow, out of its battle sprite."""
    sprite = defio.read_def(battle)
    group, number = STANDS
    width, height, pixels = sprite["frames"][dict(sprite["groups"])[group][number][1]]
    image = Image.new("RGBA", (width, height))
    # the first eight colours are the background, the shadow and the selection
    image.putdata([(*sprite["palette"][i], 255) if i > 7 else (0, 0, 0, 0) for i in pixels])
    return image.crop(image.getbbox())


def icon(background, figure):
    side = background.width
    height = min(round(side * 0.91), (side - 2) * figure.height // figure.width)    # a wide figure fills the width
    art = figure.convert("RGBa").resize((round(figure.width * height / figure.height), height), Image.Resampling.LANCZOS).convert("RGBA")
    alpha = art.getchannel("A").point(lambda v: max(0, min(255, int((v - 60) * 1.7))))
    art = art.convert("RGB").filter(ImageFilter.UnsharpMask(radius=0.8, percent=70, threshold=0))
    place = (side - art.width) // 2, (side - height) // 2
    mask, shade = Image.new("L", background.size), Image.new("L", background.size)
    mask.paste(alpha, place)
    offset = max(1, round(side / 22))
    shade.paste(mask, (offset, offset))
    shade = shade.filter(ImageFilter.GaussianBlur(0.6)).point(lambda v: int(v * 0.8))
    rim = mask.filter(ImageFilter.MaxFilter(3)).point(lambda v: int(v * 0.75))
    dark = ImageChops.lighter(shade, rim)
    ImageDraw.Draw(dark).rectangle([0, 0, side - 1, side - 1], outline=0)       # the light edge of the leather stays whole
    out = background.copy()
    out.paste((6, 2, 2), (0, 0), dark)
    out.paste(art, place, alpha)
    return out


# ------------------------------------------------------------------------------------ the portraits
def big_mask(*outlines, blur):
    mask = Image.new("L", (SIZE[0] * Z, SIZE[1] * Z))
    for outline in outlines:
        ImageDraw.Draw(mask).polygon([(x * Z, y * Z) for x, y in outline], fill=255)
    return mask.filter(ImageFilter.GaussianBlur(blur * Z))


def shrunk(image):
    return image.resize(SIZE, Image.Resampling.BOX)


def ramp(grey, stops):
    """The brightness of a picture in a run of colours. stops: (brightness, colour)."""
    def level(v, channel):
        for (low, dark), (high, light) in zip(stops, stops[1:]):
            if v <= high:
                return int(dark[channel] + (light[channel] - dark[channel]) * (v - low) / (high - low))
    return Image.merge("RGB", [grey.point([level(v, channel) for v in range(256)]) for channel in range(3)])


def hood(source):
    """The hood of the old portrait, brighter and without its stray green dots. The glove in the corner, too small to be
    seen for one, becomes a fold of the robe."""
    calm = Image.blend(source, source.filter(ImageFilter.MedianFilter(3)), 0.65)
    calm = calm.point([int(255 * (v / 255) ** 0.8) for v in range(256)] * 3)
    out = Image.blend(calm, ramp(calm.convert("L"), CLOTH), 0.6).filter(ImageFilter.UnsharpMask(radius=1, percent=50, threshold=0))
    out.paste(ramp(out.convert("L"), FOLD), (0, 0), shrunk(big_mask(GLOVE, blur=0.8)))
    return out


def hood_shadow():
    """What light reaches the skull: none under the top of the hood, all of it from the brows down, less at the chin."""
    out = Image.new("L", (SIZE[0] * Z, SIZE[1] * Z))
    for j in range(out.height):
        for i in range(out.width):
            x, y = i / Z, j / Z
            lit = min(1, max(0, (y - 5 - (x - 24) ** 2 / 34) / 17))
            chin = 1 - 0.55 * min(1, max(0, (y - 46) / 16))
            out.putpixel((i, j), int(255 * lit * lit * (3 - 2 * lit) * chin))
    return out


def skull():
    photo = Image.open(SKULL)
    grey = photo.getchannel("L").point([int(255 * min(1, max(0, (v - 15) / 213)) ** 1.1) for v in range(256)])
    grey = ImageChops.multiply(grey, photo.getchannel("A"))
    step = 1 / (SCALE * Z)
    big = grey.transform((SIZE[0] * Z, SIZE[1] * Z), Image.Transform.AFFINE,
                         (step, 0, SOCKET[0] - step * AT[0] * Z, 0, step, SOCKET[1] - step * AT[1] * Z), Image.Resampling.BICUBIC)
    lit = ImageChops.multiply(big, hood_shadow()).resize(SIZE, Image.Resampling.LANCZOS)
    return ramp(lit.filter(ImageFilter.UnsharpMask(radius=1, percent=80, threshold=0)), BONE)


def with_eyes(picture):
    eyes = big_mask(*EYES, blur=0.15)
    cast = shrunk(eyes.filter(ImageFilter.GaussianBlur(1.3 * Z))).point(lambda v: int(v * 0.7))
    green = Image.composite(Image.new("RGB", SIZE, (24, 100, 64)), Image.new("RGB", SIZE), cast)
    out = ImageChops.screen(picture, green)
    out.paste((92, 196, 138), (0, 0), shrunk(eyes))
    core = eyes.filter(ImageFilter.GaussianBlur(0.55 * Z)).point(lambda v: max(0, min(255, (v - 165) * 4)))
    out.paste((206, 250, 220), (0, 0), shrunk(core))
    return out


def portraits(source):
    large = hood(source)
    large.paste(skull(), (0, 0), shrunk(big_mask(INSIDE, blur=0.7)))
    large = with_eyes(large)
    small = Image.new("RGB", SMALL)     # with the black edge the small portraits of the town have
    small.paste(large.crop(CUT).resize((SMALL[0] - 2, SMALL[1] - 2), Image.Resampling.LANCZOS), (1, 1))
    return large, small


def build(archive, battle, folder):
    """archive: the Asylum mod; battle: the battle sprite of the Apparition; folder: where the pictures go, under sprites/.
    Returns the pictures as {path under content/: bytes} and the change of the hero."""
    def picture(name):
        return Image.open(io.BytesIO(archive.read(name))).convert("RGB")

    images = dict(zip(("large", "small"), portraits(picture(PORTRAIT))))
    figure = unit(battle)
    for key, start in ICONS.items():
        names = [name for name in sorted(archive.names) if re.match(rf"{MOD}[^/]+/{start}\d+\.png$", name)]
        images[key] = icon(leather([picture(name) for name in names]), figure)
    files = {}
    for key, image in images.items():
        out = io.BytesIO()
        image.save(out, "PNG")
        files[f"sprites/{folder}/{key}.png"] = out.getvalue()
    return files, {HERO: {"images": {key: f"{folder}/{key}" for key in images}}}

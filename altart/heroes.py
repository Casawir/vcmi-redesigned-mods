"""Portraits of three heroes of the Highlands. SOLID: Richmond and Renee, whose pictures have a palette. The game takes its
first colour for transparency, so the window showed through their faces; here they are the same pictures in true colour.

The third is Sylphine, the snow elf witch the balance of the new towns adds to the Highlands.

The Highlands mod has texts and a portrait of her and no heroine. Its portrait is a shrunk photo-like picture: snowflakes
one pixel wide, a dull grey face, small eyes lost in shadow. Here it is painted over in the manner of the game's portraits:
no single bright dots, broad strokes on the hood and the hair, silver hair, a cold light on the face and pale blue eyes.
The small portrait is a new cut of the large one, with more of the face than the one of the mod.
"""
import io

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

FOLDER = "sprites/balans/heroes/"
MOD = "sprites/highlands/heroes/"
PICTURE = MOD + "sylphine/portrait-large.png"
SOLID = {"richmond": ("HPL001DW", "HPS001DW"), "renee": ("HPL005PY", "HPS005PY")}     # large and small
SIZE, SMALL = (58, 64), (48, 32)
Z = 8

# outlines in pixels of the large portrait
FACE = [(27, 9), (34, 8), (42, 12), (46, 20), (46, 30), (43, 40), (36, 50), (31, 52), (26, 50), (21, 43), (19, 34), (20, 23), (23, 15)]
# the eyes, the nose and the mouth, which are not smoothed
FEATURES = [(19, 20), (30, 22), (37, 25), (46, 24), (46, 31), (36, 31), (30, 28), (20, 29)], [(28, 33), (36, 33), (36, 40), (28, 40)], \
    [(24, 41), (36, 41), (36, 47), (24, 47)]
HOOD = [(0, 0), (58, 0), (58, 26), (54, 14), (47, 4), (41, 1), (34, 1), (25, 7), (17, 15), (11, 26), (9, 38), (10, 50),
        (14, 64), (0, 64)]
EYES = ((24.6, 25.1), (41.2, 28.0))
CUT = (6, 14, 56, 47)       # what the small portrait shows


def mask(*outlines, blur=0.0):
    big = Image.new("L", (SIZE[0] * Z, SIZE[1] * Z))
    for outline in outlines:
        ImageDraw.Draw(big).polygon([(x * Z, y * Z) for x, y in outline], fill=255)
    return big.filter(ImageFilter.GaussianBlur(blur * Z)).resize(SIZE, Image.Resampling.BOX)


def without_flakes(image, limit=30):
    """Dots brighter than everything around them take the colour of their surroundings."""
    calm = image.filter(ImageFilter.MedianFilter(3))
    over = ImageChops.subtract(image.convert("L"), calm.convert("L")).point(lambda v: 255 if v > limit else 0)
    return Image.composite(calm, image, over)


def tinted(image, dark, middle, light, amount):
    """The brightness of the picture in a run of three colours, mixed with its own colours."""
    grey = image.convert("L")
    bands = [grey.point([int(a + (b - a) * v / 128) if v < 128 else int(b + (c - b) * (v - 128) / 127) for v in range(256)])
             for a, b, c in zip(dark, middle, light)]
    return Image.blend(image, Image.merge("RGB", bands), amount)


def curve(image, low, high, gamma=1.0):
    return image.point([int(255 * min(1, max(0, (v - low) / (high - low))) ** gamma) for v in range(256)] * 3)


def painted(source):
    face, hood = mask(FACE, blur=1.0), mask(HOOD, blur=0.7)
    calm = without_flakes(source)
    broad = calm.filter(ImageFilter.MedianFilter(3))
    cloth = ImageEnhance.Color(curve(Image.blend(calm, broad, 0.8), 18, 245, 1.05)).enhance(0.95)
    hair = curve(Image.blend(calm, broad, 0.45), 22, 214)
    hair = tinted(hair, (12, 13, 24), (112, 118, 138), (226, 230, 240), 0.65)
    # the cheeks and the forehead lose their blotches
    skin = Image.composite(calm, broad.filter(ImageFilter.GaussianBlur(0.8)), mask(*FEATURES, blur=0.6))
    skin = ImageEnhance.Color(curve(skin, 20, 222, 0.92)).enhance(1.08)
    skin = tinted(skin, (40, 22, 40), (186, 146, 140), (255, 240, 226), 0.35)
    out = Image.composite(cloth, hair, hood)
    out = Image.composite(skin, out, face)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=30, threshold=2))

    for x, y in EYES:
        for size, colour in ((1.7, (44, 92, 140)), (0.8, (176, 222, 244))):
            iris = Image.new("L", (SIZE[0] * Z, SIZE[1] * Z))
            ImageDraw.Draw(iris).ellipse([(x - size) * Z, (y - size * 0.6) * Z, (x + size) * Z, (y + size * 0.6) * Z], fill=230)
            out.paste(colour, (0, 0), iris.resize(SIZE, Image.Resampling.BOX))
    return out


def portraits(source):
    large = painted(source)
    inner = large.crop(CUT).resize((SMALL[0] - 2, SMALL[1] - 2), Image.Resampling.LANCZOS)
    small = Image.new("RGB", SMALL)     # with the black edge the town's other small portraits have
    small.paste(inner, (1, 1))
    return large, small


def build(read):
    """read(name) returns a file of the Highlands mod -> {path under content/: bytes}"""
    def picture(name):
        return Image.open(io.BytesIO(read(name))).convert("RGB")

    images = {"sylphine": portraits(picture(PICTURE))}
    for hero, names in SOLID.items():
        images[hero] = [picture(f"{MOD}{hero}/{name}.png") for name in names]
    files = {}
    for hero, pair in images.items():
        for size, image in zip(("large", "small"), pair):
            out = io.BytesIO()
            image.save(out, "PNG")
            files[f"{FOLDER}{hero}/{size}.png"] = out.getvalue()
    return files

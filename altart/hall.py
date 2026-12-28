"""The town hall window of the Highlands, with a title bar in the colour of the player.

The game recolours a window through palette entries 224-255 of its picture. The Highlands mod stores the picture in true
colour, so its blue parts stay blue for everyone. Here the same picture gets a palette: the blue parts go to the entries
of the player colour, the rest to the other entries.
"""
import io

from PIL import Image

from . import lod

BUILT = "sprites/balans/hall/highlands.png"
PICTURE = "data/highlands/town-screen/tpthbkfg.png"
BARS = ((0, 24), (552, 600))     # rows of the title bar and of the resource bar with its frames
FIRST, OWN = 224, 32             # the entries of the player colour
KEPT = 10                        # entries 0-9 mean transparency and shadows in the game's own pictures
NEAR = 14                        # greatest distance from the player's blue of a pixel that belongs to it


def blues(palettes):
    """The 32 blues of the second player, the ones the game's pictures are drawn in, from PLAYERS.PAL."""
    start = 24 + OWN * 4
    return [tuple(palettes[start + 4 * n:start + 4 * n + 3]) for n in range(OWN)]


def far(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


def build(picture, h3bitmap):
    """picture: bytes of the mod's window; h3bitmap: path of the installed game's H3bitmap.lod
    -> {path under content/: the same window as a paletted PNG}"""
    source = Image.open(io.BytesIO(picture)).convert("RGB")
    ramp = blues(lod.read("PLAYERS.PAL", h3bitmap))
    nearest = {}
    for colour in set(source.getdata()):
        entry = min(range(OWN), key=lambda n: far(colour, ramp[n]))
        if far(colour, ramp[entry]) <= NEAR ** 2:
            nearest[colour] = FIRST + entry

    pixels = list(source.getdata())
    owned = {}       # place in the picture -> palette entry of the player colour
    for top, bottom in BARS:
        for at in range(top * source.width, bottom * source.width):
            if pixels[at] in nearest:
                owned[at] = nearest[pixels[at]]
                pixels[at] = (0, 0, 0)      # leaves the other entries to the other colours
    if len(owned) < 20000:
        raise SystemExit(f"{PICTURE}: only {len(owned)} blue pixels in the bars, the mod's picture has changed")
    source.putdata(pixels)
    rest = source.quantize(FIRST - KEPT, Image.Quantize.MEDIANCUT, kmeans=3, dither=Image.Dither.NONE)
    colours = rest.getpalette()[:3 * (FIRST - KEPT)]
    colours += [0] * (3 * (FIRST - KEPT) - len(colours))
    entries = bytearray(v + KEPT for v in rest.tobytes())
    for at, entry in owned.items():
        entries[at] = entry
    window = Image.frombytes("P", source.size, bytes(entries))
    window.putpalette([0] * (3 * KEPT) + colours + [v for colour in ramp for v in colour])
    out = io.BytesIO()
    window.save(out, "PNG")
    return {BUILT: out.getvalue()}

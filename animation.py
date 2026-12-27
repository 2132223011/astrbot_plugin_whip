"""Composite hand-keyed panda cels, a travelling whip loop and a QQ portrait."""

from functools import lru_cache
from io import BytesIO
from math import cos, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

SIZE = (424, 308)
S = 2  # scale of the packed art, also used for antialiasing strokes
AA = Image.Resampling.LANCZOS
INK = "#080808"
RED = "#f12d19"
YELLOW = "#ffdb30"
WHITE = "#ffffff"

# Each cel contains the whole figure, including the gripping hand and handle.
# The handle's end in output coordinates is the attachment point for the lash.
SOCKETS = (
    (189.5, 126.5), (184.5, 105), (166.5, 88.5), (133, 71),
    (162.5, 53.5), (230.5, 94), (258, 123), (253.5, 172.5),
    (279, 223.5), (221, 250.5), (242, 199), (221, 140.5),
)

# (duration in ms, cel, two cubic Beziers starting at the socket).
# The hand stops first. The loop then travels down the lash to the tip.
ACTION = [
    (150, 0, (195, 56, 282, 67, 259, 136, 243, 184, 217, 196, 229, 249)),
    (60, 1, (165, 31, 284, 48, 270, 112, 262, 149, 211, 170, 224, 212)),
    (60, 2, (159, 15, 282, 25, 284, 84, 285, 121, 231, 128, 233, 165)),
    (50, 3, (79, 10, 200, 18, 244, 40, 269, 53, 294, 81, 271, 110)),
    (60, 3, (68, 9, 166, 15, 225, 29, 254, 36, 289, 57, 303, 83)),
    (50, 3, (69, 9, 160, 9, 223, 24, 277, 37, 256, 62, 204, 54)),
    (40, 4, (162, 0, 39, 5, 26, 32, 12, 61, 86, 39, 123, 40)),
    (40, 5, (289, 25, 186, 17, 135, 24, 94, 30, 69, 44, 51, 55)),
    (40, 6, (331, 70, 285, 32, 236, 22, 201, 15, 158, 21, 132, 32)),
    (30, 7, (318, 173, 345, 122, 334, 84, 324, 49, 293, 25, 236, 28)),
    (30, 7, (308, 173, 272, 48, 313, 41, 350, 35, 380, 70, 350, 118)),
    (60, 7, (296, 173, 272, 84, 314, 84, 367, 84, 373, 139, 309, 177)),
    (60, 8, (323, 226, 304, 123, 350, 130, 400, 138, 382, 197, 329, 213)),
    (50, 8, (305, 225, 267, 305, 354, 300, 414, 297, 420, 251, 414, 212)),
    (50, 9, (271, 275, 284, 316, 356, 296, 418, 279, 410, 236, 363, 251)),
    (50, 9, (281, 288, 346, 226, 355, 258, 366, 298, 281, 302, 251, 298)),
    (50, 9, (260, 270, 311, 217, 307, 255, 302, 302, 229, 299, 159, 299)),
    (60, 10, (314, 199, 224, 235, 206, 248, 174, 271, 303, 307, 162, 299)),
    (60, 11, (277, 76, 270, 180, 238, 202, 198, 230, 178, 272, 217, 297)),
    (70, 0, (193, 61, 264, 77, 250, 148, 242, 189, 206, 229, 223, 269)),
]

# x, y, horizontal and vertical radii. Land, overshoot, settle.
REST = (337, 223, 65, 65)
REACTION = {
    11: (339, 226, 66, 62), 12: (350, 240, 69, 47),
    13: (351, 190, 55, 70), 14: (352, 169, 59, 66),
    15: (345, 160, 63, 63), 16: (339, 177, 62, 68),
    17: (338, 203, 62, 68), 18: (336, 232, 69, 56), 19: (337, 219, 64, 69),
}


@lru_cache(maxsize=1)
def cels():
    with Image.open(Path(__file__).with_name("poses.png")) as sheet:
        sheet = sheet.convert("L")
        w, h = sheet.width // 4, sheet.height // 3
        return tuple(sheet.crop((x, y, x+w, y+h))
                     for y in range(0, sheet.height, h)
                     for x in range(0, sheet.width, w))


def bezier(a, b, c, d):
    for step in range(33):
        t = step / 32
        u = 1 - t
        yield tuple(u**3*p + 3*u*u*t*q + 3*u*t*t*r + t**3*s
                    for p, q, r, s in zip(a, b, c, d))


def lash_path(i):
    _, cel, coords = ACTION[i]
    start = SOCKETS[cel]
    a, b, middle, c, d, end = zip(coords[::2], coords[1::2])
    return [*bezier(start, a, b, middle), *list(bezier(middle, c, d, end))[1:]]


def stroke(draw, points, width, fill=INK):
    points = [(round(x*S), round(y*S)) for x, y in points]
    draw.line(points, fill, round(width*S), joint="curve")
    r = width*S/2
    for x, y in (points[0], points[-1]):
        draw.ellipse((x-r, y-r, x+r, y+r), fill)


def whip(draw, i):
    path = lash_path(i)
    for start, end, width in [(0, 13, 7), (12, 25, 6), (24, 37, 5),
                              (36, 48, 4), (47, 60, 3)]:
        stroke(draw, path[start:end], width)
    stroke(draw, path[59:], 4, RED)


def portrait(im, avatar, i):
    x, y, w, h = REACTION.get(i, REST)
    draw = ImageDraw.Draw(im)
    shadow = min(68, w - (223-y)//4)
    draw.ellipse(((x-shadow)*S, 282*S, (x+shadow)*S, 294*S), "#dedede")
    draw.ellipse(((x-w)*S, (y-h)*S, (x+w)*S, (y+h)*S), WHITE, INK, 3*S)
    w, h = (w-5)*S, (h-5)*S
    mask = Image.new("L", (2*w, 2*h))
    ImageDraw.Draw(mask).ellipse((0, 0, 2*w-1, 2*h-1), 255)
    im.paste(avatar.resize(mask.size, AA), (x*S-w, y*S-h), mask)


def snap_text(draw, x, y, scale):
    # Hand-lettered 啪! with a slight slant and white keyline.
    strokes = (
        [(0, 6), (1, 36)], [(0, 7), (13, 6), (13, 34), (1, 35)],
        [(19, 12), (37, 10)], [(29, 0), (28, 44), (22, 42)],
        [(18, 31), (38, 20)], [(54, 0), (48, 8)],
        [(43, 8), (42, 43)], [(43, 9), (65, 8), (64, 43)],
        [(44, 24), (64, 23)], [(43, 40), (64, 39)],
        [(86, 0), (78, 28)], [(75, 39), (75, 41)],
    )
    for width, offset, color in ((13, 3, WHITE), (8, 3, INK), (7, 0, RED)):
        for line in strokes:
            pts = [(x+scale*(u+v*.09), y+scale*(v-u*.20)+offset) for u, v in line]
            stroke(draw, pts, scale*(width + (2 if line[0][0] > 70 else 0)), color)


def effects(draw, i):
    if 7 <= i <= 9:
        # Shortening arcs follow the forward swing, behind the travelling loop.
        x, y = [(162, 36), (203, 49), (227, 75)][i-7]
        for shift, width in [(0, 3), (9, 1.5)]:
            stroke(draw, bezier((x, y-shift), (x+29, y+9-shift),
                                 (x+48, y+24-shift), (x+56, y+54-shift)), width)
    if i in (11, 12):
        x, y = lash_path(i)[-1]
        points = [(-63, -27), (-20, -21), (-30, -71), (2, -31),
                  (23, -76), (19, -20), (70, -43), (30, -3),
                  (64, 19), (15, 13), (12, 39), (-4, 16),
                  (-48, 27), (-24, 4)]
        for scale, fill in [(1, RED), (.78, YELLOW), (.43, WHITE)]:
            k = scale * (.8 if i == 11 else .65)
            draw.polygon([((x+u*k)*S, (y+v*k)*S) for u, v in points], fill)
    if 11 <= i <= 14:
        snap_text(draw, 215, 51-(i-11)*6, (1, 1.24, 1.16, 1.06)[i-11])
    if 13 <= i <= 16:
        for x, y, angle in [(258, 149, 0), (390, 108, 50), (299, 99, 80)]:
            r = (17-i)*4
            a = radians(angle+i*14)
            pts = [(0,-r), (r*.26,-r*.26), (r,0), (r*.26,r*.26),
                   (0,r), (-r*.26,r*.26), (-r,0), (-r*.26,-r*.26)]
            draw.polygon([((x+u*cos(a)-v*sin(a))*S, (y+u*sin(a)+v*cos(a))*S)
                          for u, v in pts], YELLOW)


def frame(avatar, i):
    im = Image.new("RGB", tuple(v*S for v in SIZE), WHITE)
    im.paste(cels()[ACTION[i][1]], (-2*S, 49*S))
    portrait(im, avatar, i)
    draw = ImageDraw.Draw(im)
    whip(draw, i)
    effects(draw, i)
    return im.resize(SIZE, AA)


def render_gif(data: bytes) -> bytes:
    with Image.open(BytesIO(data), formats=("PNG", "JPEG", "GIF", "WEBP")) as src:
        if src.width * src.height > 4_000_000:
            raise ValueError("avatar resolution too high")
        square = ImageOps.fit(src.convert("RGBA"), (300, 300), method=AA)
        avatar = Image.new("RGB", square.size, WHITE)
        avatar.paste(square, mask=square.getchannel("A"))
    frames = [frame(avatar, i) for i in range(len(ACTION))]
    out = BytesIO()
    frames[0].save(out, "GIF", save_all=True, append_images=frames[1:],
                   duration=[pose[0] for pose in ACTION], loop=0, disposal=1)
    return out.getvalue()

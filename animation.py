"""Original frame-by-frame sticker, drawn without fonts or remote templates."""

from io import BytesIO
from math import cos, radians, sin

from PIL import Image, ImageDraw, ImageOps

SIZE = (368, 272)
S = 3
INK = "#19171c"
RED = "#f43529"
GOLD = "#ffca32"
WHITE = "#ffffff"
AA = Image.Resampling.LANCZOS

# ms, head x/y/tilt, fist x/y, handle angle, two cubic segments of the lash.
# The bend travels out to the tip after the hand has already turned back.
POSES = [
    (180, 99, 116, 0, 176, 142, -70, (215, 42, 278, 54, 293, 95, 317, 146, 225, 125, 219, 222)),
    (70, 94, 118, -4, 172, 123, -86, (185, 29, 288, 26, 301, 84, 313, 138, 226, 113, 213, 201)),
    (60, 83, 120, -9, 150, 95, -108, (125, 10, 242, 11, 277, 53, 317, 112, 234, 104, 210, 159)),
    (60, 81, 121, -13, 149, 74, -134, (59, 16, 144, 3, 221, 25, 297, 49, 252, 99, 208, 113)),
    (110, 80, 121, -15, 134, 60, -155, (53, 20, 29, 26, 42, 18, 78, 0, 217, 23, 210, 70)),
    (50, 81, 113, -11, 142, 60, -115, (67, 1, 18, 26, 22, 47, 29, 87, 139, 5, 190, 47)),
    (40, 93, 109, -3, 151, 76, -56, (132, -2, 40, 18, 36, 40, 31, 70, 102, 34, 155, 20)),
    (40, 112, 116, 7, 186, 105, -34, (182, 3, 107, 1, 84, 23, 68, 45, 160, 9, 225, 36)),
    (40, 123, 130, 14, 197, 144, -16, (233, 24, 126, 17, 146, 37, 180, 49, 254, 4, 300, 101)),
    (60, 126, 140, 17, 199, 172, 5, (245, 90, 208, 67, 216, 93, 230, 127, 264, 99, 282, 157)),
    (60, 126, 143, 18, 199, 185, 15, (256, 170, 240, 137, 248, 145, 260, 160, 272, 156, 307, 201)),
    (60, 124, 143, 16, 199, 193, 23, (275, 212, 290, 226, 312, 241, 331, 254, 346, 247, 351, 233)),
    (70, 119, 138, 12, 196, 191, 15, (269, 204, 294, 241, 273, 251, 250, 261, 216, 248, 204, 235)),
    (70, 112, 132, 8, 193, 182, 0, (263, 187, 273, 243, 239, 246, 211, 249, 199, 227, 218, 205)),
    (80, 106, 126, 5, 189, 170, -23, (267, 135, 270, 236, 233, 241, 204, 245, 206, 199, 230, 175)),
    (80, 102, 120, 2, 182, 156, -50, (255, 69, 299, 122, 266, 156, 244, 180, 210, 173, 211, 220)),
]

# Centre and squash/stretch radii of the portrait.
BOUNCE = {
    9: (296, 196, 57, 48), 10: (309, 206, 54, 40),
    11: (313, 179, 46, 57), 12: (302, 164, 51, 53),
    13: (295, 180, 52, 53), 14: (291, 198, 55, 48),
    15: (290, 192, 52, 54),
}


def curve(a, b, c, d):
    for i in range(25):
        t = i / 24
        u = 1 - t
        yield tuple(u**3*p + 3*u*u*t*q + 3*u*t*t*r + t**3*s
                    for p, q, r, s in zip(a, b, c, d))


class Pen:
    def __init__(self, image, x=0, y=0, angle=0):
        self.draw = ImageDraw.Draw(image)
        self.x, self.y = x, y
        self.c, self.s = cos(radians(angle)), sin(radians(angle))

    def pt(self, x, y):
        return (round(S*(self.x + x*self.c - y*self.s)),
                round(S*(self.y + x*self.s + y*self.c)))

    def oval(self, x, y, rx, ry, fill=INK, edge=None, width=1):
        x, y = self.pt(x, y)
        self.draw.ellipse((x-rx*S, y-ry*S, x+rx*S, y+ry*S),
                          fill, edge, round(width*S))

    def poly(self, points, fill=INK):
        self.draw.polygon([self.pt(*p) for p in points], fill)

    def line(self, points, width, fill=INK):
        points = [self.pt(*p) for p in points]
        w = round(width*S)
        self.draw.line(points, fill, w, joint="curve")
        r = w/2
        for x, y in (points[0], points[-1]):
            self.draw.ellipse((x-r, y-r, x+r, y+r), fill)

    def arc(self, a, b, c, d, width, fill=INK):
        self.line(curve(a, b, c, d), width, fill)


def panda(im, i):
    _, x, y, tilt, fx, fy, angle, _ = POSES[i]
    b = Pen(im)
    b.oval(105, 251, 90, 8, "#e7e5e7")
    # Braced legs, belly, trailing paw and scarf.
    b.line([(91, 202), (66, 237), (47, 239)], 31)
    b.line([(108, 206), (140, 215), (145, 237), (164, 239)], 31)
    b.arc((x-23, y+46), (x-62, y+39), (38, 208), (39, 211), 27)
    b.oval(37, 210, 17, 17)
    b.oval((x+92)/2, 190, 51, 43)
    b.oval((x+101)/2, 198, 38, 28, WHITE)
    b.oval(110, 210, 3, 2)
    scarf = Pen(im, max(68, x-28), y+43, tilt)
    scarf.poly([(9, 0), (-38, -13), (-63, -9), (-51, -1),
                (-62, 9), (-33, 4), (4, 15)], RED)
    scarf.poly([(2, 5), (-24, 12), (-45, 29), (-32, 28),
                (-31, 36), (-12, 18), (8, 13)], "#c21a20")
    scarf.arc((-5, 4), (10, 20), (48, 19), (65, 5), 12, RED)

    # An exaggerated human grin inside the round panda hood.
    h = Pen(im, x, y, tilt)
    for side in (-1, 1):
        h.oval(side*44, -37, 21, 21)
    h.oval(0, 0, 65, 56, WHITE, INK, 5)
    h.arc((-51, 16), (-41, 47), (-5, 52), (16, 46), 5, "#dfdddf")
    for dx in (-16, 25):
        h.arc((dx-13, -6), (dx-8, -12), (dx+6, -12), (dx+12, -7), 3.8)
        h.arc((dx-12, -5), (dx-6, 1), (dx+6, 1), (dx+11, -6), 1.7)
        h.oval(dx+4, -6, 4.2, 4.1)
        h.oval(dx+5, -7, 1, 1, WHITE)
        h.arc((dx-11, 1), (dx-6, 4), (dx+1, 5), (dx+7, 2), 1.5, "#686468")
    h.poly([(-35,-18),(-26,-24),(-16,-22),(-3,-13),(-19,-16),(-27,-19)])
    h.poly([(11,-15),(24,-24),(37,-26),(43,-22),(32,-22),(23,-18)])
    h.arc((7,-4), (8,3), (17,7), (8,9), 2.6)
    h.arc((-1,7), (0,5), (2,7), (3,8), 2)
    h.arc((-23,12), (-28,17), (-14,37), (10,34), 2, "#868286")
    h.arc((-19,12), (0,21), (25,17), (37,5), 3.6)
    h.poly([(-17,14), (4,18), (22,15), (36,6), (26,22), (11,29), (-3,27)])
    h.arc((-12,16), (0,21), (22,19), (30,12), 3.4, WHITE)
    h.arc((28,5), (35,2), (40,4), (41,9), 2.5)
    h.arc((-25,15), (-24,11), (-21,9), (-17,9), 2.4)
    h.arc((3,35), (9,37), (14,36), (18,33), 1.7)
    for dx in (-37, 46):
        for k in range(3):
            h.line([(dx+k*3,6), (dx+k*3-2,10)], 1.6, "#ff8d7f")

    elbow = 30 if 2 <= i <= 6 else -15
    b.arc((x+27, y+50), (x+65, y+71), (fx+elbow, fy+22), (fx, fy), 26)
    grip = Pen(im, fx, fy, angle)
    grip.line([(-21, 0), (31, 0)], 13)
    grip.line([(-21, 0), (31, 0)], 7, "#a14927")
    for dx in (-20, 20, 28):
        grip.line([(dx, -4), (dx, 4)], 4, GOLD)
    b.oval(fx, fy, 16, 17)
    b.arc((fx-8, fy-8), (fx-5, fy-12), (fx, fy-13), (fx+4, fy-11), 2, "#77727b")
    return tuple(v/S for v in grip.pt(31, 0))


def lash(p, start, i):
    coords = POSES[i][-1]
    a, b, c, d, e, end = list(zip(coords[::2], coords[1::2]))
    points = list(curve(start, a, b, c)) + list(curve(c, d, e, end))[1:]
    if i in (7, 8, 9):
        p.arc((139, 13), (198, 5), (246, 36), (254, 100), 4, "#fca42d")
        p.arc((176, 7), (225, 13), (258, 51), (263, 88), 2)
    p.line(points[:17], 6)
    p.line(points[16:35], 4.5)
    p.line(points[34:], 3)
    p.line(points[:26], 1.6, "#c47340")
    p.line(points[-3:], 4, RED)


def impact(im, i):
    if i in (9, 10):
        p = Pen(im, 278 + (i-9)*13, 156 + (i-9)*12, -14)
        for k, color in [(1, RED), (.76, GOLD), (.42, WHITE)]:
            p.poly([(x*k, y*k) for x, y in [
                (-64,-26),(-21,-22),(-29,-61),(-3,-29),(28,-76),
                (23,-22),(68,-34),(31,-2),(53,16),(17,10),
                (11,43),(-4,17),(-47,30),(-25,4)]], color)
    if 9 <= i <= 12:
        # Hand-lettered 啪! 口 + 扌 + 白
        p = Pen(im, 265+(i-9)*3, 34-(i-9)*2, -12)
        for w, color in [(11, WHITE), (6, RED)]:
            for path in [
                [(0,6),(0,30),(11,30),(11,6),(0,6)],
                [(17,10),(33,10)], [(26,0),(26,38),(21,37)],
                [(16,26),(33,17)], [(49,-1),(45,6)],
                [(39,7),(39,36),(58,36),(58,7),(39,7)],
                [(39,21),(57,21)], [(74,1),(70,25)], [(69,35),(69,36)],
            ]:
                p.line(path, w, color)
    if 10 <= i <= 14:
        for x, y, r in [(223, 120, 12), (340, 101, 10), (256, 87, 8)]:
            p = Pen(im, x, y-(i-10)*6, i*19)
            r *= (15-i)/5
            p.poly([(0,-r), (r*.32,-r*.28), (r,0), (r*.32,r*.28),
                    (0,r), (-r*.32,r*.28), (-r,0), (-r*.32,-r*.28)], GOLD)


def frame(avatar, i):
    im = Image.new("RGB", tuple(v*S for v in SIZE), WHITE)
    p = Pen(im)
    x, y, rx, ry = BOUNCE.get(i, (290, 192, 53, 53))
    p.oval(x, 249, rx+4, 6, "#e7e5e7")
    p.oval(x, y, rx+4, ry+4)
    p.oval(x, y, rx+1, ry+1, WHITE)
    size = (2*(rx-2)*S, 2*(ry-2)*S)
    mask = Image.new("L", size)
    ImageDraw.Draw(mask).ellipse((0, 0, size[0]-1, size[1]-1), 255)
    im.paste(avatar.resize(size, AA), ((x-rx+2)*S, (y-ry+2)*S), mask)
    start = panda(im, i)
    lash(p, start, i)
    impact(im, i)
    return im.resize(SIZE, AA)


def render_gif(data: bytes) -> bytes:
    with Image.open(BytesIO(data), formats=("PNG", "JPEG", "GIF", "WEBP")) as src:
        if src.width * src.height > 4_000_000:
            raise ValueError("avatar resolution too high")
        portrait = ImageOps.fit(src.convert("RGBA"), (360, 360), method=AA)
        avatar = Image.new("RGB", portrait.size, WHITE)
        avatar.paste(portrait, mask=portrait.getchannel("A"))
    frames = [frame(avatar, i) for i in range(len(POSES))]
    out = BytesIO()
    frames[0].save(out, "GIF", save_all=True, append_images=frames[1:],
                   duration=[pose[0] for pose in POSES], loop=0, disposal=1)
    return out.getvalue()

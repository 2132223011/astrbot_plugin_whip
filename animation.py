"""Compose the four original whip frames with a QQ avatar in the left role."""

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps, ImageSequence

TEMPLATE = Path(__file__).with_name("template.gif")
SIZE = (282, 178)
AA = Image.Resampling.LANCZOS

# Avatar boxes on the doubled canvas, plus the rotation of the photo.
# Frames 0/1 wind up, 2 makes contact and 3 starts the recoil.
POSES = (
    (4, 62, 114, 172, 0),
    (5, 60, 115, 172, -2),
    (1, 89, 123, 173, 7),
    (5, 73, 117, 173, 5),
)

# Masks in original 141 x 89 coordinates. The two bodies share an outline
# near the bottom. Follow this seam instead of clearing a rectangular box.
CUTOUTS = (
    [(0, 48), (67, 48), (68, 70), (75, 80), (75, 81), (81, 82), (81, 88), (0, 88)],
    [(0, 48), (67, 48), (68, 70), (72, 77), (73, 79), (81, 82), (81, 88), (0, 88)],
    [(0, 48), (39, 48), (54, 56), (68, 59), (68, 70), (72, 77),
     (73, 79), (81, 82), (81, 88), (0, 88)],
    [(0, 51), (61, 51), (61, 69), (45, 78), (39, 88), (0, 88)],
)

# The tapered end and its strap overlap the target only on frame 2.
WHIP = [(39, 47), (42, 43), (46, 45), (48, 50), (53, 55), (57, 56),
        (63, 52), (66, 58), (60, 58), (54, 59), (48, 57), (44, 55), (40, 51)]


def _portrait(data: bytes) -> Image.Image:
    with Image.open(BytesIO(data), formats=("PNG", "JPEG", "GIF", "WEBP")) as src:
        if src.width * src.height > 4_000_000:
            raise ValueError("avatar resolution too high")
        photo = ImageOps.fit(ImageOps.exif_transpose(src).convert("RGBA"),
                             (300, 300), method=AA)
    opaque = Image.new("RGB", photo.size, "white")
    opaque.paste(photo, mask=photo.getchannel("A"))
    return opaque


def _badge(photo, width, height, angle):
    tile = photo.rotate(angle, resample=Image.Resampling.BICUBIC, fillcolor="white")
    badge = Image.new("RGBA", (330, 330))
    draw = ImageDraw.Draw(badge)
    draw.ellipse((0, 0, 329, 329), fill="#151412")
    draw.ellipse((10, 10, 319, 319), fill="#fefbf9")
    circle = Image.new("L", tile.size)
    ImageDraw.Draw(circle).ellipse((0, 0, 299, 299), fill=255)
    badge.paste(tile, (15, 15), circle)
    return badge.resize((width, height), AA)


def _frame(original, photo, i):
    # Fill the old character with clean paper sampled from this frame.
    background = original.copy()
    erase = Image.new("L", original.size)
    ImageDraw.Draw(erase).polygon(CUTOUTS[i], fill=255)
    patch = original.crop((0, 0, 40, 29)).resize(original.size, AA)
    background.paste(patch, mask=erase)
    canvas = background.resize(SIZE, AA)

    x, y, right, bottom, tilt = POSES[i]
    badge = _badge(photo, right - x, bottom - y, tilt)
    canvas.paste(badge, (x, y), badge)

    # Keep the original whip above the portrait on impact.
    if i == 2:
        front = Image.new("L", original.size)
        ImageDraw.Draw(front).polygon(WHIP, fill=255)
        canvas.paste(original.resize(SIZE, AA), mask=front.resize(SIZE, AA))
    # Palette index 255 was transparent in the source. After quantization
    # that same index can contain dark pixels from the line art.
    canvas.info.clear()
    return canvas


def render_gif(data: bytes) -> bytes:
    photo = _portrait(data)
    frames, durations = [], []
    with Image.open(TEMPLATE) as gif:
        if gif.size != (141, 89) or gif.n_frames != len(POSES):
            raise RuntimeError("Unexpected whip template")
        for i, source in enumerate(ImageSequence.Iterator(gif)):
            frames.append(_frame(source.convert("RGB"), photo, i))
            durations.append(source.info["duration"])
    out = BytesIO()
    frames[0].save(out, "GIF", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, disposal=1)
    return out.getvalue()

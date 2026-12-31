"""High contrast monogram derived from the display name."""

from PIL import Image, ImageDraw

from studio.common import brand, font


def mark(b, size):
    cfg = brand(b)
    im = Image.new("RGBA", (240, 240))
    pen = ImageDraw.Draw(im)
    pen.rounded_rectangle((8, 8, 232, 232), radius=72, fill=cfg["accent"])
    pen.text(
        (120, 110),
        cfg["name"].strip()[0].upper(),
        anchor="mm",
        font=font(cfg["font"], 152, 700),
        fill=cfg["ink"],
    )
    return im.resize((size, size), Image.Resampling.LANCZOS)

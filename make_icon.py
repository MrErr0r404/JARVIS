"""Draw JARVIS's icon (an arc-reactor style ring) and save assets/jarvis.ico.
Run once:  python make_icon.py"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


def draw(size: int = 256, glow=(80, 200, 255)) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, s = size / 2, size / 256
    # soft outer glow
    halo = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([18 * s, 18 * s, 238 * s, 238 * s], fill=glow + (110,))
    img = Image.alpha_composite(img, halo.filter(ImageFilter.GaussianBlur(14 * s)))
    d = ImageDraw.Draw(img)
    d.ellipse([24 * s, 24 * s, 232 * s, 232 * s], fill=(18, 24, 38, 255), outline=glow + (255,), width=int(10 * s))
    # ring segments
    for i in range(10):
        start = i * 36 + 4
        d.arc([56 * s, 56 * s, 200 * s, 200 * s], start, start + 26, fill=glow + (255,), width=int(16 * s))
    # bright core
    d.ellipse([c - 34 * s, c - 34 * s, c + 34 * s, c + 34 * s], fill=(210, 245, 255, 255))
    d.ellipse([c - 20 * s, c - 20 * s, c + 20 * s, c + 20 * s], fill=(255, 255, 255, 255))
    return img


def tray_image(paused: bool = False) -> Image.Image:
    """64 px version for the tray; grey when listening is paused."""
    return draw(256, (130, 130, 140) if paused else (80, 200, 255)).resize((64, 64), Image.LANCZOS)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "assets"
    out.mkdir(exist_ok=True)
    draw().save(out / "jarvis.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    draw().save(out / "jarvis.png")
    print("saved", out / "jarvis.ico")

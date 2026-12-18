"""Frosted-glass page backgrounds drawn in code (style/style.md): navy -> blue header gradient, pale sky below,
two soft glows and a glass panel (white ~12%, white outline ~43%). One picture per page size.
Pure Pillow, deterministic, no input files."""
from PIL import Image, ImageDraw, ImageFilter


def glass_bg(w, h, path):
    s = w / 1280.0
    img = Image.new("RGB", (w, h))
    px = img.load()
    top, mid, sky = (10, 40, 80), (31, 92, 153), (226, 237, 248)
    y_mid, y_sky = int(66 * s), int(104 * s)
    for y in range(h):
        if y <= y_mid:
            t = y / max(1, y_mid); c = tuple(round(top[i] + (mid[i] - top[i]) * t) for i in range(3))
        elif y <= y_sky:
            t = (y - y_mid) / max(1, y_sky - y_mid); c = tuple(round(mid[i] + (sky[i] - mid[i]) * t) for i in range(3))
        else:
            c = sky
        for x in range(w):
            px[x, y] = c
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([int(120 * s), int(-60 * s), int(520 * s), int(120 * s)], fill=(120, 180, 240, 70))
    gd.ellipse([int(820 * s), int(-80 * s), int(1240 * s), int(110 * s)], fill=(90, 150, 220, 60))
    glow = glow.filter(ImageFilter.GaussianBlur(int(40 * s)))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    panel = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(panel)
    box = [int(8 * s), int(6 * s), int(1272 * s * w / (1280 * s)) - int(8 * s) + int(8 * s), int(70 * s)]
    box[2] = w - int(8 * s)
    pd.rounded_rectangle(box, radius=int(12 * s), fill=(255, 255, 255, 31), outline=(255, 255, 255, 110), width=max(1, int(s)))
    img = Image.alpha_composite(img, panel).convert("RGB")
    img.save(path, "PNG")
    return path


if __name__ == "__main__":
    import sys
    glass_bg(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])

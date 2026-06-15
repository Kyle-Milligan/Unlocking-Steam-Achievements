"""Генерация иконки приложения."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def create_icon(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    size = 256
    image = Image.new("RGBA", (size, size), (15, 15, 18, 255))
    draw = ImageDraw.Draw(image)

    draw.rounded_rectangle((24, 24, 232, 232), radius=48, fill=(108, 92, 231, 255))
    draw.rounded_rectangle((56, 88, 200, 176), radius=24, fill=(24, 24, 36, 255))
    draw.polygon([(96, 132), (128, 108), (160, 132), (148, 132), (148, 164), (108, 164), (108, 132)], fill=(108, 92, 231, 255))

    png = path.with_suffix(".png")
    ico = path.with_suffix(".ico")
    image.save(png)
    image.save(ico, sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])


if __name__ == "__main__":
    create_icon(Path(__file__).resolve().parent / "assets" / "icon")

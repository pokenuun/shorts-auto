import json
import os
import re
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

WIDTH = 1080
HEIGHT = 1920
FPS = 30

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJKjp-Bold.otf",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
]


def find_font_path() -> str | None:
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return path
    return None


def load_font(font_path: str | None, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if font_path:
        try:
            return ImageFont.truetype(font_path, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\uFFFD]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def split_chunks(text: str, max_chars: int = 22) -> list[str]:
    cleaned = clean_text(text)
    if not cleaned:
        return ["鉄道の雑学をチェック！"]

    parts = re.split(r"(?<=[。！？!?])\s*|\n+", cleaned)
    chunks: list[str] = []

    for part in parts:
        part = part.strip()
        if not part:
            continue
        while len(part) > max_chars:
            cut = part[:max_chars]
            chunks.append(cut)
            part = part[max_chars:].lstrip()
        if part:
            chunks.append(part)

    return chunks[:8] if chunks else ["鉄道の雑学をチェック！"]


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for ch in text:
        trial = current + ch
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = ch
    if current:
        lines.append(current)
    return lines[:3]


def draw_outlined_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font,
    fill,
    stroke_fill=(10, 15, 28, 255),
    stroke_width=6,
):
    x, y = xy
    for dx in range(-stroke_width, stroke_width + 1):
        for dy in range(-stroke_width, stroke_width + 1):
            if dx == 0 and dy == 0:
                continue
            if dx * dx + dy * dy <= stroke_width * stroke_width:
                draw.text((x + dx, y + dy), text, font=font, fill=stroke_fill)
    draw.text((x, y), text, font=font, fill=fill)


def make_base_background(bg_video_path: str | None) -> Image.Image:
    if bg_video_path and os.path.exists(bg_video_path):
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            frame_path = tmp.name
        try:
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                bg_video_path,
                "-frames:v",
                "1",
                "-vf",
                f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT},boxblur=10:2",
                frame_path,
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            img = Image.open(frame_path).convert("RGBA").resize((WIDTH, HEIGHT))
            overlay = Image.new("RGBA", (WIDTH, HEIGHT), (10, 16, 30, 130))
            return Image.alpha_composite(img, overlay)
        except Exception:
            pass
        finally:
            if os.path.exists(frame_path):
                os.remove(frame_path)

    img = Image.new("RGBA", (WIDTH, HEIGHT), (12, 20, 38, 255))
    draw = ImageDraw.Draw(img)
    for y in range(HEIGHT):
        ratio = y / HEIGHT
        r = int(12 + ratio * 18)
        g = int(22 + ratio * 34)
        b = int(44 + ratio * 52)
        draw.line([(0, y), (WIDTH, y)], fill=(r, g, b, 255))
    return img


def render_frame(
    base_bg: Image.Image,
    title: str,
    chunk: str,
    index: int,
    total: int,
    font_path: str | None,
) -> Image.Image:
    frame = base_bg.copy()
    draw = ImageDraw.Draw(frame)

    title_font = load_font(font_path, 44)
    body_font = load_font(font_path, 66)
    badge_font = load_font(font_path, 32)

    header_box = (64, 150, 910, 290)
    draw.rounded_rectangle(
        header_box,
        radius=28,
        fill=(20, 34, 62, 220),
        outline=(90, 155, 255, 200),
        width=3,
    )
    title_lines = wrap_lines(draw, title, title_font, 790)
    draw_outlined_text(
        draw,
        (100, 185),
        title_lines[0],
        title_font,
        fill=(240, 248, 255, 255),
        stroke_width=4,
    )

    

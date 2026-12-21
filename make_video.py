import asyncio
import json
import os
import re
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

WIDTH = 1080
HEIGHT = 1920
FPS = 30
VOICE = "ja-JP-NanamiNeural"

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

    card_box = (64, 720, 880, 1260)
    draw.rounded_rectangle(
        card_box,
        radius=36,
        fill=(10, 16, 28, 215),
        outline=(255, 255, 255, 60),
        width=2,
    )

    badge_text = f"{index + 1} / {total}"
    draw.rounded_rectangle((104, 760, 240, 818), radius=16, fill=(37, 99, 235, 255))
    draw.text((126, 770), badge_text, font=badge_font, fill=(255, 255, 255, 255))

    lines = wrap_lines(draw, chunk, body_font, 710)
    y = 865
    for line in lines:
        draw_outlined_text(draw, (104, y), line, body_font, fill=(255, 255, 255, 255), stroke_width=6)
        y += 105

    bar_x0, bar_y0, bar_x1, bar_y1 = 64, 1680, 880, 1704
    draw.rounded_rectangle((bar_x0, bar_y0, bar_x1, bar_y1), radius=12, fill=(255, 255, 255, 55))
    progress_w = int((bar_x1 - bar_x0) * ((index + 1) / max(total, 1)))
    draw.rounded_rectangle(
        (bar_x0, bar_y0, bar_x0 + max(progress_w, 24), bar_y1),
        radius=12,
        fill=(56, 189, 248, 255),
    )

    return frame.convert("RGB").resize((WIDTH, HEIGHT))


async def _synthesize_tts(text: str, out_mp3: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=VOICE)
    await communicate.save(out_mp3)


def generate_voice(narration_text: str, out_mp3: str) -> bool:
    cleaned = clean_text(narration_text)
    if not cleaned:
        return False
    try:
        asyncio.run(_synthesize_tts(cleaned, out_mp3))
        return os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 0
    except Exception as e:
        print(f"TTS生成スキップ: {e}")
        return False


def get_audio_duration(audio_path: str) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        audio_path,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return max(1.0, float(res.stdout.strip()))


def main():
    os.makedirs("output", exist_ok=True)
    script_path = "output/script.json"
    out_path = "output/shorts.mp4"
    voice_path = "output/narration.mp3"

    title = "鉄道の雑学"
    body_text = "山手線の豆知識をお届けします。"

    if os.path.exists(script_path):
        with open(script_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        title = clean_text(data.get("title", title)) or title
        body_text = (
            data.get("script")
            or data.get("body")
            or data.get("description")
            or body_text
        )

    chunks = split_chunks(body_text, max_chars=22)
    has_voice = generate_voice(body_text, voice_path)

    if has_voice:
        total_duration = get_audio_duration(voice_path)
        seconds_per_chunk = max(1.5, total_duration / max(len(chunks), 1))
    else:
        seconds_per_chunk = max(3.5, min(6.0, 36.0 / max(len(chunks), 1)))

    frames_per_chunk = max(1, int(FPS * seconds_per_chunk))

    bg_candidates = [
        "output/bg.mp4",
        "output/background.mp4",
        "assets/bg.mp4",
    ]
    bg_video = next((p for p in bg_candidates if os.path.exists(p)), None)

    font_path = find_font_path()
    base_bg = make_base_background(bg_video)

    with tempfile.TemporaryDirectory() as tmpdir:
        frame_pattern = os.path.join(tmpdir, "frame_%05d.png")
        frame_idx = 0

        for i, chunk in enumerate(chunks):
            img = render_frame(base_bg, title, chunk, i, len(chunks), font_path)
            for _ in range(frames_per_chunk):
                img.save(frame_pattern % frame_idx)
                frame_idx += 1

        cmd = [
            "ffmpeg",
            "-y",
            "-framerate",
            str(FPS),
            "-i",
            frame_pattern,
        ]

        if has_voice:
            cmd.extend(["-i", voice_path])

        cmd.extend([
            "-vf",
            f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1",
            "-s",
            f"{WIDTH}x{HEIGHT}",
            "-aspect",
            "9:16",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "23",
            "-preset",
            "veryfast",
            "-movflags",
            "+faststart",
        ])

        if has_voice:
            cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])

        cmd.append(out_path)
        subprocess.run(cmd, check=True)

    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "csv=p=0",
            out_path,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    print("解像度:", probe.stdout.strip())

    if not os.path.exists(out_path) or os.path.getsize(out_path) == 0:
        raise RuntimeError("output/shorts.mp4 の生成に失敗しました")

    print("動画が完成しました！")
    print(out_path)


if __name__ == "__main__":
    main()

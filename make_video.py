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
TTS_RATE = "+15%"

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


def split_chunks(text: str, max_chars: int = 44) -> list[str]:
    cleaned = clean_text(text)
    if not cleaned:
        return ["名古屋市交通局の雑学をチェック！"]

    parts = re.split(r"(?<=[。！？!?])\s*|\n+", cleaned)
    chunks: list[str] = []

    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(part) <= max_chars:
            chunks.append(part)
            continue

        subparts = re.split(r"(?<=、)", part)
        buf = ""
        for sp in subparts:
            if not sp:
                continue
            if len(buf + sp) <= max_chars:
                buf += sp
            else:
                if buf:
                    chunks.append(buf.strip())
                buf = sp
        if buf.strip():
            chunks.append(buf.strip())

    if not chunks:
        chunks = ["名古屋市交通局の雑学をチェック！"]

    if not chunks[-1].endswith(("！", "!", "。", "ね", "よ")):
        chunks.append("最後までご視聴ありがとうございました！")
    return chunks[:10]


def wrap_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font,
    max_width: int,
    max_lines: int = 3,
) -> list[str]:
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
    return lines[:max_lines]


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
    region: str,
    title: str,
    chunk: str,
    index: int,
    total: int,
    font_path: str | None,
) -> Image.Image:
    frame = base_bg.copy()
    draw = ImageDraw.Draw(frame)

    region_font = load_font(font_path, 30)
    title_font = load_font(font_path, 42)
    body_font = load_font(font_path, 58)
    badge_font = load_font(font_path, 32)

    draw.rounded_rectangle((64, 92, 340, 140), radius=16, fill=(14, 116, 144, 240))
    draw.text((86, 100), clean_text(region)[:12], font=region_font, fill=(255, 255, 255, 255))

    header_box = (64, 158, 910, 298)
    draw.rounded_rectangle(
        header_box,
        radius=28,
        fill=(20, 34, 62, 220),
        outline=(90, 155, 255, 200),
        width=3,
    )
    title_lines = wrap_lines(draw, title, title_font, 790, max_lines=1)
    draw_outlined_text(
        draw,
        (100, 196),
        title_lines[0],
        title_font,
        fill=(240, 248, 255, 255),
        stroke_width=4,
    )

    card_box = (64, 680, 880, 1340)
    draw.rounded_rectangle(
        card_box,
        radius=36,
        fill=(10, 16, 28, 215),
        outline=(255, 255, 255, 60),
        width=2,
    )

    badge_text = f"{index + 1} / {total}"
    draw.rounded_rectangle((104, 720, 240, 778), radius=16, fill=(37, 99, 235, 255))
    draw.text((126, 730), badge_text, font=badge_font, fill=(255, 255, 255, 255))

    lines = wrap_lines(draw, chunk, body_font, 710, max_lines=4)
    y = 825
    for line in lines:
        draw_outlined_text(draw, (104, y), line, body_font, fill=(255, 255, 255, 255), stroke_width=6)
        y += 108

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

    communicate = edge_tts.Communicate(text=text, voice=VOICE, rate=TTS_RATE)
    await communicate.save(out_mp3)


def generate_chunk_voice(text: str, out_mp3: str) -> bool:
    cleaned = clean_text(text)
    if not cleaned:
        return False
    for _ in range(2):
        try:
            asyncio.run(_synthesize_tts(cleaned, out_mp3))
            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 0:
                return True
        except Exception as e:
            print(f"TTS再試行/スキップ: {e}")
    return False


def get_media_duration(path: str) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        path,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def main() -> None:
    os.makedirs("output", exist_ok=True)
    script_path = "output/script.json"
    out_path = "output/shorts.mp4"

    region = "名古屋市交通局"
    title = "名古屋市営地下鉄の雑学"
    body_text = "名城線は日本で唯一の地下鉄環状線です。右回りと左回りで案内が分かれ、市内の主要エリアを結びます。"

    if os.path.exists(script_path):
        with open(script_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        region = clean_text(data.get("region", region)) or region
        title = clean_text(data.get("title", title)) or title
        body_text = data.get("script") or data.get("body") or data.get("description") or body_text

    chunks = split_chunks(body_text, max_chars=44)

    bg_candidates = ["output/bg.mp4", "output/background.mp4", "assets/bg.mp4"]
    bg_video = next((p for p in bg_candidates if os.path.exists(p)), None)

    font_path = find_font_path()
    base_bg = make_base_background(bg_video)

    with tempfile.TemporaryDirectory() as tmpdir:
        valid_segments: list[str] = []

        for i, chunk in enumerate(chunks):
            seg_img_path = os.path.join(tmpdir, f"seg_{i:03d}.png")
            seg_audio_path = os.path.join(tmpdir, f"seg_{i:03d}.mp3")
            seg_video_path = os.path.join(tmpdir, f"seg_{i:03d}.mp4")

            img = render_frame(base_bg, region, title, chunk, i, len(chunks), font_path)
            img.save(seg_img_path)

            has_voice = generate_chunk_voice(chunk, seg_audio_path)
            if has_voice:
                try:
                    duration = max(1.0, get_media_duration(seg_audio_path) + 0.03)
                except Exception:
                    has_voice = False
                    duration = 3.0
            else:
                duration = 3.0

            cmd = [
                "ffmpeg",
                "-y",
                "-loop",
                "1",
                "-i",
                seg_img_path,
            ]
            if has_voice:
                cmd.extend(["-i", seg_audio_path])
            else:
                cmd.extend(["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"])

            cmd.extend([
                "-vf",
                f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1",
                "-t",
                f"{duration:.3f}",
                "-r",
                str(FPS),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "23",
                "-preset",
                "veryfast",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "44100",
                "-ac",
                "2",
                seg_video_path,
            ])
            subprocess.run(cmd, check=True)

            if os.path.exists(seg_video_path) and get_media_duration(seg_video_path) >= 0.8:
                valid_segments.append(seg_video_path)

        if not valid_segments:
            raise RuntimeError("有効な動画セグメントが生成できませんでした")

        inputs: list[str] = []
        filter_parts: list[str] = []
        for idx, seg in enumerate(valid_segments):
            inputs.extend(["-i", seg])
            filter_parts.append(f"[{idx}:v:0][{idx}:a:0]")

        filter_complex = (
            f"{''.join(filter_parts)}concat=n={len(valid_segments)}:v=1:a=1[vconcat][aout];"
            f"[vconcat]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1[vout]"
        )

        merge_cmd = [
            "ffmpeg",
            "-y",
            *inputs,
            "-filter_complex",
            filter_complex,
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            "-aspect",
            "9:16",
            "-metadata:s:v:0",
            "rotate=0",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "23",
            "-preset",
            "veryfast",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            out_path,
        ]
        subprocess.run(merge_cmd, check=True)

    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,sample_aspect_ratio,display_aspect_ratio",
            "-of",
            "csv=p=0",
            out_path,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    total_sec = get_media_duration(out_path)
    print(f"動画が完成しました！尺: {total_sec:.2f}秒 / 情報: {probe.stdout.strip()}")


if __name__ == "__main__":
    main()

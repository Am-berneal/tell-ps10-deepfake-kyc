"""
Builds a 60-second backup video clip from the REAL, actually-captured
output of `python3 demo.py --auto` (saved at /tmp/demo_output.txt by
running it first) -- not retyped, not fabricated. Renders terminal-style
frames with Pillow and assembles them into an mp4 with ffmpeg, paced so a
human can read along in under 60 seconds.

This script is part of the project deliberately: the clip's honesty claim
("this is real output") only holds if how it was made is visible too.
"""

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FRAMES_DIR = Path("/tmp/clip_frames")
OUTPUT_PATH = Path("/tmp/backup_demo_clip.mp4")
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BOLD_FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

WIDTH, HEIGHT = 1280, 720
BG = (13, 17, 23)
FG = (201, 209, 217)
ACCENT = (88, 166, 255)
GOOD = (63, 185, 80)
WARN = (210, 153, 34)
BAD = (248, 81, 73)
LINE_HEIGHT = 26
FONT_SIZE = 18
MARGIN = 40

font = ImageFont.truetype(FONT_PATH, FONT_SIZE)
bold_font = ImageFont.truetype(BOLD_FONT_PATH, FONT_SIZE)
title_font = ImageFont.truetype(BOLD_FONT_PATH, 26)


def color_for_line(line: str) -> tuple:
    if "===" in line:
        return ACCENT
    if "REJECT" in line:
        return BAD
    if "ESCALATE" in line:
        return WARN
    if "ALLOW" in line:
        return GOOD
    return FG


def render_frame(lines_shown: list[str], caret: bool) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, WIDTH, 48], fill=(22, 27, 34))
    draw.text((MARGIN, 12), "psc10-capture-integrity  —  python3 demo.py --auto", font=title_font, fill=FG)

    y = 70
    for line in lines_shown[-((HEIGHT - 100) // LINE_HEIGHT):]:
        f = bold_font if "===" in line or "DECISION" in line else font
        draw.text((MARGIN, y), line, font=f, fill=color_for_line(line))
        y += LINE_HEIGHT

    if caret:
        draw.rectangle([MARGIN, y, MARGIN + 11, y + 18], fill=FG)

    return img


def main() -> None:
    FRAMES_DIR.mkdir(exist_ok=True)
    for old in FRAMES_DIR.glob("*.png"):
        old.unlink()

    raw_lines = Path("/tmp/demo_output.txt").read_text().splitlines()
    # Drop leading/trailing blank lines but keep internal spacing meaningful.
    lines = [ln for ln in raw_lines if True]

    concat_entries = []
    frame_index = 0

    def add_frame(img: Image.Image, duration_s: float) -> None:
        nonlocal frame_index
        path = FRAMES_DIR / f"f{frame_index:04d}.png"
        img.save(path)
        concat_entries.append((path, duration_s))
        frame_index += 1

    # Intro card.
    intro = Image.new("RGB", (WIDTH, HEIGHT), BG)
    d = ImageDraw.Draw(intro)
    d.text((MARGIN, HEIGHT // 2 - 60), "Backup clip — core decision pipeline", font=title_font, fill=FG)
    d.text((MARGIN, HEIGHT // 2 - 20), "Real output from demo.py --auto, captured and replayed.", font=font, fill=FG)
    d.text((MARGIN, HEIGHT // 2 + 10), "Best case / worst case / borderline / edge case — same code path.", font=font, fill=FG)
    add_frame(intro, 2.5)

    shown: list[str] = []
    for i, line in enumerate(lines):
        if line.strip() == "":
            continue
        shown.append(line)
        is_header = "===" in line
        duration = 2.3 if is_header else 1.25
        add_frame(render_frame(shown, caret=True), duration)

    # Final hold on the completed screen.
    add_frame(render_frame(shown, caret=False), 5.0)

    total = sum(d for _, d in concat_entries)
    print(f"Total planned duration: {total:.1f}s across {len(concat_entries)} frames")

    concat_list = FRAMES_DIR / "concat.txt"
    with open(concat_list, "w") as f:
        for path, duration in concat_entries:
            f.write(f"file '{path}'\n")
            f.write(f"duration {duration}\n")
        # ffmpeg concat demuxer quirk: repeat the last entry once more.
        f.write(f"file '{concat_entries[-1][0]}'\n")

    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-vsync", "vfr", "-pix_fmt", "yuv420p", str(OUTPUT_PATH),
        ],
        check=True,
        capture_output=True,
    )
    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

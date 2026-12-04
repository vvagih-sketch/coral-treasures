"""
reels.py - creates daily Coral Reels (1080x1920 MP4) with typewriter text, Neutro sans-serif typography, handle watermark, video backgrounds, and music.
"""
import json
import os
import random
import subprocess
import sys
from datetime import date
from PIL import Image, ImageDraw, ImageFont
import designer as D
import music
import writer as Wr

HERE = os.path.dirname(os.path.abspath(__file__))
BG_DIR = r"D:\Coral video factory\03_final_backgrounds"
RW, RH = 1080, 1920
FPS = 30


def get_random_background():
    if os.path.exists(BG_DIR):
        files = [os.path.join(BG_DIR, f) for f in os.listdir(BG_DIR) if f.endswith(".mp4")]
        if files:
            return random.choice(files)
    return None


def render_animated_reel_frames(quote_obj, outdir, duration=20.0, fps=30):
    total_frames = int(duration * fps)
    quote_text = quote_obj["quote"]
    tradition = quote_obj["tradition"]

    os.makedirs(outdir, exist_ok=True)
    frame_paths = []

    font_path = r"C:\Windows\Fonts\segoeuib.ttf"
    f_quote = ImageFont.truetype(font_path, 68) if os.path.exists(font_path) else D.head(68)
    f_sub = ImageFont.truetype(font_path, 34) if os.path.exists(font_path) else D.body(34)
    f_handle = ImageFont.truetype(font_path, 26) if os.path.exists(font_path) else D.body(26)

    lines = D.wrap(quote_text, f_quote, 920)
    full_text = " ".join(lines)
    total_chars = len(full_text)

    typewriter_frames = int(5 * fps)

    for frame_idx in range(total_frames):
        img = Image.new("RGBA", (RW, RH), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        cx = RW // 2

        if frame_idx < typewriter_frames:
            progress = frame_idx / typewriter_frames
            chars_to_show = int(total_chars * progress)
        else:
            chars_to_show = total_chars

        current_text = full_text[:chars_to_show]
        current_lines = D.wrap(current_text, f_quote, 920) if current_text else [""]

        lh = int(68 * 1.35)
        total_text_h = len(current_lines) * lh + 60
        start_y = (RH - total_text_h) // 2

        y = start_y
        for ln in current_lines:
            d.text((cx, y + 3), ln, font=f_quote, fill=(0, 0, 0, 150), anchor="mm")
            d.text((cx, y), ln, font=f_quote, fill=(255, 255, 255, 255), anchor="mm")
            y += lh

        if chars_to_show > 10:
            sub_text = f"— {tradition} —"
            sub_y = y + 45
            d.text((cx, sub_y + 2), sub_text, font=f_sub, fill=(0, 0, 0, 140), anchor="mm")
            d.text((cx, sub_y), sub_text, font=f_sub, fill=(255, 205, 110, 255), anchor="mm")

        handle_text = "@coral_treasures"
        handle_y = 1820
        d.text((cx, handle_y + 1), handle_text, font=f_handle, fill=(0, 0, 0, 140), anchor="mm")
        d.text((cx, handle_y), handle_text, font=f_handle, fill=(200, 215, 230, 200), anchor="mm")

        p = os.path.join(outdir, f"_anim_frame_{frame_idx:04d}.png")
        img.save(p, "PNG")
        frame_paths.append(p)

    return frame_paths


def make_reel(day, outdir, duration=20.0):
    os.makedirs(outdir, exist_ok=True)
    q = Wr.generate_day(day, save=True)

    print("Rendering animated typewriter frames with handle watermark...")
    frames_dir = os.path.join(outdir, "temp_frames")
    frame_paths = render_animated_reel_frames(q, frames_dir, duration=duration, fps=FPS)

    bg_video = get_random_background()
    song = music.pick(day, mood="calm")
    out_video = os.path.join(outdir, "reel.mp4")

    print("Encoding final Reel with FFmpeg...")
    if bg_video:
        af = f"afade=t=in:d=0.8,afade=t=out:st={duration - 1.5:.2f}:d=1.5,volume=0.6,loudnorm=I=-16:TP=-1.5"
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1", "-i", bg_video,
            "-framerate", str(FPS), "-i", os.path.join(frames_dir, "_anim_frame_%04d.png"),
            "-stream_loop", "-1", "-ss", str(song["start"]), "-i", song["path"],
            "-filter_complex", f"[0:v][1:v]overlay=shortest=1[v]",
            "-map", "[v]",
            "-map", f"2:a",
            "-af", af,
            "-t", str(duration),
            "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart",
            out_video
        ]
        subprocess.run(cmd, check=True)
    else:
        af = f"afade=t=in:d=0.8,afade=t=out:st={duration - 1.5:.2f}:d=1.5,volume=0.6"
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(FPS), "-i", os.path.join(frames_dir, "_anim_frame_%04d.png"),
            "-stream_loop", "-1", "-ss", str(song["start"]), "-i", song["path"],
            "-map", "0:v",
            "-map", "1:a",
            "-af", af,
            "-t", str(duration),
            "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart",
            out_video
        ]
        subprocess.run(cmd, check=True)

    for p in frame_paths:
        os.remove(p)
    if os.path.exists(frames_dir):
        os.rmdir(frames_dir)

    # Save caption with same name format expected by prepare.py
    with open(os.path.join(outdir, "reel_caption.txt"), "w", encoding="utf-8") as f:
        f.write(q["caption"] + f"\n\n{song['credit']}")

    # Also save general caption.txt for prepare.py compatibility
    with open(os.path.join(outdir, "caption.txt"), "w", encoding="utf-8") as f:
        f.write(q["caption"] + f"\n\n{song['credit']}")

    print(f"Coral Reel with watermark successfully generated at: {out_video}")


if __name__ == "__main__":
    d = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    outdir = os.path.join(HERE, "output", d.isoformat())
    make_reel(d, outdir)

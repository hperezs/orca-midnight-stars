import math
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "assets")
BACKDROP_DIR = os.path.join(OUT_DIR, "backdrops")
os.makedirs(OUT_DIR, exist_ok=True)

W, H = 1920, 1080
CW, CH = 8, 12  # crisp monospace character cell -> 240 x 90 ASCII grid
COLS, ROWS = W // CW, H // CH
FPS = 24
DURATION = 24  # seconds, seamless loop
N_FRAMES = FPS * DURATION

FONT_PATH = r"C:\Windows\Fonts\consola.ttf"
FONT = ImageFont.truetype(FONT_PATH, 12)

# Clean pure-symbol ramp (zero alphanumeric letters so it never competes with chat text)
RAMP = " .·:-=+*#%"


def make_glyph_mask(ch_char):
    """Pre-render a single ASCII character into a (CH, CW) float32 mask in [0, 1]."""
    img = Image.new("L", (CW, CH), 0)
    draw = ImageDraw.Draw(img)
    draw.text((0, 0), ch_char, fill=255, font=FONT)
    return np.asarray(img, dtype=np.float32) / 255.0


GLYPH_MASKS = {c: make_glyph_mask(c) for c in set(RAMP + "·+*°")}


def build_ascii_backdrop(backdrop_file, style):
    """Render the static 1920x1080 pure-symbol colored ASCII base layer once."""
    path = os.path.join(BACKDROP_DIR, backdrop_file)
    im = Image.open(path).convert("RGB").resize((COLS, ROWS), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    luma = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0

    if style == "day":
        # Light mode: airy frosted sky canvas behind crisp slate-blue/navy ASCII symbols
        # Darker silhouettes (mountains, pines, cabin) get denser symbols; bright snow/sky stays light & calm
        bg_small = np.clip(arr * 0.45 + np.array([128.0, 140.0, 152.0], dtype=np.float32), 0, 255).astype(np.uint8)
        canvas = np.asarray(
            Image.fromarray(bg_small, mode="RGB").resize((W, H), Image.Resampling.BILINEAR),
            dtype=np.float32,
        )
        for r in range(ROWS):
            y0 = r * CH
            for c in range(COLS):
                darkness = 1.0 - luma[r, c]
                # Map darkness to symbol density (skip pure bright white sky/snow to keep it airy)
                idx = min(len(RAMP) - 1, int((darkness ** 0.85) * len(RAMP)))
                ch_char = RAMP[idx]
                if ch_char == " ":
                    continue
                mask = GLYPH_MASKS[ch_char][:, :, None]
                # Deepen glyph color slightly for crisp readability on light background
                col = np.clip(arr[r, c] * 0.72, 12, 235)
                cell = canvas[y0:y0 + CH, c * CW:c * CW + CW]
                canvas[y0:y0 + CH, c * CW:c * CW + CW] = cell * (1.0 - mask) + col[None, None, :] * mask
    else:
        # Dark modes (night / sunset): deep atmospheric base + glowing colored pure-symbol ASCII
        bg_small = np.clip(arr * 0.30, 0, 255).astype(np.uint8)
        canvas = np.asarray(
            Image.fromarray(bg_small, mode="RGB").resize((W, H), Image.Resampling.BILINEAR),
            dtype=np.float32,
        )
        for r in range(ROWS):
            y0 = r * CH
            for c in range(COLS):
                v = luma[r, c]
                idx = min(len(RAMP) - 1, int((v ** 0.92) * len(RAMP)))
                ch_char = RAMP[idx]
                if ch_char == " ":
                    continue
                mask = GLYPH_MASKS[ch_char][:, :, None]
                col = np.clip(arr[r, c] * 1.22, 0, 255)
                cell = canvas[y0:y0 + CH, c * CW:c * CW + CW]
                canvas[y0:y0 + CH, c * CW:c * CW + CW] = cell * (1.0 - mask) + col[None, None, :] * mask

    return canvas


def build_ascii_snow(seed, style):
    """Multi-depth falling ASCII snow particles snapped to the monospace grid."""
    rng = np.random.default_rng(seed)
    flakes = []

    # Layer 1: Far distant fine dots (vy_cycles=1 -> full 24s fall)
    for _ in range(85):
        c0 = float(rng.uniform(0, COLS))
        r0 = float(rng.uniform(0, ROWS))
        vy_cycles = 1
        vx_cycles = 0
        sway_amp = float(rng.uniform(1.2, 3.0))
        sway_cycles = int(rng.choice([1, 2]))
        phase = float(rng.uniform(0, 2.0 * math.pi))
        glyph = "·" if rng.random() < 0.7 else "."
        if style == "night":
            col = np.array([185.0, 215.0, 252.0], dtype=np.float32)
            alpha_max = 0.65
        elif style == "sunset":
            col = np.array([250.0, 222.0, 198.0], dtype=np.float32)
            alpha_max = 0.65
        else:
            col = np.array([255.0, 255.0, 255.0], dtype=np.float32)
            alpha_max = 0.85
        flakes.append((c0, r0, vy_cycles, vx_cycles, sway_amp, sway_cycles, phase, glyph, col, alpha_max))

    # Layer 2: Mid-depth drifting snow glyphs (vy_cycles=2 -> 12s fall)
    for _ in range(55):
        c0 = float(rng.uniform(0, COLS))
        r0 = float(rng.uniform(0, ROWS))
        vy_cycles = 2
        vx_cycles = 1 if rng.random() < 0.3 else 0
        sway_amp = float(rng.uniform(2.5, 5.5))
        sway_cycles = int(rng.choice([1, 2]))
        phase = float(rng.uniform(0, 2.0 * math.pi))
        glyph = str(rng.choice(["*", "+", "°", "·"]))
        if style == "night":
            col = np.array([220.0, 238.0, 255.0], dtype=np.float32)
            alpha_max = 0.88
        elif style == "sunset":
            col = np.array([255.0, 236.0, 216.0], dtype=np.float32)
            alpha_max = 0.85
        else:
            col = np.array([255.0, 255.0, 255.0], dtype=np.float32)
            alpha_max = 0.95
        flakes.append((c0, r0, vy_cycles, vx_cycles, sway_amp, sway_cycles, phase, glyph, col, alpha_max))

    # Layer 3: Foreground larger crisp snow asterisks (vy_cycles=3 -> 8s fall)
    for _ in range(18):
        c0 = float(rng.uniform(0, COLS))
        r0 = float(rng.uniform(0, ROWS))
        vy_cycles = 3
        vx_cycles = 1 if rng.random() < 0.45 else 0
        sway_amp = float(rng.uniform(4.0, 7.5))
        sway_cycles = 1
        phase = float(rng.uniform(0, 2.0 * math.pi))
        glyph = "*" if rng.random() < 0.65 else "+"
        if style == "night":
            col = np.array([240.0, 248.0, 255.0], dtype=np.float32)
            alpha_max = 0.95
        elif style == "sunset":
            col = np.array([255.0, 242.0, 226.0], dtype=np.float32)
            alpha_max = 0.92
        else:
            col = np.array([255.0, 255.0, 255.0], dtype=np.float32)
            alpha_max = 1.0
        flakes.append((c0, r0, vy_cycles, vx_cycles, sway_amp, sway_cycles, phase, glyph, col, alpha_max))

    return flakes


def build_ascii_stars(seed):
    """Sparse twinkling ASCII stars in the upper night sky."""
    rng = np.random.default_rng(seed)
    stars = []
    for _ in range(40):
        c = int(rng.integers(4, COLS - 4))
        r = int(rng.integers(2, int(ROWS * 0.35)))
        # Keep clear of crescent moon area
        if 36 < c < 60 and 12 < r < 27:
            continue
        glyph = "+" if rng.random() < 0.35 else "·"
        col = np.array([220.0, 238.0, 255.0], dtype=np.float32) if rng.random() < 0.82 else np.array([255.0, 226.0, 185.0], dtype=np.float32)
        t_start = float(rng.uniform(0.0, 1.0))
        life = float(rng.uniform(0.24, 0.42))
        stars.append((c, r, glyph, col, t_start, life))
    return stars


def stamp_cell(frame, col_idx, row_idx, glyph, color, alpha, style):
    c = col_idx % COLS
    r = row_idx % ROWS
    x0 = c * CW
    y0 = r * CH
    mask = GLYPH_MASKS[glyph][:, :, None] * alpha
    cell = frame[y0:y0 + CH, x0:x0 + CW]
    if style == "day":
        # Subtle icy contrast halo on bright sky so white snow glyphs pop crisply
        frame[y0:y0 + CH, x0:x0 + CW] = cell * (1.0 - mask) + color[None, None, :] * mask
    else:
        frame[y0:y0 + CH, x0:x0 + CW] = cell * (1.0 - mask) + color[None, None, :] * mask


def render_ascii_snow(out_name, backdrop_file, style, seed):
    base_canvas = build_ascii_backdrop(backdrop_file, style)
    flakes = build_ascii_snow(seed, style)
    stars = build_ascii_stars(seed + 500) if style == "night" else []

    # Subtle cozy hearth glow over cabin window cells for night & sunset
    y_grid, x_grid = np.mgrid[0:H, 0:W].astype(np.float32)
    win_x, win_y = 0.652 * W, 0.768 * H
    win_glow = np.exp(-((x_grid - win_x) ** 2 + (y_grid - win_y) ** 2) / (2.0 * 30.0 ** 2))
    # Pre-slice small bounding box around window for fast per-frame update
    wx0, wx1 = max(0, int(win_x) - 90), min(W, int(win_x) + 90)
    wy0, wy1 = max(0, int(win_y) - 90), min(H, int(win_y) + 90)
    win_patch = win_glow[wy0:wy1, wx0:wx1]

    mp4_path = os.path.join(OUT_DIR, f"{out_name}.mp4")
    png_path = os.path.join(OUT_DIR, f"{out_name}.png")

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        mp4_path,
    ]

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    for f in range(N_FRAMES):
        t_norm = f / N_FRAMES
        angle = 2.0 * math.pi * t_norm

        frame = base_canvas.copy()

        # Subtle warm cabin window breathing on night & sunset
        if style in ("night", "sunset"):
            hearth = 0.5 + 0.5 * math.sin(3.0 * angle)
            frame[wy0:wy1, wx0:wx1, 0] += win_patch * (22.0 * hearth)
            frame[wy0:wy1, wx0:wx1, 1] += win_patch * (13.0 * hearth)
            frame[wy0:wy1, wx0:wx1, 2] += win_patch * (4.0 * hearth)

        # Gentle fading ASCII stars in upper night sky
        for c, r, glyph, col, t_start, life in stars:
            dt = (t_norm - t_start) % 1.0
            if dt < life:
                u = dt / life
                env = math.sin(math.pi * u) ** 2
                stamp_cell(frame, c, r, glyph, col, env * 0.9, style)

        # Multi-depth falling ASCII snow snapped to character grid
        for c0, r0, vy_cycles, vx_cycles, sway_amp, sway_cycles, phase, glyph, col, alpha_max in flakes:
            rf = (r0 + vy_cycles * ROWS * t_norm) % ROWS
            cf = (c0 + vx_cycles * COLS * t_norm + sway_amp * math.sin(sway_cycles * angle + phase)) % COLS
            alpha = alpha_max * (0.72 + 0.28 * (0.5 + 0.5 * math.sin(2.0 * angle + phase * 1.7)))
            stamp_cell(frame, int(round(cf)), int(round(rf)), glyph, col, alpha, style)

        img_u8 = np.clip(frame, 0, 255).astype(np.uint8)

        if f == 0:
            Image.fromarray(img_u8, mode="RGB").save(png_path, optimize=True)

        proc.stdin.write(img_u8.tobytes())

    proc.stdin.close()
    _, stderr = proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed for {out_name}:\n{stderr.decode('utf-8', errors='replace')}")

    print(f"Generated {mp4_path} ({os.path.getsize(mp4_path)/1024:.1f} KB) and {png_path} ({os.path.getsize(png_path)/1024:.1f} KB)")


if __name__ == "__main__":
    render_ascii_snow("midnight-snow", "cabin-night.jpg", "night", seed=77)
    render_ascii_snow("arctic-snowfall", "cabin-day.jpg", "day", seed=99)
    render_ascii_snow("alpine-dusk", "cabin-sunset.jpg", "sunset", seed=123)

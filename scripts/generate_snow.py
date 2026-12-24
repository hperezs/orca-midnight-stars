import math
import os
import subprocess
import numpy as np
from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "assets")
BACKDROP_DIR = os.path.join(OUT_DIR, "backdrops")
os.makedirs(OUT_DIR, exist_ok=True)

W, H = 1280, 720
FPS = 24
DURATION = 24  # seconds, seamless loop
N_FRAMES = FPS * DURATION


def load_backdrop(filename):
    path = os.path.join(BACKDROP_DIR, filename)
    img = Image.open(path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    return np.asarray(img, dtype=np.float32)


def precompute_flake_stamp(radius, soft_bokeh=False):
    pad = int(math.ceil(radius * (2.6 if soft_bokeh else 3.4))) + 2
    yy, xx = np.mgrid[-pad:pad + 1, -pad:pad + 1].astype(np.float32)
    dist2 = xx ** 2 + yy ** 2
    if soft_bokeh:
        stamp = np.exp(-dist2 / (2.0 * (radius * 0.72) ** 2))
    else:
        core = np.exp(-dist2 / (2.0 * (radius * 0.65) ** 2))
        halo = 0.28 * np.exp(-dist2 / (2.0 * (radius * 1.75) ** 2))
        stamp = core + halo
    return pad, stamp


def build_flakes(seed, style):
    rng = np.random.default_rng(seed)
    flakes = []

    # Layer 1: Far distant fine snow specks (vy_cycles=1 -> 24s calm fall)
    for _ in range(95):
        x0 = float(rng.uniform(0, W))
        y0 = float(rng.uniform(0, H))
        radius = float(rng.uniform(0.9, 1.5))
        vy_cycles = 1
        vx_cycles = 0
        sway_amp = float(rng.uniform(10.0, 24.0))
        sway_cycles = int(rng.choice([1, 2]))
        phase = float(rng.uniform(0, 2.0 * math.pi))
        if style == "night":
            peak = float(rng.uniform(85, 145))
            color = np.array([0.80, 0.90, 1.0], dtype=np.float32)
        elif style == "sunset":
            peak = float(rng.uniform(80, 140))
            color = np.array([1.0, 0.91, 0.84], dtype=np.float32)
        else:  # day
            peak = float(rng.uniform(65, 105))
            color = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        pad, stamp = precompute_flake_stamp(radius, soft_bokeh=False)
        flakes.append((x0, y0, vy_cycles, vx_cycles, sway_amp, sway_cycles, phase, pad, stamp[:, :, None] * (color[None, None, :] * peak)))

    # Layer 2: Mid-depth drifting snow bits (vy_cycles=2 -> 12s fall)
    for _ in range(55):
        x0 = float(rng.uniform(0, W))
        y0 = float(rng.uniform(0, H))
        radius = float(rng.uniform(1.8, 3.2))
        vy_cycles = 2
        vx_cycles = 1 if rng.random() < 0.35 else 0
        sway_amp = float(rng.uniform(22.0, 44.0))
        sway_cycles = int(rng.choice([1, 2]))
        phase = float(rng.uniform(0, 2.0 * math.pi))
        if style == "night":
            peak = float(rng.uniform(135, 205))
            color = np.array([0.88, 0.95, 1.0], dtype=np.float32)
        elif style == "sunset":
            peak = float(rng.uniform(130, 195))
            color = np.array([1.0, 0.93, 0.86], dtype=np.float32)
        else:  # day
            peak = float(rng.uniform(95, 140))
            color = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        pad, stamp = precompute_flake_stamp(radius, soft_bokeh=False)
        flakes.append((x0, y0, vy_cycles, vx_cycles, sway_amp, sway_cycles, phase, pad, stamp[:, :, None] * (color[None, None, :] * peak)))

    # Layer 3: Foreground soft out-of-focus snow bokeh (vy_cycles=3 -> 8s fall)
    for _ in range(16):
        x0 = float(rng.uniform(0, W))
        y0 = float(rng.uniform(0, H))
        radius = float(rng.uniform(6.0, 11.0))
        vy_cycles = 3
        vx_cycles = 1 if rng.random() < 0.5 else 0
        sway_amp = float(rng.uniform(35.0, 62.0))
        sway_cycles = 1
        phase = float(rng.uniform(0, 2.0 * math.pi))
        if style == "night":
            peak = float(rng.uniform(48, 84))
            color = np.array([0.84, 0.93, 1.0], dtype=np.float32)
        elif style == "sunset":
            peak = float(rng.uniform(46, 80))
            color = np.array([1.0, 0.90, 0.82], dtype=np.float32)
        else:  # day
            peak = float(rng.uniform(55, 88))
            color = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        pad, stamp = precompute_flake_stamp(radius, soft_bokeh=True)
        flakes.append((x0, y0, vy_cycles, vx_cycles, sway_amp, sway_cycles, phase, pad, stamp[:, :, None] * (color[None, None, :] * peak)))

    return flakes


def build_upper_sky_stars(seed):
    """Sparse, gently fading stars tucked into the upper night sky above the mountain peaks."""
    rng = np.random.default_rng(seed)
    stars = []
    for _ in range(42):
        sx = float(rng.uniform(30, W - 30))
        sy = float(rng.uniform(22, int(H * 0.36)))  # strictly above the mountain ridge
        # Avoid overlapping the crescent moon area (roughly x: 200..315, y: 100..210)
        if 195 < sx < 325 and 95 < sy < 215:
            continue
        radius = float(rng.uniform(0.85, 1.65))
        peak = float(rng.uniform(110, 190))
        t_start = float(rng.uniform(0.0, 1.0))
        life = float(rng.uniform(0.24, 0.44))
        color = np.array([0.85, 0.93, 1.0], dtype=np.float32) if rng.random() < 0.82 else np.array([1.0, 0.90, 0.76], dtype=np.float32)
        pad, stamp = precompute_flake_stamp(radius, soft_bokeh=False)
        stars.append((sx, sy, pad, stamp[:, :, None] * (color[None, None, :] * peak), t_start, life))
    return stars


def blit_wrap(frame, cx, cy, pad, stamp_rgb, alpha):
    ix = int(round(cx))
    iy = int(round(cy))
    for ox in (0, -W, W):
        x0 = ix + ox - pad
        x1 = ix + ox + pad + 1
        if x1 <= 0 or x0 >= W:
            continue
        sx0 = max(0, -x0)
        dx0 = max(0, x0)
        dx1 = min(W, x1)
        sx1 = sx0 + (dx1 - dx0)

        for oy in (0, -H, H):
            y0 = iy + oy - pad
            y1 = iy + oy + pad + 1
            if y1 <= 0 or y0 >= H:
                continue
            sy0 = max(0, -y0)
            dy0 = max(0, y0)
            dy1 = min(H, y1)
            sy1 = sy0 + (dy1 - dy0)
            frame[dy0:dy1, dx0:dx1] += stamp_rgb[sy0:sy1, sx0:sx1] * alpha


def render_cabin_snow(out_name, backdrop_file, style, seed):
    base_img = load_backdrop(backdrop_file)
    flakes = build_flakes(seed, style)
    stars = build_upper_sky_stars(seed + 500) if style == "night" else []

    # Subtle cozy hearth glow breathing over the cabin window for night & sunset
    y_grid, x_grid = np.mgrid[0:H, 0:W].astype(np.float32)
    win_x, win_y = 0.652 * W, 0.768 * H
    win_glow = np.exp(-((x_grid - win_x) ** 2 + (y_grid - win_y) ** 2) / (2.0 * 24.0 ** 2))

    mp4_path = os.path.join(OUT_DIR, f"{out_name}.mp4")
    png_path = os.path.join(OUT_DIR, f"{out_name}.png")

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        mp4_path,
    ]

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    for f in range(N_FRAMES):
        t_norm = f / N_FRAMES
        angle = 2.0 * math.pi * t_norm

        frame = base_img.copy()

        # Subtle warm cabin window breathing on night & sunset
        if style in ("night", "sunset"):
            hearth = 0.5 + 0.5 * math.sin(3.0 * angle)
            frame[:, :, 0] += win_glow * (14.0 * hearth)
            frame[:, :, 1] += win_glow * (8.5 * hearth)
            frame[:, :, 2] += win_glow * (2.5 * hearth)

        # Gentle fading stars in upper night sky
        for sx, sy, pad, stamp_rgb, t_start, life in stars:
            dt = (t_norm - t_start) % 1.0
            if dt < life:
                u = dt / life
                env = math.sin(math.pi * u) ** 2
                blit_wrap(frame, sx, sy, pad, stamp_rgb, env)

        # Multi-depth falling snow
        for x0, y0, vy_cycles, vx_cycles, sway_amp, sway_cycles, phase, pad, stamp_rgb in flakes:
            cy = (y0 + vy_cycles * H * t_norm) % H
            cx = (x0 + vx_cycles * W * t_norm + sway_amp * math.sin(sway_cycles * angle + phase)) % W
            alpha = 0.72 + 0.28 * (0.5 + 0.5 * math.sin(2.0 * angle + phase * 1.7))
            blit_wrap(frame, cx, cy, pad, stamp_rgb, alpha)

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
    render_cabin_snow("midnight-snow", "cabin-night.jpg", "night", seed=77)
    render_cabin_snow("arctic-snowfall", "cabin-day.jpg", "day", seed=99)
    render_cabin_snow("alpine-dusk", "cabin-sunset.jpg", "sunset", seed=123)

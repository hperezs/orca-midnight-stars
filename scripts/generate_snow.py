import math
import os
import subprocess
import numpy as np
from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "assets")
os.makedirs(OUT_DIR, exist_ok=True)

W, H = 1280, 720
FPS = 24
DURATION = 24  # seconds, seamless loop
N_FRAMES = FPS * DURATION

y_grid, x_grid = np.mgrid[0:H, 0:W].astype(np.float32)
nx = x_grid / W
ny = y_grid / H


def precompute_flake_stamp(radius, soft_bokeh=False):
    pad = int(math.ceil(radius * (2.6 if soft_bokeh else 3.4))) + 2
    size = 2 * pad + 1
    yy, xx = np.mgrid[-pad:pad + 1, -pad:pad + 1].astype(np.float32)
    dist2 = xx ** 2 + yy ** 2
    if soft_bokeh:
        # Soft out-of-focus snow bokeh disc
        stamp = np.exp(-dist2 / (2.0 * (radius * 0.72) ** 2))
    else:
        # Crisp snow bit core + delicate soft edge
        core = np.exp(-dist2 / (2.0 * (radius * 0.65) ** 2))
        halo = 0.26 * np.exp(-dist2 / (2.0 * (radius * 1.75) ** 2))
        stamp = core + halo
    return pad, stamp


def build_flakes(seed, mode):
    rng = np.random.default_rng(seed)
    flakes = []

    # Layer 1: Far distant fine snow specks (vy_cycles=1 -> 24s fall)
    for _ in range(95):
        x0 = float(rng.uniform(0, W))
        y0 = float(rng.uniform(0, H))
        radius = float(rng.uniform(0.9, 1.5))
        vy_cycles = 1
        vx_cycles = 0
        sway_amp = float(rng.uniform(10.0, 24.0))
        sway_cycles = int(rng.choice([1, 2]))
        phase = float(rng.uniform(0, 2.0 * math.pi))
        if mode == "dark":
            peak = float(rng.uniform(85, 145))
            color = np.array([0.78, 0.89, 1.0], dtype=np.float32)
        else:
            peak = float(rng.uniform(55, 95))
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
        if mode == "dark":
            peak = float(rng.uniform(140, 215))
            color = np.array([0.88, 0.94, 1.0], dtype=np.float32)
        else:
            peak = float(rng.uniform(85, 130))
            color = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        pad, stamp = precompute_flake_stamp(radius, soft_bokeh=False)
        flakes.append((x0, y0, vy_cycles, vx_cycles, sway_amp, sway_cycles, phase, pad, stamp[:, :, None] * (color[None, None, :] * peak)))

    # Layer 3: Foreground soft out-of-focus flakes (vy_cycles=3 -> 8s fall)
    for _ in range(16):
        x0 = float(rng.uniform(0, W))
        y0 = float(rng.uniform(0, H))
        radius = float(rng.uniform(6.0, 11.5))
        vy_cycles = 3
        vx_cycles = 1 if rng.random() < 0.5 else 0
        sway_amp = float(rng.uniform(35.0, 65.0))
        sway_cycles = 1
        phase = float(rng.uniform(0, 2.0 * math.pi))
        if mode == "dark":
            peak = float(rng.uniform(52, 90))
            color = np.array([0.82, 0.92, 1.0], dtype=np.float32)
        else:
            peak = float(rng.uniform(55, 88))
            color = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        pad, stamp = precompute_flake_stamp(radius, soft_bokeh=True)
        flakes.append((x0, y0, vy_cycles, vx_cycles, sway_amp, sway_cycles, phase, pad, stamp[:, :, None] * (color[None, None, :] * peak)))

    return flakes


def blit_wrap(frame, cx, cy, pad, stamp_rgb, alpha):
    """Draw stamp_rgb * alpha centered at (cx, cy) with seamless edge wrapping."""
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


def render_snow_theme(name, mode, seed):
    rng = np.random.default_rng(seed + 1)

    if mode == "dark":
        # Velvety midnight winter sky with soft moonlit blue glow near top
        base_r = 6.0 + 10.0 * (1.0 - ny) ** 1.2 + 8.0 * np.exp(-((nx - 0.55) ** 2 / 0.28 + (ny - 0.18) ** 2 / 0.20))
        base_g = 13.0 + 21.0 * (1.0 - ny) ** 1.15 + 17.0 * np.exp(-((nx - 0.55) ** 2 / 0.28 + (ny - 0.18) ** 2 / 0.20))
        base_b = 27.0 + 40.0 * (1.0 - ny) ** 1.05 + 32.0 * np.exp(-((nx - 0.55) ** 2 / 0.28 + (ny - 0.18) ** 2 / 0.20))
    else:
        # Cool frosted glacier winter sky (rich enough that white snow pops clearly at 0.2 opacity)
        base_r = 136.0 + 46.0 * (1.0 - ny) ** 1.1 + 22.0 * np.exp(-((nx - 0.60) ** 2 / 0.30 + (ny - 0.22) ** 2 / 0.22))
        base_g = 172.0 + 40.0 * (1.0 - ny) ** 1.1 + 20.0 * np.exp(-((nx - 0.60) ** 2 / 0.30 + (ny - 0.22) ** 2 / 0.22))
        base_b = 216.0 + 26.0 * (1.0 - ny) ** 1.0 + 14.0 * np.exp(-((nx - 0.60) ** 2 / 0.30 + (ny - 0.22) ** 2 / 0.22))

    base_sky = np.stack([base_r, base_g, base_b], axis=-1)
    flakes = build_flakes(seed, mode)
    dither = rng.uniform(-0.42, 0.42, size=(H, W, 3)).astype(np.float32)

    mp4_path = os.path.join(OUT_DIR, f"{name}.mp4")
    png_path = os.path.join(OUT_DIR, f"{name}.png")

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

        frame = base_sky.copy()

        # Subtle atmospheric winter light breathing
        b = 0.5 + 0.5 * math.sin(angle)
        glow_mask = np.exp(-((nx - (0.52 + 0.06 * math.sin(angle))) ** 2 / 0.24 + (ny - 0.22) ** 2 / 0.16))
        if mode == "dark":
            frame[:, :, 0] += glow_mask * (3.5 * b)
            frame[:, :, 1] += glow_mask * (8.5 * b)
            frame[:, :, 2] += glow_mask * (16.0 * b)
        else:
            frame[:, :, 0] += glow_mask * (14.0 * b)
            frame[:, :, 1] += glow_mask * (14.0 * b)
            frame[:, :, 2] += glow_mask * (11.0 * b)

        for x0, y0, vy_cycles, vx_cycles, sway_amp, sway_cycles, phase, pad, stamp_rgb in flakes:
            cy = (y0 + vy_cycles * H * t_norm) % H
            cx = (x0 + vx_cycles * W * t_norm + sway_amp * math.sin(sway_cycles * angle + phase)) % W
            # Gentle light-catch shimmer as flakes tumble
            alpha = 0.72 + 0.28 * (0.5 + 0.5 * math.sin(2.0 * angle + phase * 1.7))
            blit_wrap(frame, cx, cy, pad, stamp_rgb, alpha)

        frame += dither
        img_u8 = np.clip(frame, 0, 255).astype(np.uint8)

        if f == 0:
            Image.fromarray(img_u8, mode="RGB").save(png_path, optimize=True)

        proc.stdin.write(img_u8.tobytes())

    proc.stdin.close()
    _, stderr = proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed for {name}:\n{stderr.decode('utf-8', errors='replace')}")

    print(f"Generated {mp4_path} ({os.path.getsize(mp4_path)/1024:.1f} KB) and {png_path} ({os.path.getsize(png_path)/1024:.1f} KB)")


if __name__ == "__main__":
    render_snow_theme("midnight-snow", "dark", seed=77)
    render_snow_theme("arctic-snowfall", "light", seed=99)

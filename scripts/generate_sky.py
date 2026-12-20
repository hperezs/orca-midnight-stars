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
DURATION = 16  # seconds, seamless loop
N_FRAMES = FPS * DURATION

rng = np.random.default_rng(42)

y_grid, x_grid = np.mgrid[0:H, 0:W].astype(np.float32)
nx = x_grid / W
ny = y_grid / H

# Base deep midnight navy sky gradient
base_r = 6.0 + 7.0 * (1.0 - ny) ** 1.3 + 4.0 * np.exp(-((nx - 0.72) ** 2 / 0.22 + (ny - 0.25) ** 2 / 0.18))
base_g = 12.0 + 14.0 * (1.0 - ny) ** 1.2 + 9.0 * np.exp(-((nx - 0.72) ** 2 / 0.22 + (ny - 0.25) ** 2 / 0.18))
base_b = 25.0 + 26.0 * (1.0 - ny) ** 1.1 + 18.0 * np.exp(-((nx - 0.72) ** 2 / 0.22 + (ny - 0.25) ** 2 / 0.18))

# Secondary subtle celestial haze
haze2 = np.exp(-((nx - 0.22) ** 2 / 0.18 + (ny - 0.72) ** 2 / 0.20))
base_r += 2.0 * haze2
base_g += 8.0 * haze2
base_b += 15.0 * haze2

base_sky = np.stack([base_r, base_g, base_b], axis=-1)

neb1 = np.exp(-((nx - 0.65) ** 2 / 0.14 + (ny - 0.30) ** 2 / 0.10))
neb2 = np.exp(-((nx - 0.30) ** 2 / 0.16 + (ny - 0.55) ** 2 / 0.12))

n_stars = 175
stars = []
for _ in range(n_stars):
    sx = float(rng.uniform(20, W - 20))
    sy = float(rng.uniform(20, H - 20))
    tier = rng.random()
    if tier < 0.72:
        radius = float(rng.uniform(0.7, 1.15))
        peak = float(rng.uniform(75, 135))
        amp = float(rng.uniform(0.15, 0.35))
    elif tier < 0.94:
        radius = float(rng.uniform(1.15, 1.75))
        peak = float(rng.uniform(140, 200))
        amp = float(rng.uniform(0.18, 0.38))
    else:
        radius = float(rng.uniform(1.8, 2.5))
        peak = float(rng.uniform(195, 240))
        amp = float(rng.uniform(0.15, 0.32))

    c_roll = rng.random()
    if c_roll < 0.55:
        color = np.array([0.82, 0.91, 1.0], dtype=np.float32)
    elif c_roll < 0.88:
        color = np.array([0.62, 0.82, 1.0], dtype=np.float32)
    else:
        color = np.array([1.0, 0.90, 0.76], dtype=np.float32)

    cycles = 1 if rng.random() < 0.65 else 2
    phase = float(rng.uniform(0, 2.0 * math.pi))

    pad = int(math.ceil(radius * 5.0)) + 2
    x0 = max(0, int(sx) - pad)
    x1 = min(W, int(sx) + pad + 1)
    y0 = max(0, int(sy) - pad)
    y1 = min(H, int(sy) + pad + 1)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dist2 = (xx - sx) ** 2 + (yy - sy) ** 2
    core = np.exp(-dist2 / (2.0 * (radius * 0.65) ** 2))
    halo = 0.28 * np.exp(-dist2 / (2.0 * (radius * 2.1) ** 2))
    patch = (core + halo) * peak

    stars.append((x0, x1, y0, y1, patch[:, :, None] * color[None, None, :], cycles, phase, amp))

dither = rng.uniform(-0.45, 0.45, size=(H, W, 3)).astype(np.float32)

mp4_path = os.path.join(OUT_DIR, "midnight-stars.mp4")
png_path = os.path.join(OUT_DIR, "midnight-stars.png")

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
    b1 = 0.5 + 0.5 * math.sin(angle)
    b2 = 0.5 + 0.5 * math.sin(angle + 2.1)
    frame[:, :, 0] += neb1 * (2.5 * b1) + neb2 * (1.5 * b2)
    frame[:, :, 1] += neb1 * (6.0 * b1) + neb2 * (4.5 * b2)
    frame[:, :, 2] += neb1 * (12.0 * b1) + neb2 * (9.5 * b2)

    for x0, x1, y0, y1, patch_rgb, cycles, phase, amp in stars:
        twinkle = (1.0 - amp) + amp * (0.5 + 0.5 * math.sin(cycles * angle + phase))
        frame[y0:y1, x0:x1] += patch_rgb * twinkle

    frame += dither
    img_u8 = np.clip(frame, 0, 255).astype(np.uint8)

    if f == 0:
        Image.fromarray(img_u8, mode="RGB").save(png_path, optimize=True)

    proc.stdin.write(img_u8.tobytes())

proc.stdin.close()
_, stderr = proc.communicate()
if proc.returncode != 0:
    raise RuntimeError(f"ffmpeg failed:\n{stderr.decode('utf-8', errors='replace')}")

print(f"Generated {mp4_path} ({os.path.getsize(mp4_path)/1024:.1f} KB) and {png_path} ({os.path.getsize(png_path)/1024:.1f} KB)")

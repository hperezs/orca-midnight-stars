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

rng = np.random.default_rng(108)

y_grid, x_grid = np.mgrid[0:H, 0:W].astype(np.float32)
nx = x_grid / W
ny = y_grid / H

# Richer frosted glacial-blue sky/mist base so it stays clearly visible behind 0.2 background opacity!
# Top-left & bottom corners have cool slate-glacier depth (#9abae0), center-right lifts toward soft ice (#d6e7fa)
base_r = 152.0 + 42.0 * (1.0 - ny) ** 1.1 + 26.0 * np.exp(-((nx - 0.68) ** 2 / 0.26 + (ny - 0.26) ** 2 / 0.22))
base_g = 184.0 + 36.0 * (1.0 - ny) ** 1.1 + 22.0 * np.exp(-((nx - 0.68) ** 2 / 0.26 + (ny - 0.26) ** 2 / 0.22))
base_b = 222.0 + 24.0 * (1.0 - ny) ** 1.0 + 16.0 * np.exp(-((nx - 0.68) ** 2 / 0.26 + (ny - 0.26) ** 2 / 0.22))

# Subtle deeper glacial-slate corner depth for atmospheric contrast
frost = np.exp(-((nx - 0.16) ** 2 / 0.22 + (ny - 0.80) ** 2 / 0.24))
base_r -= 24.0 * frost
base_g -= 18.0 * frost
base_b -= 8.0 * frost

base_sky = np.stack([base_r, base_g, base_b], axis=-1)

# 1. Spawning/fading luminous mist bokeh orbs (~48) that fade 0 -> peak -> 0 while slowly drifting
bokeh_orbs = []
for _ in range(48):
    bx = float(rng.uniform(40, W - 40))
    by = float(rng.uniform(40, H - 40))
    radius = float(rng.uniform(28.0, 74.0))
    # Gentle drift during its lifetime
    vx = float(rng.uniform(-22.0, 32.0))
    vy = float(rng.uniform(18.0, 48.0))  # slow serene snow/mist drift downward
    t_start = float(rng.uniform(0.0, 1.0))
    life = float(rng.uniform(0.24, 0.42))  # 5.8s..10s smooth bloom & dissolve
    # Mix of bright snow-white light orbs and soft deeper glacier-blue mist orbs for real depth
    if rng.random() < 0.70:
        peak = float(rng.uniform(34.0, 58.0))
        color = np.array([1.0, 1.0, 1.0], dtype=np.float32)  # luminous frosted white
    else:
        peak = float(rng.uniform(-30.0, -18.0))
        color = np.array([0.85, 0.55, 0.15], dtype=np.float32)  # deepens blue-slate shadow mist
    bokeh_orbs.append((bx, by, radius, vx, vy, t_start, life, peak, color))

# 2. Spawning/fading snow-crystal / ice-light sparkles (~85) popping in and out across the sky
glints = []
for _ in range(85):
    gx = float(rng.uniform(25, W - 25))
    gy = float(rng.uniform(25, H - 25))
    radius = float(rng.uniform(1.6, 3.6))
    vx = float(rng.uniform(-16.0, 22.0))
    vy = float(rng.uniform(22.0, 52.0))
    t_start = float(rng.uniform(0.0, 1.0))
    life = float(rng.uniform(0.16, 0.30))  # 3.8s..7.2s gentle fade in/out
    peak = float(rng.uniform(68.0, 115.0))
    if rng.random() < 0.78:
        color = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    else:
        color = np.array([0.82, 0.95, 1.0], dtype=np.float32)
    glints.append((gx, gy, radius, vx, vy, t_start, life, peak, color))

dither = rng.uniform(-0.4, 0.4, size=(H, W, 3)).astype(np.float32)

mp4_path = os.path.join(OUT_DIR, "arctic-mist.mp4")
png_path = os.path.join(OUT_DIR, "arctic-mist.png")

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

    # Two slowly drifting translucent mist veils (noticeable, airy movement)
    mx1 = 0.32 + 0.10 * math.sin(angle)
    my1 = 0.34 + 0.05 * math.cos(angle)
    mist1 = np.exp(-((nx - mx1) ** 2 / 0.16 + (ny - my1) ** 2 / 0.09))
    b1 = 0.3 + 0.7 * (0.5 + 0.5 * math.sin(angle))

    mx2 = 0.72 + 0.10 * math.cos(angle + 1.4)
    my2 = 0.64 + 0.05 * math.sin(angle + 1.4)
    mist2 = np.exp(-((nx - mx2) ** 2 / 0.18 + (ny - my2) ** 2 / 0.10))
    b2 = 0.3 + 0.7 * (0.5 + 0.5 * math.sin(angle + 2.6))

    frame[:, :, 0] += mist1 * (28.0 * b1) + mist2 * (24.0 * b2)
    frame[:, :, 1] += mist1 * (26.0 * b1) + mist2 * (23.0 * b2)
    frame[:, :, 2] += mist1 * (20.0 * b1) + mist2 * (19.0 * b2)

    # Spawning/fading bokeh orbs
    for bx, by, radius, vx, vy, t_start, life, peak, color in bokeh_orbs:
        dt = (t_norm - t_start) % 1.0
        if dt >= life:
            continue
        u = dt / life  # 0..1
        env = math.sin(math.pi * u) ** 2
        cx = bx + vx * (u - 0.5)
        cy = by + vy * (u - 0.5)
        pad = int(radius * 2.4) + 2
        x0 = max(0, int(cx) - pad)
        x1 = min(W, int(cx) + pad + 1)
        y0 = max(0, int(cy) - pad)
        y1 = min(H, int(cy) + pad + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dist2 = (xx - cx) ** 2 + (yy - cy) ** 2
        glow = np.exp(-dist2 / (2.0 * (radius * 0.78) ** 2)) * (peak * env)
        frame[y0:y1, x0:x1] += glow[:, :, None] * color[None, None, :]

    # Spawning/fading snow-crystal sparkles
    for gx, gy, radius, vx, vy, t_start, life, peak, color in glints:
        dt = (t_norm - t_start) % 1.0
        if dt >= life:
            continue
        u = dt / life
        env = math.sin(math.pi * u) ** 2
        cx = gx + vx * (u - 0.5)
        cy = gy + vy * (u - 0.5)
        pad = int(radius * 4.2) + 2
        x0 = max(0, int(cx) - pad)
        x1 = min(W, int(cx) + pad + 1)
        y0 = max(0, int(cy) - pad)
        y1 = min(H, int(cy) + pad + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dist2 = (xx - cx) ** 2 + (yy - cy) ** 2
        core = np.exp(-dist2 / (2.0 * (radius * 0.65) ** 2))
        halo = 0.38 * np.exp(-dist2 / (2.0 * (radius * 2.0) ** 2))
        glow = (core + halo) * (peak * env)
        frame[y0:y1, x0:x1] += glow[:, :, None] * color[None, None, :]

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

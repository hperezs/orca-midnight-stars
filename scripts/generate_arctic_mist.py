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

rng = np.random.default_rng(108)

y_grid, x_grid = np.mgrid[0:H, 0:W].astype(np.float32)
nx = x_grid / W
ny = y_grid / H

# Base soft frosted glacier-mist gradient (low-glare porcelain blue)
base_r = 224.0 + 17.0 * (1.0 - ny) ** 1.1 + 7.0 * np.exp(-((nx - 0.68) ** 2 / 0.25 + (ny - 0.28) ** 2 / 0.22))
base_g = 234.0 + 14.0 * (1.0 - ny) ** 1.1 + 6.0 * np.exp(-((nx - 0.68) ** 2 / 0.25 + (ny - 0.28) ** 2 / 0.22))
base_b = 246.0 + 8.0 * (1.0 - ny) ** 1.1 + 3.0 * np.exp(-((nx - 0.68) ** 2 / 0.25 + (ny - 0.28) ** 2 / 0.22))

# Subtle cool frosted-slate atmospheric depth near bottom-left
frost = np.exp(-((nx - 0.20) ** 2 / 0.22 + (ny - 0.78) ** 2 / 0.22))
base_r -= 12.0 * frost
base_g -= 8.0 * frost
base_b -= 3.0 * frost

base_sky = np.stack([base_r, base_g, base_b], axis=-1)

# Ultra-subtle breathing ice-light mist clouds
mist1 = np.exp(-((nx - 0.35) ** 2 / 0.18 + (ny - 0.32) ** 2 / 0.14))
mist2 = np.exp(-((nx - 0.75) ** 2 / 0.20 + (ny - 0.62) ** 2 / 0.16))

# Soft bokeh ice-light orbs (large, very faint, slow drifting)
bokeh_orbs = []
for _ in range(28):
    bx = float(rng.uniform(0, W))
    by = float(rng.uniform(0, H))
    radius = float(rng.uniform(22.0, 56.0))
    # Gentle downward + slight rightward drift over 16s (small displacement, smooth periodic wrap via sin/cos)
    amp_x = float(rng.uniform(10.0, 26.0))
    amp_y = float(rng.uniform(12.0, 28.0))
    phase = float(rng.uniform(0, 2.0 * math.pi))
    shimmer_phase = float(rng.uniform(0, 2.0 * math.pi))
    peak = float(rng.uniform(7.0, 15.0))  # very subtle soft glow
    # Tint: pure soft snow-white or pale ice-cyan
    if rng.random() < 0.65:
        color = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    else:
        color = np.array([0.82, 0.94, 1.0], dtype=np.float32)
    bokeh_orbs.append((bx, by, radius, amp_x, amp_y, phase, shimmer_phase, peak, color))

# Tiny snow-crystal / ice-light glints (crisp pinpoint shimmer, gentle downward sway)
glints = []
for _ in range(65):
    gx = float(rng.uniform(30, W - 30))
    gy = float(rng.uniform(30, H - 30))
    radius = float(rng.uniform(1.0, 2.4))
    sway_x = float(rng.uniform(6.0, 18.0))
    sway_y = float(rng.uniform(8.0, 22.0))
    phase = float(rng.uniform(0, 2.0 * math.pi))
    cycles = 1 if rng.random() < 0.7 else 2
    peak = float(rng.uniform(18.0, 34.0))
    # Soft white or gentle icy blue-slate glint
    if rng.random() < 0.75:
        color = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    else:
        color = np.array([0.72, 0.87, 1.0], dtype=np.float32)
    glints.append((gx, gy, radius, sway_x, sway_y, phase, cycles, peak, color))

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

    # Ultra-subtle breathing ice mist
    b1 = 0.5 + 0.5 * math.sin(angle)
    b2 = 0.5 + 0.5 * math.sin(angle + 2.3)
    frame[:, :, 0] += mist1 * (5.0 * b1) + mist2 * (4.0 * b2)
    frame[:, :, 1] += mist1 * (6.0 * b1) + mist2 * (5.5 * b2)
    frame[:, :, 2] += mist1 * (7.0 * b1) + mist2 * (6.5 * b2)

    # Render soft drifting bokeh orbs
    for bx, by, radius, amp_x, amp_y, phase, shimmer_phase, peak, color in bokeh_orbs:
        cx = bx + amp_x * math.sin(angle + phase)
        cy = by + amp_y * math.cos(angle + phase * 0.7)
        shimmer = 0.65 + 0.35 * (0.5 + 0.5 * math.sin(angle + shimmer_phase))
        pad = int(radius * 2.5) + 2
        x0 = max(0, int(cx) - pad)
        x1 = min(W, int(cx) + pad + 1)
        y0 = max(0, int(cy) - pad)
        y1 = min(H, int(cy) + pad + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dist2 = (xx - cx) ** 2 + (yy - cy) ** 2
        # Soft bokeh disc with gentle feathered edge
        glow = np.exp(-dist2 / (2.0 * (radius * 0.75) ** 2)) * (peak * shimmer)
        frame[y0:y1, x0:x1] += glow[:, :, None] * color[None, None, :]

    # Render tiny shimmering snow/ice glints
    for gx, gy, radius, sway_x, sway_y, phase, cycles, peak, color in glints:
        cx = gx + sway_x * math.sin(angle + phase)
        cy = gy + sway_y * math.sin(angle + phase + 1.4)
        shimmer = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(cycles * angle + phase))
        pad = int(radius * 4.0) + 2
        x0 = max(0, int(cx) - pad)
        x1 = min(W, int(cx) + pad + 1)
        y0 = max(0, int(cy) - pad)
        y1 = min(H, int(cy) + pad + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dist2 = (xx - cx) ** 2 + (yy - cy) ** 2
        core = np.exp(-dist2 / (2.0 * (radius * 0.7) ** 2))
        halo = 0.30 * np.exp(-dist2 / (2.0 * (radius * 2.0) ** 2))
        glow = (core + halo) * (peak * shimmer)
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

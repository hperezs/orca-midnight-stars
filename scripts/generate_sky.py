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

rng = np.random.default_rng(42)

y_grid, x_grid = np.mgrid[0:H, 0:W].astype(np.float32)
nx = x_grid / W
ny = y_grid / H

# Rich midnight navy sky gradient (slightly deeper contrast so it reads clearly behind translucent UI)
base_r = 5.0 + 9.0 * (1.0 - ny) ** 1.25 + 6.0 * np.exp(-((nx - 0.72) ** 2 / 0.22 + (ny - 0.25) ** 2 / 0.18))
base_g = 11.0 + 18.0 * (1.0 - ny) ** 1.15 + 14.0 * np.exp(-((nx - 0.72) ** 2 / 0.22 + (ny - 0.25) ** 2 / 0.18))
base_b = 24.0 + 36.0 * (1.0 - ny) ** 1.05 + 28.0 * np.exp(-((nx - 0.72) ** 2 / 0.22 + (ny - 0.25) ** 2 / 0.18))

# Secondary deep ocean-teal celestial glow
haze2 = np.exp(-((nx - 0.20) ** 2 / 0.18 + (ny - 0.74) ** 2 / 0.20))
base_r += 3.0 * haze2
base_g += 12.0 * haze2
base_b += 24.0 * haze2

base_sky = np.stack([base_r, base_g, base_b], axis=-1)

# Precompute star patch helper
def make_star_patch(sx, sy, radius, peak, color):
    pad = int(math.ceil(radius * 5.2)) + 2
    x0 = max(0, int(sx) - pad)
    x1 = min(W, int(sx) + pad + 1)
    y0 = max(0, int(sy) - pad)
    y1 = min(H, int(sy) + pad + 1)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dist2 = (xx - sx) ** 2 + (yy - sy) ** 2
    core = np.exp(-dist2 / (2.0 * (radius * 0.65) ** 2))
    halo = 0.34 * np.exp(-dist2 / (2.0 * (radius * 2.2) ** 2))
    patch = (core + halo) * peak
    return (x0, x1, y0, y1, patch[:, :, None] * color[None, None, :])

def pick_star_color():
    c_roll = rng.random()
    if c_roll < 0.50:
        return np.array([0.85, 0.93, 1.0], dtype=np.float32)   # crisp cool-white
    elif c_roll < 0.86:
        return np.array([0.56, 0.80, 1.0], dtype=np.float32)   # luminous ice-blue
    else:
        return np.array([1.0, 0.88, 0.72], dtype=np.float32)   # subtle warm starlight

# 1. Steady anchor stars (~90) with noticeable, calm breathing (0.30..1.0)
steady_stars = []
for _ in range(90):
    sx = float(rng.uniform(20, W - 20))
    sy = float(rng.uniform(20, H - 20))
    tier = rng.random()
    if tier < 0.65:
        radius, peak = float(rng.uniform(0.8, 1.25)), float(rng.uniform(100, 165))
    elif tier < 0.92:
        radius, peak = float(rng.uniform(1.3, 1.9)), float(rng.uniform(165, 225))
    else:
        radius, peak = float(rng.uniform(2.0, 2.7)), float(rng.uniform(215, 255))
    cycles = int(rng.choice([2, 3, 4]))  # 6s..12s gentle breathe
    phase = float(rng.uniform(0, 2.0 * math.pi))
    low = float(rng.uniform(0.22, 0.45))
    steady_stars.append((*make_star_patch(sx, sy, radius, peak, pick_star_color()), cycles, phase, low))

# 2. Ephemeral spawning/fading stars (~115) that smoothly fade 0 -> peak -> 0 at staggered times & places
spawning_stars = []
for _ in range(115):
    sx = float(rng.uniform(20, W - 20))
    sy = float(rng.uniform(20, H - 20))
    radius = float(rng.uniform(1.1, 2.4))
    peak = float(rng.uniform(155, 250))
    t_start = float(rng.uniform(0.0, 1.0))          # normalized start time in [0, 1)
    life = float(rng.uniform(0.18, 0.34))           # 4.3s to 8.2s fade-in + fade-out
    spawning_stars.append((*make_star_patch(sx, sy, radius, peak, pick_star_color()), t_start, life))

# 3. Three gentle, slow distant shooting stars spaced across the 24s loop
meteors = [
    # (t_start, life, x0, y0, dx, dy, color)
    (0.14, 0.065, 980.0, 110.0, -240.0, 95.0, np.array([0.82, 0.92, 1.0], dtype=np.float32)),
    (0.51, 0.070, 420.0, 85.0, -210.0, 105.0, np.array([0.70, 0.88, 1.0], dtype=np.float32)),
    (0.83, 0.060, 1120.0, 240.0, -220.0, 80.0, np.array([1.0, 0.92, 0.80], dtype=np.float32)),
]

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

    # Gently drifting & breathing nebula glows (visible contrast through translucent UI)
    cx1 = 0.64 + 0.04 * math.sin(angle)
    cy1 = 0.30 + 0.03 * math.cos(angle)
    neb1 = np.exp(-((nx - cx1) ** 2 / 0.14 + (ny - cy1) ** 2 / 0.10))
    b1 = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(angle))

    cx2 = 0.28 + 0.04 * math.cos(angle + 1.2)
    cy2 = 0.58 + 0.03 * math.sin(angle + 1.2)
    neb2 = np.exp(-((nx - cx2) ** 2 / 0.16 + (ny - cy2) ** 2 / 0.12))
    b2 = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(angle + 2.4))

    frame[:, :, 0] += neb1 * (5.0 * b1) + neb2 * (3.0 * b2)
    frame[:, :, 1] += neb1 * (13.0 * b1) + neb2 * (10.0 * b2)
    frame[:, :, 2] += neb1 * (26.0 * b1) + neb2 * (21.0 * b2)

    # Steady breathing stars
    for x0, x1, y0, y1, patch_rgb, cycles, phase, low in steady_stars:
        twinkle = low + (1.0 - low) * (0.5 + 0.5 * math.sin(cycles * angle + phase))
        frame[y0:y1, x0:x1] += patch_rgb * twinkle

    # Spawning/fading stars (0 -> 1 -> 0 smooth raised sine bell, seamless modulo 1.0)
    for x0, x1, y0, y1, patch_rgb, t_start, life in spawning_stars:
        dt = (t_norm - t_start) % 1.0
        if dt < life:
            u = dt / life  # 0..1
            env = math.sin(math.pi * u) ** 2
            frame[y0:y1, x0:x1] += patch_rgb * env

    # Delicate slow shooting stars
    for t_start, life, mx0, my0, dx, dy, mcol in meteors:
        dt = (t_norm - t_start) % 1.0
        if dt < life:
            u = dt / life
            env = math.sin(math.pi * u)  # fade in & out smoothly
            hx = mx0 + dx * u
            hy = my0 + dy * u
            # Draw soft fading trail of 24 segments behind head
            for k in range(24):
                frac = k / 24.0
                px = hx - dx * 0.18 * frac
                py = hy - dy * 0.18 * frac
                strength = env * ((1.0 - frac) ** 2.2) * 185.0
                if strength < 1.0:
                    continue
                rad = 1.6 * (1.0 - 0.55 * frac)
                pad = 5
                x0 = max(0, int(px) - pad)
                x1 = min(W, int(px) + pad + 1)
                y0 = max(0, int(py) - pad)
                y1 = min(H, int(py) + pad + 1)
                if x0 >= x1 or y0 >= y1:
                    continue
                yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
                g = np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / (2.0 * rad ** 2)) * strength
                frame[y0:y1, x0:x1] += g[:, :, None] * mcol[None, None, :]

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

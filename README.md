# Midnight Stars & Arctic Mist for Orca

A calming, high-contrast blue theme duo for [Orca](https://orca.dev):

- **Midnight Stars (Dark):** Smooth deep midnight navy surfaces (`#070d18` / `#09111f` / `#0f1a2d`), crisp ice-blue accents (`#5aa9ff`), warm-accent syntax highlighting, matching terminal palette, and an ultra-subtle looping night sky (`assets/midnight-stars.mp4`).
- **Arctic Mist (Light):** Soft, low-glare porcelain-blue surfaces (`#e6eef8` / `#f0f5fb` / `#f7fafe`), deep navy ink text (`#10203a`), crisp cobalt/teal & warm amber/coral syntax highlighting, matching light terminal palette, and ultra-subtle shimmering ice-light bokeh drift (`assets/arctic-mist.mp4`).

## Install in Orca

1. Open **Settings → Plugins** and install from Git URL:
   ```
   https://github.com/hperezs/orca-midnight-stars.git
   ```
   Or via CLI:
   ```bash
   orca plugin install https://github.com/hperezs/orca-midnight-stars.git
   ```
2. Under **Settings → Appearance → Interface**:
   - **Dark theme:** select **Midnight Stars**
   - **Light theme:** select **Arctic Mist**
   - Set **Background Opacity** below `1` (recommended: `0.15`–`0.3`) so the subtle animated backdrops show through.
3. *(Optional)* Under **Settings → Appearance → Terminal → Terminal Themes**, select **Midnight Stars** or **Arctic Mist**.

## Updating

After pushing changes, run:
```bash
orca plugin update hperezs.midnight-stars
```
or click **Update** in **Settings → Plugins**.

## Regenerating the Wallpapers

Requires Python (`pillow`, `numpy`) and `ffmpeg`:
```bash
python scripts/generate_sky.py
python scripts/generate_arctic_mist.py
```

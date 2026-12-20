# Midnight Stars for Orca

A calming, high-contrast **Deep Midnight Navy** theme for [Orca](https://orca.dev), featuring:
- Smooth ink-navy surfaces (`#070d18` / `#09111f` / `#0f1a2d`) with crisp ice-blue accents (`#5aa9ff`) and high-contrast text (`#e8f0fc`)
- Crisp blue/cyan syntax highlighting with warm amber (`#f6b86b`) and coral (`#ff8c7a`) accents for scannability
- Matching ANSI 16 terminal theme
- Ultra-subtle, seamlessly looping 16-second animated night sky wallpaper (`assets/midnight-stars.mp4`) with static fallback (`assets/midnight-stars.png`)

## Install in Orca

1. Open **Settings → Plugins** and install from Git URL:
   ```
   https://github.com/hperezs/orca-midnight-stars.git
   ```
   Or via CLI:
   ```bash
   orca plugin install https://github.com/hperezs/orca-midnight-stars.git
   ```
2. Select **Midnight Stars** under **Settings → Appearance → Interface → Dark theme**.
3. Set **Background Opacity** below `1` (recommended: `0.15`–`0.3`) so the subtle night sky shows through behind chat and terminal panels.
4. *(Optional)* Select **Midnight Stars** under **Settings → Appearance → Terminal → Terminal Themes**.

## Updating

After pushing changes, run:
```bash
orca plugin update hperezs.midnight-stars
```
or click **Update** in **Settings → Plugins**.

## Regenerating the Wallpaper

Requires Python (`pillow`, `numpy`) and `ffmpeg`:
```bash
python scripts/generate_sky.py
```

# Curated 1280x720 TV Banner Generator (`icon-gen/`)

Cloud-rendered 16:9 (`1280x720`, 24-bit opaque RGB PNG) banner pipeline for Android TV / Fire TV launchers. Editing `icon-gen/icons.json` and pushing to `main` automatically builds updated PNGs into `icons/curated/` via GitHub Actions (headless Chromium / Playwright)—zero local image dependencies required.

* **Output URL:** `https://raw.githubusercontent.com/cgio/tv-assets/main/icons/curated/<name>.png`
* **Preview sheets:** `icons/curated/_preview_sheet.png` and `icons/curated/_preview_guides.png`

---

## Visual Hierarchy & Modes

* **Tier 1 (Utilities):** Subordinate optical mass (`icon_height_pct: 36`, `max_width_pct: 28`), MIT-licensed Microsoft Fluent Emoji `Color` SVGs on flat solid dark backgrounds, named by icon + color (e.g. `folder_orange.png`, `shield_slate.png`, `play_orange.png`).
* **Tier 2 (Media & Support Brands):** Primary visual mass normalized to ~50-56% width (`icon_shadow: false` to prevent dark-background banding), preserving authentic logos/wordmarks.
* **Auto-Fit Ink Trimming:** `build.py` measures painted non-transparent pixels before screenshotting so padded SVGs/PNGs center and scale optically without manual margin math.

**Modes in `icons.json`:**
* `icon_only` — single icon centered on solid dark background.
* `icon_with_label` — `[source]` icon + `[label]` text with web or local `.woff2`/`.ttf`/`.otf` font.
* `brand_passthrough` — single official logo/wordmark scaled into the optical envelope.
* `brand_lockup` — two official brand assets (`source` + `wordmark`) paired horizontally.

**Supported `source` URI prefixes:**
* `fluent:<Name>` — fetches from `microsoft/fluentui-emoji` using `defaults.fluent_style` (`Color` SVG or `3D` PNG).
* `fluent-color:<Name>` / `fluent-3d:<Name>` / `fluent-flat:<Name>` — per-card Fluent style override.
* `dashboard:<slug>` — fetches SVG/PNG from `homarr-labs/dashboard-icons`.
* `iconify:<pack>/<name>` — fetches SVG from Iconify API.
* `local:<relative-path>` — loads local asset from `icon-gen/assets/`.
* `https://...` — fetches direct SVG/PNG URL at build time.

---

## Lightweight Live-CD Sparse Clone

Skips the `wallpapers/` and legacy icon folders (~125 KiB download):

    git clone --depth 1 --filter=blob:none --no-checkout https://github.com/cgio/tv-assets.git /tmp/tv-assets
    cd /tmp/tv-assets
    git sparse-checkout init --no-cone
    git sparse-checkout set '/.gitignore' '/.github/' '/icon-gen/' '/icons/curated/'
    git checkout main
    git config user.name "cgio"
    git config user.email "cgio@users.noreply.github.com"
    git config credential.helper 'cache --timeout=3600'

---

## Adding / Updating Icons

1. Edit `icon-gen/icons.json` (drop any local brand PNG/SVG into `icon-gen/assets/brands/` or `icons/`).
2. Preflight every source URL locally (no Playwright needed):

    python3 icon-gen/build.py --check-sources

3. Commit, rebase onto the latest CI bot commit, and push:

    git add icon-gen/
    git commit -m "feat(icon-gen): update curated icons"
    git pull --rebase
    git push

4. Check cloud build status (~45 seconds):

    curl -s "https://api.github.com/repos/cgio/tv-assets/actions/runs?per_page=1" \
      | python3 -c "import sys,json; r=json.load(sys.stdin)['workflow_runs'][0]; print(r['name'], '|', r['status'], '|', r['conclusion'])"

*(To force-rebuild every PNG ignoring the SHA-256 hash cache, run **Actions -> Build Curated TV Icons -> Run workflow -> force_rebuild: true** on GitHub.)*

---

## Root ChillHub Bulk Apply (`apply_chillhub.py`)

Assumes a single target device is already connected over USB or Wi-Fi ADB (pass `-s <serial-or-ip:port>` if multiple devices are connected). Merges overrides for installed apps only and flushes all three ChillHub caches (`files/app-icons`, `cache/app-icons`, `cache/coil3_disk_cache`):

    # Preview matched packages without changing anything:
    python3 icon-gen/apply_chillhub.py --dry-run

    # Apply curated icons (single connected ADB device):
    python3 icon-gen/apply_chillhub.py

    # Target a specific device and include an extra one-off mapping:
    python3 icon-gen/apply_chillhub.py -s <device-serial-or-ip> --extra com.example.app=gear_charcoal.png

    # Roll back to the automatic pre-run backup (/tmp/chillio-defaults.xml.bak):
    python3 icon-gen/apply_chillhub.py --rollback

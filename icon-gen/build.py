#!/usr/bin/env python3
"""
Cloud-first 1280x720 Android TV banner generator for cgio/tv-assets.
Supports icon_only, icon_with_label, brand_passthrough, and brand_lockup modes.
"""

import argparse
import base64
import hashlib
import html
import json
import math
import mimetypes
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEN_DIR = ROOT / "icon-gen"
ASSETS_DIR = GEN_DIR / "assets"
CONFIG_PATH = GEN_DIR / "icons.json"
TEMPLATE_PATH = GEN_DIR / "template.html"
OUT_DIR = ROOT / "icons" / "curated"
MANIFEST_PATH = OUT_DIR / ".build-manifest.json"
CACHE_DIR = Path(os.environ.get("ICON_GEN_CACHE", "/tmp/icon-gen-cache"))

RENDER_VERSION = "3"
FLUENT_BASE = "https://raw.githubusercontent.com/microsoft/fluentui-emoji/main/assets"
USER_AGENT = "cgio-tv-assets-builder/1.0 (+https://github.com/cgio/tv-assets)"
DEFAULT_TEXT_SHADOW = "0px 10px 36px rgba(255, 255, 255, 0.45), 0px 0px 16px rgba(255, 255, 255, 0.22)"

AUTO_CENTER_JS = """
([axisX, axisY]) => {
  const imgs = Array.from(document.querySelectorAll('.stage img'));
  const results = [];
  for (const img of imgs) {
    if (!img.complete || img.naturalWidth === 0) continue;
    const boxW = img.offsetWidth;
    const boxH = img.offsetHeight;
    if (boxW < 1 || boxH < 1) continue;

    const nw = img.naturalWidth || boxW;
    const nh = img.naturalHeight || boxH;
    const fit = Math.min(boxW / nw, boxH / nh);
    const rw = Math.max(1, Math.round(nw * fit));
    const rh = Math.max(1, Math.round(nh * fit));

    const canvas = document.createElement('canvas');
    canvas.width = rw;
    canvas.height = rh;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(img, 0, 0, rw, rh);

    const data = ctx.getImageData(0, 0, rw, rh).data;
    let minX = rw, minY = rh, maxX = -1, maxY = -1;
    for (let y = 0; y < rh; y++) {
      for (let x = 0; x < rw; x++) {
        if (data[(y * rw + x) * 4 + 3] > 8) {
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
          if (y < minY) minY = y;
          if (y > maxY) maxY = y;
        }
      }
    }
    if (maxX < minX || maxY < minY) continue;

    const dx = axisX ? ((rw / 2) - ((minX + maxX + 1) / 2)) : 0;
    const dy = axisY ? ((rh / 2) - ((minY + maxY + 1) / 2)) : 0;
    img.style.transform = `translate(${dx.toFixed(2)}px, ${dy.toFixed(2)}px)`;
    results.push({ dx: Number(dx.toFixed(1)), dy: Number(dy.toFixed(1)) });
  }
  return results;
}
"""


def fetch_url(url: str) -> bytes:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()
    cache_file = CACHE_DIR / key
    if cache_file.exists():
        return cache_file.read_bytes()

    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    cache_file.write_bytes(data)
    return data


def is_valid_image(data: bytes, mime: str) -> bool:
    if mime == "image/svg+xml":
        return b"<svg" in data[:2048].lower()
    if mime == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    return len(data) > 0


def fluent_url_candidates(name: str, style: str) -> list[tuple[str, str]]:
    style_norm = {"color": "Color", "3d": "3D", "flat": "Flat"}[style.lower()]
    ext = "png" if style_norm == "3D" else "svg"
    mime = "image/png" if ext == "png" else "image/svg+xml"
    snake = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    kebab = snake.replace("_", "-")
    fname = f"{snake}_{style_norm.lower()}.{ext}"

    folder_names = list(dict.fromkeys([name.strip(), name.strip().capitalize()]))
    candidates: list[tuple[str, str]] = []
    for raw_folder in folder_names:
        folder = urllib.parse.quote(raw_folder)
        candidates.append((f"{FLUENT_BASE}/{folder}/{style_norm}/{fname}", mime))
        candidates.append((f"{FLUENT_BASE}/{folder}/Default/{style_norm}/{fname}", mime))

    if style_norm == "Color":
        candidates.append((f"https://api.iconify.design/fluent-emoji/{kebab}.svg", "image/svg+xml"))
    elif style_norm == "Flat":
        candidates.append((f"https://api.iconify.design/fluent-emoji-flat/{kebab}.svg", "image/svg+xml"))

    return candidates


def resolve_source(source: str, default_fluent_style: str) -> tuple[bytes, str]:
    if source.startswith(("fluent:", "fluent-color:", "fluent-3d:", "fluent-flat:")):
        prefix, name = source.split(":", 1)
        style = default_fluent_style if prefix == "fluent" else prefix.split("-", 1)[1]
        last_err = None
        for url, mime in fluent_url_candidates(name, style):
            try:
                data = fetch_url(url)
                if not is_valid_image(data, mime):
                    raise ValueError(f"Invalid {mime} payload from {url}")
                return data, mime
            except Exception as err:
                last_err = err
        raise RuntimeError(f"Failed to fetch Fluent emoji '{name}' ({style}): {last_err}")

    if source.startswith("dashboard:"):
        slug = source.split(":", 1)[1].strip().lstrip("/")
        for ext, mime in (("svg", "image/svg+xml"), ("png", "image/png")):
            url = f"https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/{ext}/{slug}.{ext}"
            try:
                data = fetch_url(url)
                if is_valid_image(data, mime):
                    return data, mime
            except Exception:
                pass
        raise RuntimeError(f"Dashboard icon not found: {slug}")

    if source.startswith("iconify:"):
        slug = source.split(":", 1)[1].strip().lstrip("/")
        url = f"https://api.iconify.design/{slug}.svg"
        data = fetch_url(url)
        if not is_valid_image(data, "image/svg+xml"):
            raise RuntimeError(f"Iconify icon not found: {slug}")
        return data, "image/svg+xml"

    if source.startswith("local:"):
        rel = source.split(":", 1)[1].lstrip("/")
        path = ASSETS_DIR / rel
        if not path.exists():
            raise FileNotFoundError(f"Local asset not found: {path}")
        mime, _ = mimetypes.guess_type(path.name)
        return path.read_bytes(), (mime or "application/octet-stream")

    if source.startswith(("https://", "http://")):
        data = fetch_url(source)
        mime, _ = mimetypes.guess_type(urllib.parse.urlparse(source).path)
        if b"<svg" in data[:2048].lower():
            mime = "image/svg+xml"
        elif data.startswith(b"\x89PNG\r\n\x1a\n"):
            mime = "image/png"
        return data, (mime or "image/png")

    raise ValueError(f"Unsupported source URI: {source}")


def resolve_font(font_spec: str) -> tuple[bytes, str]:
    if font_spec.startswith("local:"):
        rel = font_spec.split(":", 1)[1].lstrip("/")
        path = ASSETS_DIR / rel
        data = path.read_bytes()
        ext = path.suffix.lower().lstrip(".")
    elif font_spec.startswith(("https://", "http://")):
        data = fetch_url(font_spec)
        ext = Path(urllib.parse.urlparse(font_spec).path).suffix.lower().lstrip(".")
    else:
        raise ValueError(f"Unsupported font spec: {font_spec}")

    fmt_map = {"woff2": "woff2", "woff": "woff", "ttf": "truetype", "otf": "opentype"}
    return data, fmt_map.get(ext, "truetype")


def resolve_color(color_value: str, palette: dict[str, str]) -> str:
    return palette.get(color_value, color_value)


def to_data_uri(data: bytes, mime: str) -> str:
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:{mime};base64,{b64}"


def format_css_length(val) -> str:
    if isinstance(val, (int, float)):
        return f"{val}px"
    return str(val)


def build_html(template: str, entry: dict, defaults: dict, palette: dict,
               src_bytes: bytes, src_mime: str,
               wordmark_bytes: bytes | None, wordmark_mime: str | None,
               font_bytes: bytes | None, font_fmt: str | None) -> str:
    width = int(entry.get("width", defaults.get("width", 1280)))
    height = int(entry.get("height", defaults.get("height", 720)))
    mode = entry.get("mode", "icon_only")
    bg_color = resolve_color(entry["bg"], palette)
    bg_style = entry.get("bg_style", defaults.get("bg_style", "solid"))
    layout = entry.get("layout", "horizontal")
    scale = float(entry.get("scale", 1.0))
    offset_x = int(entry.get("offset_x", 0))
    offset_y = int(entry.get("offset_y", 0))
    max_width_pct = float(entry.get("max_width_pct", defaults.get("max_width_pct", 78)))

    if mode == "icon_with_label":
        icon_pct = float(entry.get("label_icon_height_pct", defaults.get("label_icon_height_pct", 30)))
    elif mode == "brand_lockup":
        icon_pct = float(entry.get("icon_height_pct", 26))
    else:
        icon_pct = float(entry.get("icon_height_pct", defaults.get("icon_height_pct", 52)))

    wordmark_pct = float(entry.get("wordmark_height_pct", 21))
    icon_px = round(height * (icon_pct / 100.0))
    wordmark_px = round(height * (wordmark_pct / 100.0))
    max_icon_w = round(width * (max_width_pct / 100.0))
    gap = int(entry.get("gap", defaults.get("label_gap", 40)))

    use_shadow = entry.get("icon_shadow", defaults.get("icon_shadow", True))
    filters = []
    if use_shadow:
        filters.append("drop-shadow(0px 14px 26px rgba(0, 0, 0, 0.42))")
    if entry.get("brightness"):
        filters.append(f"brightness({entry['brightness']})")
    if entry.get("invert"):
        filters.append("invert(1)")
    icon_filter_css = f"filter: {' '.join(filters)};" if filters else ""

    src_uri = to_data_uri(src_bytes, src_mime)

    font_face_css = ""
    if font_bytes and font_fmt:
        mime_font = f"font/{font_fmt}" if font_fmt in ("woff2", "woff") else "application/octet-stream"
        font_uri = to_data_uri(font_bytes, mime_font)
        font_face_css = (
            f"@font-face {{ font-family: 'CardFont'; src: url('{font_uri}') format('{font_fmt}'); "
            f"font-weight: {entry.get('font_weight', defaults.get('font_weight', 800))}; "
            f"font-style: {entry.get('font_style', defaults.get('font_style', 'italic'))}; }}"
        )

    if mode == "icon_with_label":
        label = html.escape(entry.get("label", ""))
        content = (
            f'<img class="icon-img" src="{src_uri}" alt="" />'
            f'<span class="card-title">{label}</span>'
        )
    elif mode == "brand_lockup":
        if not (wordmark_bytes and wordmark_mime):
            raise ValueError(f"brand_lockup entry '{entry['output']}' requires a 'wordmark' source")
        wm_uri = to_data_uri(wordmark_bytes, wordmark_mime)
        content = (
            f'<img class="icon-img" src="{src_uri}" alt="" />'
            f'<img class="wordmark-img" src="{wm_uri}" alt="" />'
        )
    elif mode == "brand_passthrough":
        content = f'<img class="brand-img" src="{src_uri}" alt="" />'
    else:
        content = f'<img class="icon-img" src="{src_uri}" alt="" />'

    ts_opt = entry.get("text_shadow", defaults.get("text_shadow", True))
    if ts_opt is False or ts_opt == "none":
        text_shadow_css = "none"
    elif ts_opt is True:
        text_shadow_css = DEFAULT_TEXT_SHADOW
    else:
        text_shadow_css = str(ts_opt)

    extra_text_css = ""
    if entry.get("mix_blend_mode"):
        extra_text_css = f"mix-blend-mode: {entry['mix_blend_mode']};"

    replacements = {
        "__FONT_FACE__": font_face_css,
        "__WIDTH__": str(width),
        "__HEIGHT__": str(height),
        "__BG_COLOR__": bg_color,
        "__BG_STYLE__": bg_style,
        "__MAX_WIDTH_PCT__": str(max_width_pct),
        "__OFFSET_X__": str(offset_x),
        "__OFFSET_Y__": str(offset_y),
        "__SCALE__": str(scale),
        "__LAYOUT__": layout,
        "__GAP__": str(gap),
        "__ICON_PX__": str(icon_px),
        "__WORDMARK_PX__": str(wordmark_px),
        "__MAX_ICON_W__": str(max_icon_w),
        "__ICON_FILTER__": icon_filter_css,
        "__TEXT_COLOR__": entry.get("text_color", defaults.get("text_color", "#FFFFFF")),
        "__FONT_WEIGHT__": str(entry.get("font_weight", defaults.get("font_weight", 800))),
        "__FONT_STYLE__": str(entry.get("font_style", defaults.get("font_style", "italic"))),
        "__FONT_SIZE__": str(entry.get("label_font_size", defaults.get("label_font_size", 92))),
        "__LETTER_SPACING__": format_css_length(entry.get("letter_spacing", defaults.get("letter_spacing", -3))),
        "__TEXT_TRANSFORM__": str(entry.get("text_transform", defaults.get("text_transform", "uppercase"))),
        "__TEXT_OPACITY__": str(entry.get("text_opacity", defaults.get("text_opacity", 0.92))),
        "__TEXT_SHADOW__": text_shadow_css,
        "__EXTRA_TEXT_CSS__": extra_text_css,
        "__CONTENT__": content,
    }

    rendered = template
    for token, val in replacements.items():
        rendered = rendered.replace(token, val)
    return rendered


def generate_contact_sheets(outputs: list[str]) -> None:
    from PIL import Image, ImageDraw

    if not outputs:
        return

    cols = 3
    tile_w, tile_h = 426, 240
    pad = 24
    label_h = 30
    rows = math.ceil(len(outputs) / cols)
    sheet_w = cols * tile_w + (cols + 1) * pad
    sheet_h = rows * (tile_h + label_h) + (rows + 1) * pad

    for guides in (False, True):
        sheet = Image.new("RGB", (sheet_w, sheet_h), (14, 15, 18))
        draw = ImageDraw.Draw(sheet)

        for idx, name in enumerate(outputs):
            png_path = OUT_DIR / f"{name}.png"
            if not png_path.exists():
                continue
            r, c = divmod(idx, cols)
            x = pad + c * (tile_w + pad)
            y = pad + r * (tile_h + label_h + pad)

            with Image.open(png_path) as im:
                thumb = im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x, y))

            draw.rectangle([x, y, x + tile_w - 1, y + tile_h - 1], outline=(60, 64, 72), width=1)

            if guides:
                sz_w = int(tile_w * 0.78)
                sz_h = int(tile_h * 0.55)
                sx0 = x + (tile_w - sz_w) // 2
                sy0 = y + (tile_h - sz_h) // 2
                draw.rectangle([sx0, sy0, sx0 + sz_w, sy0 + sz_h], outline=(0, 230, 255), width=1)
                cx, cy = x + tile_w // 2, y + tile_h // 2
                draw.line([(cx, y), (cx, y + tile_h)], fill=(255, 80, 120), width=1)
                draw.line([(x, cy), (x + tile_w, cy)], fill=(255, 80, 120), width=1)

            draw.text((x + 4, y + tile_h + 7), f"{name}.png", fill=(215, 220, 230))

        target = OUT_DIR / ("_preview_guides.png" if guides else "_preview_sheet.png")
        sheet.save(target, format="PNG", optimize=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Rebuild all icons ignoring manifest hashes")
    parser.add_argument("--check-sources", action="store_true", help="Verify all icon and font sources without rendering")
    args = parser.parse_args()

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    defaults = config.get("defaults", {})
    palette = config.get("palette", {})
    entries = config.get("icons", [])

    font_cache: dict[str, tuple[bytes, str]] = {}

    if args.check_sources:
        for entry in entries:
            data, mime = resolve_source(entry["source"], defaults.get("fluent_style", "Color"))
            print(f"[ok] {entry['output']:22} <- {entry['source']} ({mime}, {len(data)} bytes)")
            if entry.get("mode") == "brand_lockup":
                wdata, wmime = resolve_source(entry["wordmark"], defaults.get("fluent_style", "Color"))
                print(f"[ok] {entry['output'] + ' (wordmark)':22} <- {entry['wordmark']} ({wmime}, {len(wdata)} bytes)")
            if entry.get("mode") == "icon_with_label":
                font_spec = entry.get("font", defaults["font"])
                if font_spec not in font_cache:
                    font_cache[font_spec] = resolve_font(font_spec)
                    print(f"[ok] font                   <- {font_spec} ({len(font_cache[font_spec][0])} bytes)")
        return 0

    from PIL import Image
    from playwright.sync_api import sync_playwright

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    old_manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) if MANIFEST_PATH.exists() else {}
    new_manifest: dict[str, str] = {}

    to_render: list[tuple[str, str, int, int, bool, str, str]] = []
    all_outputs: list[str] = []

    for entry in entries:
        name = entry["output"]
        mode = entry.get("mode", "icon_only")
        layout = entry.get("layout", "horizontal")
        auto_center = bool(entry.get("auto_center", defaults.get("auto_center", True)))
        all_outputs.append(name)

        src_bytes, src_mime = resolve_source(entry["source"], defaults.get("fluent_style", "Color"))
        wordmark_bytes, wordmark_mime = None, None
        if mode == "brand_lockup":
            wordmark_bytes, wordmark_mime = resolve_source(entry["wordmark"], defaults.get("fluent_style", "Color"))

        font_bytes, font_fmt = None, None
        if mode == "icon_with_label":
            font_spec = entry.get("font", defaults["font"])
            if font_spec not in font_cache:
                font_cache[font_spec] = resolve_font(font_spec)
            font_bytes, font_fmt = font_cache[font_spec]

        html_doc = build_html(
            template, entry, defaults, palette,
            src_bytes, src_mime, wordmark_bytes, wordmark_mime, font_bytes, font_fmt,
        )
        hash_input = f"v={RENDER_VERSION}|ac={auto_center}|{html_doc}"
        digest = hashlib.sha256(hash_input.encode("utf-8")).hexdigest()
        new_manifest[name] = digest

        out_path = OUT_DIR / f"{name}.png"
        if args.force or old_manifest.get(name) != digest or not out_path.exists():
            w = int(entry.get("width", defaults.get("width", 1280)))
            h = int(entry.get("height", defaults.get("height", 720)))
            to_render.append((name, html_doc, w, h, auto_center, mode, layout))
        else:
            print(f"[skip] {name}.png (unchanged)")

    if to_render:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(device_scale_factor=1)
            for name, html_doc, w, h, auto_center, mode, layout in to_render:
                page.set_viewport_size({"width": w, "height": h})
                page.set_content(html_doc, wait_until="load")
                page.evaluate("() => document.fonts.ready")
                shift_note = ""
                if auto_center:
                    multi = mode in ("icon_with_label", "brand_lockup")
                    axis_x = not (multi and layout == "horizontal")
                    axis_y = not (multi and layout == "stacked")
                    shifts = page.evaluate(AUTO_CENTER_JS, [axis_x, axis_y])
                    if shifts:
                        shift_note = f" [auto-center {shifts}]"
                raw_path = OUT_DIR / f".{name}.tmp.png"
                final_path = OUT_DIR / f"{name}.png"
                page.screenshot(path=str(raw_path), type="png", omit_background=False)
                with Image.open(raw_path) as im:
                    im.convert("RGB").save(final_path, format="PNG", optimize=True)
                raw_path.unlink(missing_ok=True)
                print(f"[built] {name}.png ({final_path.stat().st_size // 1024} KB){shift_note}")
            browser.close()

    MANIFEST_PATH.write_text(json.dumps(new_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    if to_render or args.force or not (OUT_DIR / "_preview_sheet.png").exists():
        generate_contact_sheets(all_outputs)
        print("[built] _preview_sheet.png & _preview_guides.png")

    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Device-aware ChillHub icon override applier for cgio/tv-assets.
Merges icons/curated/*.png URLs for installed apps into chillio-defaults.xml
and flushes all three ChillHub icon cache locations.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape, unescape

XML_PATH = "/data/data/app.lumoslabs.chillhub/shared_prefs/chillio-defaults.xml"
BASE_URL = "https://raw.githubusercontent.com/cgio/tv-assets/main/icons/curated"
BACKUP_PATH = Path("/tmp/chillio-defaults.xml.bak")

CATALOG = {
    "ar.tvplayer.tv":                "tivimate.png",
    "com.nuvio.tv":                  "nuvio.png",
    "io.github.viren070.aiostreams": "aiostreams.png",
    "com.stremio.one":               "stremio.png",
    "com.s0und.s0undtv":             "twitch.png",
    "org.smarttube.stable":          "video_red.png",
    "io.gh.reisxd.tizentube.cobalt": "video_blue.png",
    "com.mixplorer.beta":            "folder_orange.png",
    "fr.vroot.vfiles":               "folder_green.png",
    "com.phlox.tvwebbrowser.gecko":  "globe_blue.png",
    "com.windscribe.vpn":            "shield_green.png",
    "com.tailscale.ipn":             "tailscale.png",
    "com.EdS.LeanKeyboardF":         "keyboard_slate.png",
    "com.brouken.player":            "play_teal.png",
}

CACHE_WIPE_CMD = (
    "su -c 'rm -rf "
    "/data/data/app.lumoslabs.chillhub/files/app-icons/* "
    "/data/data/app.lumoslabs.chillhub/cache/app-icons/* "
    "/data/data/app.lumoslabs.chillhub/cache/coil3_disk_cache/*'"
)


def adb_sh(adb_base: list[str], cmd: str, stdin: str | None = None) -> str:
    res = subprocess.run(
        adb_base + ["shell", cmd],
        input=stdin,
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout


def relaunch(adb_base: list[str]) -> None:
    adb_sh(
        adb_base,
        "monkey -p app.lumoslabs.chillhub -c android.intent.category.LEANBACK_LAUNCHER 1 >/dev/null 2>&1 "
        "|| am start -a android.intent.action.MAIN -c android.intent.category.HOME",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply curated icons to ChillHub over root ADB.")
    parser.add_argument("-s", "--serial", help="ADB device serial or ip:port (optional if only one device is connected)")
    parser.add_argument("--dry-run", action="store_true", help="Show matched apps without modifying device")
    parser.add_argument("--rollback", action="store_true", help="Restore chillio-defaults.xml from backup")
    parser.add_argument("--extra", action="append", default=[], metavar="PKG=FILE.png",
                        help="Add or override a single mapping (repeatable, e.g. --extra com.foo.bar=gear_charcoal.png)")
    args = parser.parse_args()

    adb_base = ["adb"] + (["-s", args.serial] if args.serial else [])

    if args.rollback:
        if not BACKUP_PATH.exists():
            print(f"No backup found at {BACKUP_PATH}", file=sys.stderr)
            return 1
        adb_sh(adb_base, "am force-stop app.lumoslabs.chillhub")
        adb_sh(adb_base, f"su -c 'cat > {XML_PATH}'", stdin=BACKUP_PATH.read_text(encoding="utf-8"))
        adb_sh(adb_base, CACHE_WIPE_CMD)
        relaunch(adb_base)
        print(f"Restored ChillHub prefs from {BACKUP_PATH}")
        return 0

    catalog = dict(CATALOG)
    for pair in args.extra:
        if "=" not in pair:
            print(f"Invalid --extra format (expected PKG=FILE.png): {pair}", file=sys.stderr)
            return 1
        pkg, fname = pair.split("=", 1)
        catalog[pkg.strip()] = fname.strip()

    installed = {
        line.strip().split("package:", 1)[1]
        for line in adb_sh(adb_base, "pm list packages").splitlines()
        if line.startswith("package:")
    }
    matched = {
        pkg: (fname if fname.startswith("http") else f"{BASE_URL}/{fname}")
        for pkg, fname in catalog.items()
        if pkg in installed
    }

    print(f"Matched {len(matched)} installed apps:")
    for pkg, url in sorted(matched.items()):
        print(f"  {pkg:34} -> {url.rsplit('/', 1)[1]}")

    if args.dry_run or not matched:
        return 0

    adb_sh(adb_base, "am force-stop app.lumoslabs.chillhub")
    xml = adb_sh(adb_base, f"su -c 'cat {XML_PATH}'")
    BACKUP_PATH.write_text(xml, encoding="utf-8")

    tag_re = re.compile(
        r'(<string name="com\.chillio\.defaults\.launcher_icon_overrides">)(.*?)(</string>)',
        re.S,
    )
    m = tag_re.search(xml)
    merged = {}
    if m:
        try:
            merged = json.loads(unescape(m.group(2), {"&quot;": '"'}))
        except Exception:
            merged = {}
    merged.update(matched)

    raw_json = json.dumps(merged, separators=(",", ":")).replace("/", r"\/")
    xml_val = escape(raw_json, {'"': "&quot;"})
    if m:
        new_xml = tag_re.sub(lambda g: g.group(1) + xml_val + g.group(3), xml, count=1)
    else:
        new_xml = xml.replace(
            "</map>",
            f'    <string name="com.chillio.defaults.launcher_icon_overrides">{xml_val}</string>\n</map>',
            1,
        )

    adb_sh(adb_base, f"su -c 'cat > {XML_PATH}'", stdin=new_xml)
    adb_sh(adb_base, CACHE_WIPE_CMD)
    relaunch(adb_base)
    print(f"Applied {len(matched)} icons and flushed caches (backup: {BACKUP_PATH})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

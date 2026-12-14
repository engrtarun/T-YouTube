#!/usr/bin/env python3
"""Apply the T YouTube setup overlay to an APKEditor-decoded 21.35.448 tree.

Usage: python3 scripts/apply-tyt-v2-editor.py <decoded-dir> <microg-assets-dir>

Expected input tree (APKEditor 1.4.9):

    java -jar APKEditor.jar d -t xml -dex -keep-res-path -i base.apk -o work

That keeps every original resource file byte-for-byte (Morphe's resources are
obfuscated and aapt2 cannot relink them) and gives us a readable manifest.

This script adds:

  * Manifest: setup activity, install-result receiver, crash-log provider,
    install/battery permissions, the microG package query, and every launcher
    alias retargeted to the setup screen.
  * Assets: the two official MicroG-RE -noicon APKs, byte-for-byte.

The settings row from v2.0 is intentionally not added here: the base's
resource files are raw and must not be re-encoded. The setup screen stays
reachable on first run through the launcher alias.
"""

from __future__ import annotations

import hashlib
import pathlib
import re
import shutil
import sys

MANIFEST = pathlib.Path("AndroidManifest.xml")
ASSETS_ROOT = pathlib.Path("root/assets")
DEX_ROOT = pathlib.Path("dex")

SETUP_ACTIVITY = "com.gold.youtube.MicroG.MicroGActivity"
RECEIVER = "com.gold.youtube.MicroG.InstallResultReceiver"
PROVIDER = "com.gold.youtube.MicroG.CrashLogProvider"
AUTHORITY = "com.gold.android.youtube.tytcrash"
MICROG_PACKAGE = "app.revanced.android.gms"

REPO = pathlib.Path(__file__).resolve().parent.parent
LICENSE_SOURCE = REPO / "licenses" / "microg-RE.txt"

MICROG_VERSION = "7.6.1"
MICROG_VERSION_CODE = 255070337
MICROG_CERT_SHA256 = (
    "0b6c9515afb195fac59601696ba0a7907a0b217ccf720b43148427ccf64343e7"
)

ASSETS = {
    "microg-7.6.1-noicon-arm64-v8a.apk": (
        46258163,
        "4487ec4d5c1a0d37c1690b22c9fa20ffb154a33bf359832190d25515dc129703",
    ),
    "microg-7.6.1-noicon-armeabi-v7a.apk": (
        44050433,
        "9bcfe4df692fd57cdd1a7aa441fd1ac2394e71dbdd22ad7adad61d27b0526d5b",
    ),
}

NEW_ACTIVITY = (
    '  <activity android:configChanges="keyboardHidden|orientation|screenSize|'
    'screenLayout|smallestScreenSize|uiMode|density" '
    'android:enableOnBackInvokedCallback="false" android:exported="true" '
    'android:launchMode="singleTop" '
    'android:name="com.gold.youtube.MicroG.MicroGActivity" '
    'android:theme="@android:style/Theme.Material.NoActionBar" />\n'
)
NEW_RECEIVER = (
    '  <receiver android:exported="false" '
    'android:name="com.gold.youtube.MicroG.InstallResultReceiver" />\n'
)
NEW_PROVIDER = (
    '  <provider android:authorities="com.gold.android.youtube.tytcrash" '
    'android:exported="false" '
    'android:name="com.gold.youtube.MicroG.CrashLogProvider" />\n'
)
NEW_PERMISSIONS = (
    '  <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />\n'
    '  <uses-permission android:name="android.permission.REQUEST_DELETE_PACKAGES" />\n'
    '  <uses-permission android:name="android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" />\n'
)

ALIAS_RE = re.compile(r"<activity-alias\b[^>]*?(?:/>|>.*?</activity-alias>)", re.S)
TARGET_RE = re.compile(r'android:targetActivity="([^"]+)"')


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def patch_manifest(root: pathlib.Path) -> None:
    path = root / MANIFEST
    text = path.read_text(encoding="utf-8")

    if SETUP_ACTIVITY in text:
        print("OK: manifest already patched")
        return

    if "REQUEST_INSTALL_PACKAGES" not in text:
        anchor = re.search(r'[ \t]*<uses-permission[^>]*/>\n', text)
        if not anchor:
            fail("no uses-permission anchor")
        last = list(re.finditer(r'[ \t]*<uses-permission[^>]*/>\n', text))[-1]
        text = text[: last.end()] + NEW_PERMISSIONS + text[last.end():]
        print("OK: install/battery permissions added")

    edits: list[tuple[int, int, str]] = []
    alias_total = 0
    for match in ALIAS_RE.finditer(text):
        block = match.group(0)
        alias_total += 1
        if "android.intent.category.LAUNCHER" not in block:
            continue
        target = TARGET_RE.search(block)
        if not target:
            fail("launcher alias without targetActivity")
        edits.append(
            (
                match.start() + target.start(1),
                match.start() + target.end(1),
                SETUP_ACTIVITY,
            )
        )
    if not edits:
        fail(f"no launcher alias found among {alias_total} aliases")
    for start, end, value in reversed(edits):
        text = text[:start] + value + text[end:]
    print(f"OK: retargeted {len(edits)} launcher aliases to the setup screen")

    if "</application>" not in text:
        fail("no </application>")
    text = text.replace(
        "</application>",
        NEW_ACTIVITY + NEW_RECEIVER + NEW_PROVIDER + "</application>",
        1,
    )

    if MICROG_PACKAGE not in text:
        if "<queries>" in text:
            text = text.replace(
                "<queries>",
                f'<queries>\n    <package android:name="{MICROG_PACKAGE}" />',
                1,
            )
        else:
            text = text.replace(
                "</manifest>",
                f'  <queries>\n    <package android:name="{MICROG_PACKAGE}" />\n'
                f"  </queries>\n</manifest>",
                1,
            )
        print("OK: microG package query added")

    path.write_text(text, encoding="utf-8")
    print("OK: manifest patched")


def copy_assets(root: pathlib.Path, assets_dir: pathlib.Path) -> None:
    if not (root / ASSETS_ROOT).is_dir():
        fail(f"missing {ASSETS_ROOT}")
    target_dir = root / ASSETS_ROOT / "microg"
    target_dir.mkdir(parents=True, exist_ok=True)
    for name, (expected_size, expected_sha) in ASSETS.items():
        source = assets_dir / name
        if not source.is_file():
            fail(f"bundled asset missing: {source}")
        size = source.stat().st_size
        sha = sha256_file(source)
        if size != expected_size or sha != expected_sha:
            fail(f"{name}: size={size} sha256={sha}")
        shutil.copyfile(source, target_dir / name)
        print(f"OK: bundled {name} ({size} bytes)")

    info = [
        f"package={MICROG_PACKAGE}",
        f"versionName={MICROG_VERSION}",
        f"versionCode={MICROG_VERSION_CODE}",
        f"signerSha256={MICROG_CERT_SHA256}",
        "variants=" + ",".join(ASSETS),
        "",
    ]
    (target_dir / "BUILD-INFO.txt").write_text("\n".join(info), encoding="utf-8")

    licenses = root / ASSETS_ROOT / "licenses"
    licenses.mkdir(parents=True, exist_ok=True)
    if not LICENSE_SOURCE.is_file():
        fail(f"license text missing: {LICENSE_SOURCE}")
    shutil.copyfile(LICENSE_SOURCE, licenses / "microg-RE.txt")
    print("OK: microG metadata and license written")


def check_tree(root: pathlib.Path) -> None:
    for rel in (ASSETS_ROOT, DEX_ROOT, pathlib.Path("resources")):
        if not (root / rel).is_dir():
            fail(f"missing {rel}; decode with APKEditor -t xml -dex -keep-res-path")
    if not list((root / DEX_ROOT).glob("classes*.dex")):
        fail("no dex files in the decoded tree")


def post_conditions(root: pathlib.Path) -> None:
    manifest = (root / MANIFEST).read_text(encoding="utf-8")
    targets = TARGET_RE.findall(manifest)
    checks = [
        ("setup activity declared", f'android:name="{SETUP_ACTIVITY}"' in manifest),
        ("install receiver declared", RECEIVER in manifest),
        ("crash provider declared", PROVIDER in manifest),
        ("install permission declared",
         "android.permission.REQUEST_INSTALL_PACKAGES" in manifest),
        ("battery permission declared",
         "android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" in manifest),
        ("microG package query", MICROG_PACKAGE in manifest),
        ("setup is a launcher target", SETUP_ACTIVITY in targets),
    ]
    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(("OK: " if ok else "FAIL: ") + label)
    if failed:
        raise SystemExit(1)


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__, file=sys.stderr)
        raise SystemExit(2)
    root = pathlib.Path(sys.argv[1]).resolve()
    assets_dir = pathlib.Path(sys.argv[2]).resolve()
    check_tree(root)
    patch_manifest(root)
    copy_assets(root, assets_dir)
    post_conditions(root)


if __name__ == "__main__":
    main()

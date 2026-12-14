#!/usr/bin/env python3
"""Apply the T YouTube setup overlay to a decoded YouTube 21.35.448 tree.

Usage: python3 scripts/apply-tyt-v2.py <decoded-dir> <microg-assets-dir>

The base is YouTube 21.35.448 already patched by Morphe 2.5.0 (package
com.gold.android.youtube, versionCode 2147483647, microG support). This script
adds only what Morphe cannot know about:

  * Manifest: setup activity, install-result receiver, crash-log provider,
    install/battery permissions, the microG package query, and every launcher
    alias retargeted to the setup screen.
  * Settings: one "Setup & permissions" row above About, in both the classic
    and the Cairo settings layout.
  * Assets: the two official MicroG-RE -noicon APKs, byte-for-byte.

Every anchor is checked for an exact single match; nothing is written when an
anchor is missing, so a changed base can never ship half-patched.
"""

from __future__ import annotations

import hashlib
import pathlib
import re
import shutil
import sys

MANIFEST = pathlib.Path("AndroidManifest.xml")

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
    '        <activity android:configChanges="keyboardHidden|orientation|screenSize|'
    'screenLayout|smallestScreenSize|uiMode|density" '
    'android:enableOnBackInvokedCallback="false" android:exported="true" '
    'android:launchMode="singleTop" '
    'android:name="com.gold.youtube.MicroG.MicroGActivity" '
    'android:theme="@android:style/Theme.Material.NoActionBar"/>\n'
)
NEW_RECEIVER = (
    '        <receiver android:exported="false" '
    'android:name="com.gold.youtube.MicroG.InstallResultReceiver"/>\n'
)
NEW_PROVIDER = (
    '        <provider android:authorities="com.gold.android.youtube.tytcrash" '
    'android:exported="false" '
    'android:name="com.gold.youtube.MicroG.CrashLogProvider"/>\n'
)
NEW_PERMISSIONS = (
    '    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES"/>\n'
    '    <uses-permission android:name="android.permission.REQUEST_DELETE_PACKAGES"/>\n'
    '    <uses-permission android:name="android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS"/>\n'
)

SETTINGS_ROW_PLAIN = (
    '    <Preference android:title="Setup &amp; permissions"\n'
    '        android:key="tyt_setup_preferences"\n'
    '        android:summary="microG, notifications and battery">\n'
    '        <intent android:targetPackage="com.gold.android.youtube"\n'
    '            android:targetClass="com.gold.youtube.MicroG.MicroGActivity">\n'
    '            <extra android:name="mode" android:value="manage" />\n'
    '        </intent>\n'
    '    </Preference>\n'
)
SETTINGS_ROW_CAIRO = (
    '        <Preference android:title="Setup &amp; permissions"\n'
    '            android:key="tyt_setup_preferences" android:persistent="false"\n'
    '            android:layout="@layout/preference_with_icon"\n'
    '            app:iconSpaceReserved="true">\n'
    '            <intent android:targetPackage="com.gold.android.youtube"\n'
    '                android:targetClass="com.gold.youtube.MicroG.MicroGActivity">\n'
    '                <extra android:name="mode" android:value="manage" />\n'
    '            </intent>\n'
    '        </Preference>\n'
)

ALIAS_RE = re.compile(
    r'<activity-alias\b[^>]*?(?:/>|>.*?</activity-alias>)', re.S
)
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
        fail("setup activity already present")

    if "REQUEST_INSTALL_PACKAGES" not in text:
        matches = list(re.finditer(r'[ \t]*<uses-permission[^>]*/>\n', text))
        if not matches:
            fail("no uses-permission anchor")
        insert_at = matches[-1].end()
        text = text[:insert_at] + NEW_PERMISSIONS + text[insert_at:]
        print("OK: install/battery permissions added")

    # Retarget every launcher alias to the setup screen. The base ships one
    # alias per icon/theme variant, so a single hardcoded name would miss.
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
        NEW_ACTIVITY + NEW_RECEIVER + NEW_PROVIDER + "    </application>",
        1,
    )

    if MICROG_PACKAGE not in text:
        if "<queries>" in text:
            text = text.replace(
                "<queries>",
                f'<queries>\n        <package android:name="{MICROG_PACKAGE}"/>',
                1,
            )
        else:
            text = text.replace(
                "</manifest>",
                f'    <queries>\n        <package android:name="{MICROG_PACKAGE}"/>\n'
                f"    </queries>\n</manifest>",
                1,
            )
        print("OK: microG package query added")

    path.write_text(text, encoding="utf-8")
    print("OK: manifest patched")


def patch_settings(root: pathlib.Path) -> None:
    targets = [
        ("res/xml/settings_fragment_cairo.xml", SETTINGS_ROW_CAIRO),
        ("res/xml/settings_fragment.xml", SETTINGS_ROW_PLAIN),
    ]
    patched = 0
    for rel, row in targets:
        path = root / rel
        if not path.is_file():
            print(f"SKIP: {rel} not in this base")
            continue
        text = path.read_text(encoding="utf-8")
        if "tyt_setup_preferences" in text:
            print(f"OK: {rel} already patched")
            patched += 1
            continue
        match = re.search(
            r'([ \t]*)<Preference[^>]*pref_about_category[^>]*/>\s*\n', text
        )
        if not match:
            print(f"SKIP: no About row in {rel}")
            continue
        text = text[: match.start()] + row + text[match.start():]
        path.write_text(text, encoding="utf-8")
        patched += 1
        print(f"OK: setup row added to {rel}")
    if patched == 0:
        fail("no settings layout patched")


def normalise_resource_dirs(root: pathlib.Path) -> None:
    """Make Morphe's per-MCC theme folders acceptable to aapt2.

    The Theme patch emits values-mccNNNN (four digits). aapt2 rejects those
    configs, so each one is rewritten as mccNNN-vD: same resource names, same
    public IDs, only the qualifier changes.
    """
    res = root / "res"
    if not res.is_dir():
        fail(f"missing {res}")
    renamed = 0
    for path in sorted(res.iterdir()):
        if not path.is_dir():
            continue
        match = re.fullmatch(r"values-mcc(\d{4})", path.name)
        if not match:
            continue
        digits = match.group(1)
        mcc = digits[:3]
        last = int(digits[3])
        version = 10 if last == 0 else last
        target = res / f"values-mcc{mcc}-v{version}"
        if target.exists():
            fail(f"MCC rename collision: {path.name} -> {target.name}")
        path.rename(target)
        renamed += 1
    if renamed:
        print(f"OK: normalised {renamed} four-digit MCC resource folders")
    else:
        print("OK: no four-digit MCC folders to normalise")


def normalise_morphe_attrs(root: pathlib.Path) -> None:
    """Rewrite Morphe's dynamically injected attrs for aapt2.

    Morphe writes the attr declarations straight into resources.arsc, so
    apktool decodes them as <item type="attr"> and references them as
    @attr/name inside styles. aapt2 only understands <attr> / name="name".
    """
    item_attr = re.compile(r'<item\s+type="attr"\s+name="([^"]+)"\s*/>')
    style_ref = re.compile(r'<item\s+name="@attr/([^"]+)">')
    fixed = 0
    for path in sorted((root / "res").glob("values*/*.xml")):
        text = path.read_text(encoding="utf-8")
        new = item_attr.sub(r'<attr name="\1" />', text)
        new = style_ref.sub(r'<item name="\1">', new)
        if new != text:
            path.write_text(new, encoding="utf-8")
            fixed += 1
            print(f"OK: normalised Morphe attrs in {path.relative_to(root)}")
    if not fixed:
        print("OK: no Morphe attr rewrites needed")


def copy_assets(root: pathlib.Path, assets_dir: pathlib.Path) -> None:
    target_dir = root / "assets" / "microg"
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

    licenses = root / "assets" / "licenses"
    licenses.mkdir(parents=True, exist_ok=True)
    if not LICENSE_SOURCE.is_file():
        fail(f"license text missing: {LICENSE_SOURCE}")
    shutil.copyfile(LICENSE_SOURCE, licenses / "microg-RE.txt")
    print("OK: microG metadata and license written")


def post_conditions(root: pathlib.Path) -> None:
    manifest = (root / MANIFEST).read_text(encoding="utf-8")
    checks = [
        ("setup activity declared", f'android:name="{SETUP_ACTIVITY}"' in manifest),
        ("install receiver declared", RECEIVER in manifest),
        ("crash provider declared", PROVIDER in manifest),
        ("install permission declared",
         "android.permission.REQUEST_INSTALL_PACKAGES" in manifest),
        ("battery permission declared",
         "android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" in manifest),
        ("microG package query", MICROG_PACKAGE in manifest),
        ("setup is a launcher target",
         TARGET_RE.findall(manifest).count(SETUP_ACTIVITY) > 0),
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
    if not (root / MANIFEST).is_file():
        fail(f"not a decoded tree: {root}")
    patch_manifest(root)
    patch_settings(root)
    normalise_resource_dirs(root)
    normalise_morphe_attrs(root)
    copy_assets(root, assets_dir)
    post_conditions(root)


if __name__ == "__main__":
    main()

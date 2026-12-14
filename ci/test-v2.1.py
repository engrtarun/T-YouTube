#!/usr/bin/env python3
"""Acceptance tests for the T YouTube v2.1 APK (YouTube 21.35.448 base).

Usage:
    python3 ci/test-v2.1.py --apk dist/T-YouTube-V2.1.apk \
        --aapt2 "$ANDROID_HOME/build-tools/34.0.0/aapt2" \
        --apksigner "$ANDROID_HOME/build-tools/34.0.0/apksigner"

The script never builds anything; it reads the signed APK and the compiled
setup dex. Every check is a hard gate for a release.
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile

PACKAGE = "com.gold.android.youtube"
VERSION_CODE = "2147483647"
VERSION_NAME = "21.35.448"
CERT_SHA256 = "a40da80a59d170caa950cf15c18c454d47a39b26989d8b640ecd745ba71bf5dc"
SETUP_ACTIVITY = "com.gold.youtube.MicroG.MicroGActivity"
MICROG_PACKAGE = "app.revanced.android.gms"
DEX_NAME = "classes17.dex"

ASSETS = {
    "assets/microg/microg-7.6.1-noicon-arm64-v8a.apk": (
        46258163,
        "4487ec4d5c1a0d37c1690b22c9fa20ffb154a33bf359832190d25515dc129703",
    ),
    "assets/microg/microg-7.6.1-noicon-armeabi-v7a.apk": (
        44050433,
        "9bcfe4df692fd57cdd1a7aa441fd1ac2394e71dbdd22ad7adad61d27b0526d5b",
    ),
}

failures: list[str] = []
checks = 0


def check(label: str, condition: bool, detail: str = "") -> None:
    global checks
    checks += 1
    if condition:
        print(f"PASS  {label}")
    else:
        failures.append(label + (f" ({detail})" if detail else ""))
        print(f"FAIL  {label}" + (f" ({detail})" if detail else ""))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(cmd: list[str]) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    return result.stdout + result.stderr


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apk", required=True)
    parser.add_argument("--aapt2", default=shutil.which("aapt2"))
    parser.add_argument("--apksigner", default=shutil.which("apksigner"))
    args = parser.parse_args()

    apk = pathlib.Path(args.apk)
    check("apk exists", apk.is_file(), str(apk))
    if not apk.is_file():
        return 1
    if not args.aapt2:
        print("aapt2 not found", file=sys.stderr)
        return 2

    badging = run([args.aapt2, "dump", "badging", str(apk)])
    check("package is com.gold.android.youtube", f"name='{PACKAGE}'" in badging)
    check(f"versionCode is {VERSION_CODE}", f"versionCode='{VERSION_CODE}'" in badging)
    check(f"versionName is {VERSION_NAME}", f"versionName='{VERSION_NAME}'" in badging)
    check("label is T YouTube", "application-label:'T YouTube'" in badging)
    check("minSdk is 29", "sdkVersion:'29'" in badging)
    check("arm64-v8a native code", "arm64-v8a" in badging)
    check("armeabi-v7a native code", "armeabi-v7a" in badging)

    with zipfile.ZipFile(apk) as z:
        names = set(z.namelist())
        dexes = sorted(n for n in names if re.fullmatch(r"classes\d*\.dex", n))
        check("17 dex files (16 base + setup)", len(dexes) == 17, ",".join(dexes))
        check(f"{DEX_NAME} present", DEX_NAME in names)

        setup = z.read(DEX_NAME) if DEX_NAME in names else b""
        check("setup activity class in setup dex",
              b"Lcom/gold/youtube/MicroG/MicroGActivity;" in setup)
        check("setup routes to YouTube MainActivity",
              b"com.google.android.apps.youtube.app.watchwhile.MainActivity" in setup)
        check("account picker present", b"newChooseAccountIntent" in setup)
        check("manage mode present", b"tyt_setup_preferences" in setup or
              b"MODE_MANAGE" in setup or b"manage" in setup)

        for name, (size, sha) in ASSETS.items():
            check(f"{name} present", name in names)
            if name in names:
                data = z.read(name)
                check(f"{name} size {size}", len(data) == size, str(len(data)))
                check(f"{name} sha256", sha256_bytes(data) == sha,
                      sha256_bytes(data))
        check("microG BUILD-INFO present",
              "assets/microg/BUILD-INFO.txt" in names)

    tree = run([args.aapt2, "dump", "xmltree", str(apk),
                "--file", "AndroidManifest.xml"])
    check("setup activity declared",
          f'name(0x01010003)="{SETUP_ACTIVITY}"' in tree)
    targets = re.findall(
        r'targetActivity\(0x01010202\)="([^"]+)"', tree
    )
    check("launcher aliases target setup screen",
          targets.count(SETUP_ACTIVITY) >= 20,
          str(targets.count(SETUP_ACTIVITY)))
    check("install-unknown-apps permission",
          "REQUEST_INSTALL_PACKAGES" in tree)
    check("battery exemption permission",
          "REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" in tree)
    check("crash provider authority",
          "com.gold.android.youtube.tytcrash" in tree)
    check("microG package query", MICROG_PACKAGE in tree)

    settings = run([args.aapt2, "dump", "xmltree", str(apk),
                    "--file", "res/xml/settings_fragment.xml"])
    check("settings row in classic layout", "tyt_setup_preferences" in settings)
    cairo = run([args.aapt2, "dump", "xmltree", str(apk),
                 "--file", "res/xml/settings_fragment_cairo.xml"])
    check("settings row in Cairo layout", "tyt_setup_preferences" in cairo)

    if args.apksigner:
        certs = run([args.apksigner, "verify", "--print-certs", str(apk)])
        check("signed with AOSP testkey", CERT_SHA256 in certs.lower(),
              certs[:200])
    else:
        check("apksigner available", False)

    print()
    print(f"{checks - len(failures)}/{checks} checks passed")
    if failures:
        for item in failures:
            print("FAILED:", item)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

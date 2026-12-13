# T YouTube v2.0 - latest-YouTube track, one-app polish, Google sign-in

Status: **P0 shipped as `test-v2.0-lts-1` (CI build 2026-12-13); Current track not started**
Written: 2026-12-13
Owner: engrtarun / OpenCode
Related: `tasks/plan.md` (v1.2.0), `TEST-CHANGES.md`, `docs/design/one-app-setup.md`

---

## 1. Short version (the decision)

1. **Do not chase the newest YouTube APK blindly.** Our LTS is YouTube
   `21.26.364` (June 27, 2026). The newest public builds on December 13, 2026
   are `21.49.128` stable and `21.50.522` beta. The visible UI changes users
   are complaining about in that gap are **server-side A/B changes**, not APK
   features. Rebuilding on the newest APK would not buy us the UI - and it would
   import the UI everyone hates.
2. **Ship v1.2.1 first:** never forward to YouTube when microG is missing or
   outdated (the black-screen bug), add a **Google account** row, and add a
   **Share diagnostics** row so a user can send state without adb.
3. **Then build a second, opt-in track** on a YouTube version Morphe actually
   supports: `21.35.448` (non-experimental) first, `21.47.483` later. Keep the
   same package, versionCode and testkey so it installs over the LTS.
4. **The real differentiator is control of the new UI**, not a newer version
   number: Morphe already has `Disable layout updates` (older UI), a navigation
   bar patch with a classic Subscriptions button, glass style, button order,
   font patch and glass menus. T YouTube should expose a simple
   **Classic / New UI** switch.
5. **One app stays one app.** microG stays bundled and iconless. The Google
   account step uses Android's own "Add account -> Google" screen, so the user
   never installs a second app.

---

## 2. Where we are

| Item | Value |
|:--|:--|
| Stable | T YouTube **v1.2.0**, 311,639,792 bytes |
| SHA-256 | `7f43429321d918957dede2dad2d96f1b47c68a42c6e2a5cc1315ab2a4eee74f2` |
| YouTube base | **21.26.364**, released June 27, 2026 |
| Base provenance | YT Pro v59 (Morphe patch set), rebranded by this repo |
| Package | `com.gold.android.youtube` |
| versionCode | `2147483647` (max int) |
| Signature | AOSP `testkey` |
| microG | bundled MicroG-RE 7.3.0 `-noicon`, arm64-v8a + armeabi-v7a (v2.0-lts: 7.6.1) |
| Launcher | one alias, retargeted to the setup activity |

The LTS model is deliberate: the same signature, package and version code mean
every new T YouTube build installs over the old one with data intact.

---

## 3. What official YouTube is doing (December 13, 2026)

| Track | Version | Date |
|:--|:--|:--|
| Latest stable upload | **21.49.128** | Dec 11, 2026 |
| Latest beta | **21.50.522-BETA** | Dec 12, 2026 |
| Latest stable with an APK variant | **21.47.483** (arm64 + v7, 320-640 dpi) | Nov 22, 2026 |
| Our base | **21.26.364** | Jun 27, 2026 |

Source: APKMirror YouTube pages, fetched 2026-12-13.

Cross-check (2026-12-13): APKMirror served `21.50.522-BETA` as the current
upload, so the plan's version list is accurate. Morphe `Constants.kt` (raw,
`main`) still lists `21.35.448` as the newest non-experimental target and
`21.47.483` as experimental. MicroG-RE's newest stable is **7.6.1** (Dec 11),
not 7.3.0; `test-v2.0-lts-1` bundles 7.6.1. MicroG-RE's authenticator account
type is `app.revanced`, not `com.google` - the v1.2.1 Google row filtered on
`com.google` only and could show an empty account screen; fixed in v2.0-lts.

### UI / product changes since our base

| Change | Date | Where it lives | What it means for us |
|:--|:--|:--|:--|
| Home redesign: Subscriptions leaves the bottom bar and moves to the top row | Nov 5, 2026 | **Server-side** | Hits our LTS too. We can offer the old layout with `Disable layout updates` / navigation patches. |
| Glassy pill top navigation | Nov 30, 2026 | **Server-side** | Cosmetic; Morphe has glass navigation options. |
| New font, "YouTube Marquee" (replacing YouTube Sans) | Dec 10, 2026 | Server/APK mix | A font patch can keep YouTube Sans or offer a choice. |
| Mute button in the player (test) | Nov 24, 2026 | APK + test | Not worth porting; our player buttons already cover this. |
| Custom app icons (Premium only) | Dec 10, 2026 | APK/server | We can offer our own icon variants for free later. |
| Books page | Dec 10, 2026 | Server | Nothing to do. |
| Ask YouTube AI search on mobile | Oct 13, 2026 | Server | Nothing to do. |
| GIF comments | Oct 14, 2026 | Server | Nothing to do. |
| Custom feeds | Sep 23, 2026 | Server | Nothing to do. |
| Dislike button hidden (test, then explained) | Oct 20-22, 2026 | Server/test | Our Return-YouTube-Dislike patch is the answer. |
| Android Auto support | Dec 4, 2026 | APK/server | Rebasing helps here, but it is niche. |
| 3D video playback | Dec 9, 2026 | Server/APK | Nothing to do for now. |
| Recap 2026 | Dec 1, 2026 | Server | Nothing to do. |

**Conclusion:** roughly 9 of 13 visible changes are server-side. A newer APK
mainly buys compatibility, codec support and bug fixes - not a different UI.
The UI complaints are better solved by patch options on a stable base.

---

## 4. The real gate: Morphe's supported versions

From `MorpheApp/morphe-patches` `youtube/shared/Constants.kt` (main,
fetched 2026-12-13), the supported YouTube targets are:

| Version | Status |
|:--|:--|
| 21.47.483 | experimental |
| 21.46.524 | experimental |
| 21.45.90 | experimental |
| **21.35.448** | **stable target** |
| 21.30.216 | supported |
| 21.28.208 | supported |
| 21.23.492 | supported (last Android 9) |
| 20.26.46 | supported (last Android 8) |

Our `21.26.364` is **no longer a target**. Existing builds still work, but new
patches are not tested against it. The natural upgrade is `21.35.448` (stable
target), then `21.47.483` when Morphe marks it stable.

### Morphe patches that answer the new UI directly

- `Disable layout updates` - "disable server side layout updates and use an
  older UI."
- `Navigation bar` - classic Subscriptions button, glass style and opacity,
  button order, hide buttons, hide labels, narrow buttons, toolbar tabs.
- `Custom font` - keep YouTube Sans or pick another font.
- `Glass menus` - glassy menus/player surfaces.
- `Hide ads`, `SponsorBlock`, `Return YouTube Dislike`, downloads, playback,
  Shorts, seekbar and theme patches - our existing feature set.

So the offer is: **same T YouTube features, plus a Classic/New UI switch**, on
a base that Morphe still supports.

---

## 5. Two tracks

| | **LTS** | **Current** |
|:--|:--|:--|
| YouTube base | 21.26.364 | 21.35.448, later 21.47.483 |
| Purpose | known good, never breaks | newer codecs, Android Auto, bug fixes |
| UI | Classic by default, New optional | Classic by default, New optional |
| Release cadence | fixes only | follows Morphe targets |
| Install over each other | yes (same package/signature/versionCode) | yes |

Both tracks keep the T YouTube package name, versionCode and testkey. Only one
is installed at a time.

**Rollback caveat:** installing LTS over Current is an Android "update" with
the same versionCode, but the newer YouTube may have migrated app data that the
older code cannot read. The README must say: export/backup first, and if the app
crashes after rollback, clear app data (you lose downloads and settings).

---

## 6. What we can offer (feature menu)

| Offer | Official YouTube | Our LTS today | Current track | Effort |
|:--|:--|:--|:--|:--|
| No ads / background play | Premium only | yes (patches) | yes | - |
| In-app downloader + duplicate naming | Premium only | yes | re-port | M |
| SponsorBlock / Return YouTube Dislike | no | yes | re-port | S |
| Shorts brand loop | no | yes | re-port | S |
| Small fullscreen watermark | n/a | yes (issue #2 fixed) | re-port | S |
| microG bundled, one icon | n/a | yes | yes | - |
| Google account sign-in row | built-in Google | **new in v1.2.1** | yes | S |
| Share diagnostics | no | **new in v1.2.1** | yes | S |
| Classic UI switch | no | **proposed** | yes | M |
| Glass / plain nav style | forced rollout | **proposed** | yes | S |
| Font choice | forced "Marquee" | **proposed** | yes | S |
| App icon variants | Premium only | **later** | later | M |
| Android Auto | yes | no | yes after rebase | - |

Priority: **P0** v1.2.1 launch guard + sign-in + diagnostics; **P1** Classic UI
switch on LTS; **P2** 21.35.448 Current track; **P3** 21.47.483 experimental.

---

## 7. One app + Google sign-in

### What already works

microG-RE is bundled inside the APK, verified by size + SHA-256 while
streaming, and installed through Android's `PackageInstaller`. Its launcher
icon is hidden. Nothing else has to be downloaded.

### The black-screen bug (P0)

v1.2.0 forwarded straight to YouTube whenever microG was installed and
enabled, even if it was an **older** build. YouTube then started with an
incompatible GMS and closed to a black screen. v1.2.1 changes the routing:

- auto-open only when `MicroGInstaller.isReady()` (installed, enabled,
  version >= bundled);
- otherwise show the checklist with the **Update** row;
- `Later` never opens YouTube without microG - it closes with a clear toast;
- `openApp()` drops the launcher's `NEW_TASK` flag (we are already in the
  foreground), catches `Throwable` and shows a message instead of a black
  screen.

### Google account row (P0)

The checklist and the success screen get **Sign in with Google (optional)**.
It sends the standard intent:

```
Settings.ACTION_ADD_ACCOUNT
  EXTRA_ACCOUNT_TYPES = ["com.google"]
```

microG registers the Google account authenticator, so Android shows the normal
Google sign-in. No second app, no custom WebView, no password handling in our
code. If the intent is missing, it falls back to the system Settings screen.

### Google Play Services coexistence

Allowed. If the official Play Services is installed, the account picker may
show it too. README: for troubleshooting, disable Play Services; do not block
setup on it.

### Diagnostics (P0)

`Diagnostics -> Share` builds a plain-text report (T YouTube version, Android
version, device, ABI, microG version/enabled/ready/official, last installer
status and message) and opens the share sheet. This is how a user reports a
black screen without adb or USB.

---

## 8. "React" decision

React has **no place in the APK**: the setup screen is framework-only Java
compiled to `classes11.dex` inside a YouTube app. There is no JavaScript
runtime, and adding React Native would add a second runtime, megabytes of
native libraries and a second set of failure modes.

If the docs need React later, rebuild `docs/` with Vite + React as a separate
site. Not part of v2.0. For now the static `docs/index.html` stays, because it
works offline and on GitHub Pages without a build step.

---

## 9. Base acquisition and CI pipeline (Current track)

### One-time acquisition

1. Open the APKMirror page for YouTube `21.35.448`.
2. Pick the **APK universal** variant (Android 10+, nodpi). The page lists a
   `BUNDLE` and an `APK`; Morphe requires an APK (`ApkFileType.APK_REQUIRED`).
3. Verify with `aapt2 dump badging`: package `com.google.android.youtube`,
   versionName `21.35.448`, Google signature.
4. Upload it once to a GitHub release (or a private `base-apks` repo) and pin
   its SHA-256 in the workflow. APKMirror links are not stable enough for CI.

### Patch job (GitHub Actions, not the 8 GB machine)

```
official YouTube 21.35.448 APK
  -> morphe-desktop.jar patch -p patches.mpp  (Java 21, -Xmx6g)
  -> Morphe-patched YouTube APK
  -> sign with AOSP testkey
  -> "base" release (our own repo)
  -> existing T YouTube pipeline: rebrand + setup dex + manifest + watermark
     + Shorts/download fixes
  -> test APK -> device proof -> promote
```

New workflow `build-base.yml`:

- inputs: YouTube version, APK URL, SHA-256, patches MPP URL;
- install Java 21 (Temurin), download Morphe Desktop + patches;
- patch with the curated patch list, fail on any missing patch;
- sign with the existing testkey secrets;
- upload `base-<version>.apk` + `base-<version>.json` (versions, SHA);
- never publish the unpatched Google APK.

Recover the patch list: decode v1.0.1 once in CI and read
`res/xml/youtube_prefs.xml`; every enabled Morphe patch leaves a preference
there. `ci/extract-patch-list.py` turns the XML into a sorted key list. Map
those keys back to patch names, then freeze the list in
`ci/base-patches.txt`.

First run (2026-12-13): **512 keys, all `youtube_*`**, zero `morphe_*` - the
fork renamed the extension to `com.gold.extension`. The inventory is checked in;
the remaining work is mapping the keys to Morphe patch names.

### Package-name problem (must be decided)

YT Pro did us a favour: its base is already renamed to
`com.gold.android.youtube`. A stock Morphe-patched YouTube stays
`com.google.android.youtube`. We cannot ship that as-is next to the official
YouTube app, and the versionCode/signature contract changes.

Options:

| Option | Work | Risk | Verdict |
|:--|:--|:--|:--|
| A. Newer YT Pro base, rebrand | low | depends on a third party | do first if a newer YT Pro exists |
| B. Own the base: rename package after patching | high (manifest, providers, smali, resources, native libs) | high | only with full device testing |
| C. Keep stock package, require removing official YouTube | low | bad UX, data loss | reject |

**Recommendation:** do A while it exists; B is the long-term ownership path.
Do not start B before the LTS is stable and device testing is available.

---

## 10. Phases and estimates

| Phase | Work | Estimate | Gate |
|:--|:--|:--|:--|
| 0 | v1.2.1: launch guard, Google row, diagnostics, docs | 0.5 day | CI test build + device proof |
| 1 | Inventory v1.0.1 patch list from prefs XML | 0.5 day | `ci/base-patches.txt` |
| 2 | Base pipeline + 21.35.448 patched base | 2-3 days | base installs, opens, version reported |
| 3 | Port rebrand/setup/watermark/Shorts/download patches | 2-3 days | all `test-one-app.py` checks green |
| 4 | Classic/New UI switch + font/nav options | 1-2 days | both modes screenshot-proven |
| 5 | Device proof, release notes, promote Current | depends on phone | checklist in `ci/STABLE-README.txt` |
| 6 | 21.47.483 experimental | 1 day + testing | Morphe marks it stable |

Phases 1-4 run in CI; the 8 GB machine only edits files and runs the static
checks.

---

## 11. Risks and mitigations

| Risk | Mitigation |
|:--|:--|
| APKMirror blocks automated download | one manual acquisition, then own release + pinned SHA |
| Morphe fingerprints fail on the chosen version | use a listed target; exact-once patch checks; fail the build |
| Package rename breaks the app in subtle ways | option A first; option B only with device testing |
| Same versionCode across tracks confuses rollback | document backup + clear-data caveat; never change versionCode |
| microG old/foreign build causes black screen | readiness check before auto-open; diagnostics report |
| Google account picker shows Play Services too | README troubleshooting; no blocking |
| New YouTube UI is disliked | Classic UI default via `Disable layout updates`; New optional |
| No device testing from the agent | user checklist + `scripts/device-proof.ps1` + diagnostics share |
| Legal / ToS | keep the existing disclaimer and the Apache-2.0 microG license |

---

## 12. Acceptance criteria

### v1.2.1 (P0)

- [ ] Fresh install with no microG: welcome, install, success, open.
- [ ] Old microG installed: checklist with **Update**, never a black screen.
- [ ] microG current: opens YouTube directly.
- [ ] `Later` with no microG: closes with a toast, no YouTube launch.
- [ ] `Open T YouTube` failure shows a message, not a black screen.
- [ ] Google account row opens the Google sign-in.
- [ ] Diagnostics share produces a readable report.
- [ ] Same package, versionCode, signature; installs over v1.2.0.

### Current track

- [ ] Base reports `21.35.448` in About.
- [ ] Every v1.2.0 feature check still passes (`ci/test-one-app.py`).
- [ ] Classic and New UI both render, switch without a restart.
- [ ] Downloads, Shorts loop, watermark, SponsorBlock, RYD all work.
- [ ] One icon; microG bundled; one installer confirmation.
- [ ] Installs over LTS with data intact (and the rollback caveat is tested).

---

## 13. Open decisions

1. Start the Current track at `21.35.448` (recommended) or jump to
   `21.47.483`?
2. Classic UI as the default, or New UI with Classic as an option?
3. Keep YT Pro as the base supplier, or invest in owning the base
   (package rename)?
4. Do we want free app-icon variants now that YouTube puts them behind
   Premium?
5. Version marker: `v2.0` for LTS or `v2.0-lts` / `v2.0-current`?

---

## 14. Backup plan and abort criteria

**No plan is a guarantee.** The LTS release and the stable APK are never
modified, so the worst case is "the Current track is not promoted" - not a
broken stable app.

### What is actually guaranteed

- Same package, versionCode and testkey => Android installs the new build over
  the old one with data intact. This is an OS rule, not a promise from us.
- The stable `v1.2.0` APK stays published and can be installed again over any
  later build with the same signature.
- Nothing is promoted automatically. A release only becomes stable when we
  push a stable tag, so a bad test build cannot silently replace the stable one.
- CI checks every patch is applied exactly once and verifies the APK signature
  before publishing.

### Decision tree if something fails

| Failure | Immediate fallback | Last resort |
|:--|:--|:--|
| Morphe patch fails on the base | try another listed target: 21.35.448 -> 21.30.216 -> 21.47.483 | stop the Current track; ship UI options on LTS |
| Package rename breaks the app | keep the YT Pro base (option A) | stay on LTS until a newer YT Pro exists |
| Base boots but a core feature regresses | keep it as a prerelease; fix one patch at a time | do not promote |
| Data or login problems after switching | keep the test APK, document backup/restore | roll back to v1.2.0; clear data only as a last step |
| v1.2.1 still black-screens | use Diagnostics -> Share; reinstall microG; disable Play Services temporarily | disable auto-open completely: always show the checklist |
| Google account row fails | it is optional and can be removed | use YouTube's own account screen |
| Promotion workflow fails | the APK is still on the test release; fix and re-run with a new tag | keep the stable release unchanged |
| APKMirror download is blocked | one manual download, then pin it in our own release | stay on the existing base |

### Abort criteria

Stop the Current track (keep LTS) if any of these is true:

- two or more unresolved crashes in the test build;
- any report of lost data, logins or downloads;
- the only way forward is changing the package name or signing key;
- no device proof from a real phone before promotion;
- the patch set needs a YouTube version Morphe does not list.

The LTS is the backup plan: it keeps working while the Current track is
experimental.

---

## 15. Sources

- APKMirror YouTube: https://www.apkmirror.com/apk/google-inc/youtube/
- YouTube 21.26.364 (Jun 27, 2026):
  https://www.apkmirror.com/apk/google-inc/youtube/youtube-21-26-364-release/
- YouTube 21.35.448 (Sep 8, 2026, APK variant):
  https://www.apkmirror.com/apk/google-inc/youtube/youtube-21-35-448-release/
- Morphe compatibility:
  https://github.com/MorpheApp/morphe-patches/blob/main/patches/src/main/kotlin/app/morphe/patches/youtube/shared/Constants.kt
- Morphe Desktop (CLI):
  https://github.com/MorpheApp/morphe-desktop
- MicroG-RE:
  https://github.com/MorpheApp/MicroG-RE
- 9to5Google YouTube coverage (Nov-Dec 2026):
  https://9to5google.com/guides/youtube/
  - redesign without Subscriptions tab:
    https://9to5google.com/2026/11/05/youtube-app-redesign-subscriptions-tab/
  - glassy pill navigation:
    https://9to5google.com/2026/11/30/youtube-on-mobile-adds-glassy-pill-navigation-buttons/
  - new font:
    https://9to5google.com/2026/12/10/youtube-just-made-a-substantial-font-change-on-desktop-and-mobile/
  - mute button test:
    https://9to5google.com/2026/11/24/youtube-tests-mute-button-on-mobile/
- Android Police YouTube tag:
  https://www.androidpolice.com/tag/youtube/

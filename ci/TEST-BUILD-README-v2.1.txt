T YOUTUBE V2.1 - TEST BUILD (YouTube 21.35.448)
================================================

What this build is
------------------
The whole app is rebuilt on the official YouTube 21.35.448 base, patched by
Morphe 2.5.0 (the newest version Morphe supports). That is the point of this
build: the old 21.26.364 base is what made the app look outdated. The setup
screen, the account picker and the bundled microG are unchanged from
v2.0-lts-4.

Package        com.gold.android.youtube
Version name   21.35.448
Version code   2147483647
Signature      AOSP testkey (same as every previous build)
Base           official YouTube 21.35.448 (nodpi, all ABIs)
APK size       305,672,903 bytes
SHA-256        eb0df85e967df63c43c31f23f5b6c6cdbaed0bc9388872dd9cd844b5c6b8f20e
microG         uses the one already on the phone (app.revanced.android.gms);
               bundled 7.6.1 is only installed when the phone has none

Install
-------
1. Download T-YouTube-V2.1.apk on the phone.
2. Tap it and choose Update / Install. Data stays.
3. Open the app.

First-run checklist
-------------------
[ ] App icon opens the T YouTube setup screen, not a black screen / crash.
[ ] microG row says "Ready" with the version already on the phone.
[ ] "Choose Google account" shows the Google account signed in on the phone.
[ ] Continue asks for notifications (one tap) and battery exemption, then
    YouTube opens.
[ ] Open the app a second time: it goes straight to YouTube.
[ ] Account menu in YouTube shows the same email picked in setup.
[ ] New UI is visible (current bottom navigation, player, Shorts, You tab).
[ ] Tapping the icon again opens straight into YouTube (no setup loop).
[ ] Old app state is intact: subscriptions, history, downloads.

Known limits
------------
- The base is 21.35.448 because Morphe 2.5.0 does not patch newer official
  versions. When Morphe supports 21.49+, the same pipeline can rebase again.
- microG is used as-is; this build does not bundle or require a second app.
- The "Settings > Setup & permissions" row from v2.0 is not in this build: the
  new base's resources are kept byte-for-byte, so only the first-run setup
  screen is wired. If microG is disabled later, the icon opens setup again.
- Old crash reports and the About marker text from lts-4 are not part of this
  base; the crash recorder is still active and writes to Download/T-YouTube.

Report back
-----------
If anything fails, say which checklist line and what the screen showed.

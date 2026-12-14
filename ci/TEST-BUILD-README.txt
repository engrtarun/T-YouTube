T YouTube v2.0-lts-4 test build (no extra downloads, phone account, crash recorder)
=================================================================================

Package: com.gold.android.youtube
Base: T YouTube v1.0.1 (YouTube 21.26.364)
Signature: same AOSP testkey as v1.0.1, installs as an in-place update
Min Android: 10 (API 29)
APK size: (filled in by CI)
SHA-256: (filled in by CI)

WHAT IS NEW IN v2.0-lts-4
-------------------------
0) No second app to download (new in v2.0-lts-4)
   Setup accepts the microG already on the phone. 7.2.1 is used as-is; the
   bundled 7.6.1 is never pushed and "Install unknown apps" is not needed when
   microG is present. If microG is missing, the bundled copy is installed from
   inside the APK, with no internet.

1) The Google account already on the phone (new in v2.0-lts-4)
   The account row opens Android's account picker. Pick the account that is
   already signed in - no Gmail address and no password. If there is no
   account, the picker offers "Add account" like the Play Store does.

2) One-tap finish (new in v2.0-lts-4)
   Continue asks for notifications and battery exemption only when they are
   missing, then opens YouTube. Storage needs no permission on Android 10+;
   downloads use the app's own folder.

3) The instant close is fixed (v2.0-lts-3)
   Symptom: tap T YouTube, the screen flashes and the app disappears before
   setup can draw. Cause: the setup screen called
   Window.getInsetsController() before the window had a decor view, so
   PhoneWindow threw NullPointerException inside applyWindow and the process
   died during onCreate. Fix: the content view is set first, applyWindow
   installs the decor and is fully guarded, and any setup failure now shows a
   readable crash screen instead of closing.

4) Crash recorder (v2.0-lts-2)
   If T YouTube ever closes on launch again, the reason is no longer
   invisible. The app reads Android's own exit history (the stack trace the
   system kept for this package), writes it to Download/T-YouTube, and lists
   it under Setup > Crash report > Save. No USB debugging and no adb needed.

WHAT WAS NEW IN v2.0-lts
------------------------
1) Newer bundled microG: MicroG-RE 7.6.1 (was 7.3.0)
   The setup screen still installs microG for you - no separate download, no
   file manager, no second launcher icon. The bundled bytes come from the
   official MorpheApp/MicroG-RE 7.6.1 release, are verified by size + SHA-256
   while streaming, and are installed through Android's PackageInstaller.
   The bundled copy is used only when no microG is installed; an existing
   microG is accepted as-is.

2) No more black screen (the v1.2.1 launch guard)
   The launcher never forwards to YouTube when microG is missing, disabled or
   older than the bundled build. Later closes with a clear message. If opening
   YouTube fails, a message is shown instead of a silent black screen.

3) Sign in with Google (optional)
   Setup and the success screen have a Google account row. It opens Android's
   normal Google sign-in; microG provides the account service. No second app,
   and no password is handled by T YouTube.

4) Share diagnostics
   Setup > Diagnostics > Share sends the T YouTube version, Android version,
   device, ABI, microG state and the last installer message. Use this when
   reporting a crash; USB debugging is not needed.

5) Build marker
   About shows "Play Store Version 21.26.364 (v2.0-lts-4)".

WHAT WAS NEW IN v1.2.0
----------------------
One visible app. Open T YouTube and a short setup screen installs the bundled
official MicroG-RE -noicon APK that is already inside the T YouTube APK. No
separate microG download, no file manager, no second launcher icon. (v1.2.0
shipped microG 7.3.0; this v2.0-lts build ships 7.6.1.)

Two Android packages are still installed. This is an Android rule, not a
choice: a normal app cannot merge another app's services into itself. microG's
launcher icon is hidden, so the phone shows only T YouTube.

1) First-run setup
   Welcome -> Start setup -> microG install -> notifications (optional) ->
   battery (optional) -> done. Every screen has Later, and the flow never
   loops or re-opens a denied system prompt.

2) Bundled microG
   microg-7.6.1-noicon-arm64-v8a.apk for 64-bit phones and
   microg-7.6.1-noicon-armeabi-v7a.apk for 32-bit phones. The app picks by
   Build.SUPPORTED_ABIS, verifies SHA-256 while streaming into Android's
   PackageInstaller, and installs the official bytes unchanged. Android still
   shows its one normal installer confirmation.

3) Settings -> Setup & permissions
   The row sits above About. It reopens the checklist in manage mode after a
   skipped setup or a later microG uninstall.

4) No old browser redirect
   The extension's checkGmsCore() is now a no-op. It used to open
   https://morphe.software/microg when microG was missing, which would fight
   the new setup screen.

5) Issue #2: fullscreen watermark
   Now 11.5sp at 0.55 alpha (was 14sp at 0.8). Still below the scrubber line,
   tied to controls visibility, and absent inline/PiP/Shorts.

6) Build marker
   About now shows "Play Store Version 21.26.364 (v2.0-lts)". The package,
   versionCode (2147483647), versionName and testkey signature are unchanged.

HOW TO INSTALL
--------------
Open the APK on the phone and install it as an update over the existing
T YouTube v1.0.1 / v1.1.0 / v1.2.0 build. Do NOT uninstall the old app first
(you would lose downloads and settings). If Android says "App not installed",
stop and report it - do not uninstall.

If microG was already installed and current, the setup screen is skipped
automatically. If microG 7.3.0 (or another older build) is installed, setup
shows Update; updating keeps the same microG package and signing key.

TEST CHECKLIST
--------------
[ ] Install over v1.2.0 without uninstalling; logins, settings and downloads
    are still there.
[ ] If microG 7.3.0 was already installed: opening T YouTube shows the
    checklist with Update on the microG row, not a black screen.
[ ] Tap Update: Android's installer appears once; after it, the checklist shows
    "microG installed." and Continue is enabled. The Google account is still
    signed in.
[ ] If microG 7.6.1 was already installed: opening T YouTube goes straight to
    the app, with no welcome screen.
[ ] Fresh install (or after uninstalling microG): the welcome screen appears.
[ ] Start setup shows the checklist; microG row says Install.
[ ] Tap Install. Android asks for "Install unknown apps" for T YouTube once.
[ ] Return from that screen: the install continues automatically.
[ ] Android's installer appears once. Tap Install.
[ ] Notifications row: Turn on shows the Android prompt once; denying does not
    loop. The row then offers Open settings.
[ ] Battery row: Allow opens the system exemption screen (or the battery list
    on phones that do not support the direct dialog).
[ ] Continue -> success -> Open T YouTube. Video playback and sign-in work.
[ ] Later path: from the checklist, tap Later. The app opens. Relaunching does
    not show the welcome screen again.
[ ] Settings -> Setup & permissions reopens the checklist in manage mode.
[ ] Simulate a signature mismatch (install a differently-signed microG build):
    the error explains it and offers Uninstall microG.
[ ] Unsupported ABI (x86-only emulator): "This phone isn't supported." appears
    before any install attempt.
[ ] microG icon: the launcher shows only T YouTube. microG settings are
    reachable from T YouTube's existing MicroG row and from Setup & permissions.
[ ] Watermark: show fullscreen controls; T YouTube is faint and small
    (11.5sp / 0.55), below the scrubber. Hide controls: it disappears with them.
[ ] Inline/PiP/Shorts: no watermark.
[ ] Downloads and Shorts loop still work (v1.1.0 regression checks).

KNOWN LIMITS
------------
- Android always shows one installer confirmation. Silent install needs root
  or device-owner provisioning.
- x86-only devices are not supported by the bundled arm microG. Use the
  universal build from the release page.
- Setup strings are English-only in this test build.
- microG remains a separate package; only its icon is hidden.
- Classic/New UI switch and the rebased Current track (YouTube 21.35.448) are
  NOT in this v2.0-lts build. They are the next step, not part of this APK.
- This is still YouTube 21.26.364. New YouTube UI changes that are server-side
  will reach the app regardless of the APK version.

IF SOMETHING FAILS
------------------
Send the phone model, Android version, a screenshot/recording, and the exact
step. Include whether microG was already installed before the test. Setup logs
use the "TytSetup" tag:
  adb logcat -d -s TytSetup:V

ROLLBACK
--------
Install T YouTube v1.2.0 or v1.1.0 over this build - same signature, no data
loss. The hidden microG package can be removed from Android Settings -> Apps.

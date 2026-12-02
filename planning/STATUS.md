# STATUS — 2026-12-03
Branch: fix/android-release-manifest
Task: TASK-82 — Android release manifest: INTERNET permission, launcher name "Smart Survey", guard test
Done: main AndroidManifest.xml asks for INTERNET and is labelled "Smart Survey"; test/android_manifest_test.dart guards both;
  the API.md known limit is removed. Release APK build failed: Gradle could not resolve the AGP plugin 8.11.1.
Changes: 2 modified, 1 new, 0 deleted — frontend/android/app/src/main/AndroidManifest.xml, frontend/test/android_manifest_test.dart, planning/API.md
Tests: android_manifest_test.dart 2 passed; flutter test 324 passed (baseline 322); flutter analyze clean; full suites run in CI
Check: OK (System check identified no issues)
Committed: yes (start 26dad47; fix commit on this branch)
Open questions: release APK not built (Gradle cannot download com.android.application 8.11.1; network or Gradle cache)
Next: review and merge the TASK-82 PR into develop; retry `flutter build apk --release` when Gradle can reach Google Maven

import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

// TASK-82: the release build uses only the main manifest, so the permission must be there.
void main() {
  final manifest =
      File('android/app/src/main/AndroidManifest.xml').readAsStringSync();

  test('the release manifest asks for the INTERNET permission', () {
    expect(
      manifest,
      contains('<uses-permission android:name="android.permission.INTERNET"/>'),
    );
  });

  test('the launcher shows the app name', () {
    expect(manifest, contains('android:label="Smart Survey"'));
  });
}

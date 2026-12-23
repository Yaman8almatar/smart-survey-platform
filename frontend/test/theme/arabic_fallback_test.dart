import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smart_survey_app/theme/app_theme.dart';

void main() {
  // TASK-90: every family is bundled and declared in pubspec.yaml; Arabic glyphs come from
  // IBMPlexSansArabic, never from gstatic.
  testWidgets(
    'display styles use ReadexPro, reading styles IBMPlexSans with the Arabic fallback',
    (tester) async {
      final display = <String, TextStyle>{
        'display': SsType.display,
        'title': SsType.title,
        'stat': SsType.stat,
        'ring': SsType.ring,
      };
      final reading = <String, TextStyle>{
        'heading': SsType.heading,
        'body': SsType.body,
        'label': SsType.label,
        'caption': SsType.caption,
      };

      for (final entry in display.entries) {
        expect(entry.value.fontFamily, 'ReadexPro', reason: entry.key);
      }
      for (final entry in reading.entries) {
        expect(entry.value.fontFamily, 'IBMPlexSans', reason: entry.key);
        expect(entry.value.fontFamilyFallback, [
          'IBMPlexSansArabic',
        ], reason: entry.key);
      }
    },
  );
}

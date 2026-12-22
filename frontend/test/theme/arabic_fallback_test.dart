import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:smart_survey_app/theme/app_theme.dart';

void main() {
  // TASK-90: Arabic glyphs come from the bundled IBMPlexSansArabic family, never from gstatic.
  testWidgets(
    'the four reading styles keep their fallback and add the bundled Arabic family',
    (tester) async {
      final styles = <String, TextStyle>{
        'heading': SsType.heading,
        'body': SsType.body,
        'label': SsType.label,
        'caption': SsType.caption,
      };

      // The entry google_fonts sets itself must stay first.
      final googleFontsFallback = GoogleFonts.ibmPlexSans().fontFamilyFallback!;

      for (final entry in styles.entries) {
        expect(entry.value.fontFamilyFallback, [
          ...googleFontsFallback,
          'IBMPlexSansArabic',
        ], reason: entry.key);
      }
    },
  );
}

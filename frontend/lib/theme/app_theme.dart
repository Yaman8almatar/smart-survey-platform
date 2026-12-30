import 'package:animations/animations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'tokens.dart';

/// M1: every pushed screen slides on one horizontal shared axis; under
/// reduced motion the screen appears as it is.
class SsPageTransitionsBuilder extends PageTransitionsBuilder {
  const SsPageTransitionsBuilder();

  static const PageTransitionsBuilder _sharedAxis =
      SharedAxisPageTransitionsBuilder(
        transitionType: SharedAxisTransitionType.horizontal,
      );

  @override
  Duration get transitionDuration => SsMotion.standard;

  @override
  Widget buildTransitions<T>(
    PageRoute<T> route,
    BuildContext context,
    Animation<double> animation,
    Animation<double> secondaryAnimation,
    Widget child,
  ) {
    if (MediaQuery.maybeDisableAnimationsOf(context) ?? false) return child;
    return _sharedAxis.buildTransitions<T>(
      route,
      context,
      animation,
      secondaryAnimation,
      child,
    );
  }
}

/// Smart Survey type scale: Readex Pro for display text, IBM Plex Sans for reading text.
///
/// TASK-90: every family is declared under `flutter: fonts:` in pubspec.yaml, so the web engine
/// loads it before main() runs and the app needs no network for its text.
abstract final class SsType {
  static const String displayFamily = 'ReadexPro';
  static const String readingFamily = 'IBMPlexSans';

  /// Arabic glyphs come from this bundled family, never from the network.
  static const String arabicFallback = 'IBMPlexSansArabic';

  static TextStyle get display => const TextStyle(
    fontFamily: displayFamily,
    fontSize: 32,
    height: 38 / 32,
    fontWeight: FontWeight.w600,
  );

  static TextStyle get title => const TextStyle(
    fontFamily: displayFamily,
    fontSize: 22,
    height: 28 / 22,
    fontWeight: FontWeight.w600,
  );

  static TextStyle get stat => const TextStyle(
    fontFamily: displayFamily,
    fontSize: 28,
    height: 32 / 28,
    fontWeight: FontWeight.w600,
  );

  /// The number inside a signal ring; tabular figures keep the width steady while it counts.
  static TextStyle get ring => const TextStyle(
    fontFamily: displayFamily,
    fontSize: 20,
    height: 24 / 20,
    fontWeight: FontWeight.w600,
    fontFeatures: [FontFeature.tabularFigures()],
  );

  static TextStyle get heading => const TextStyle(
    fontFamily: readingFamily,
    fontFamilyFallback: [arabicFallback],
    fontSize: 17,
    height: 24 / 17,
    fontWeight: FontWeight.w600,
  );

  static TextStyle get body => const TextStyle(
    fontFamily: readingFamily,
    fontFamilyFallback: [arabicFallback],
    fontSize: 15,
    height: 22 / 15,
    fontWeight: FontWeight.w400,
  );

  static TextStyle get label => const TextStyle(
    fontFamily: readingFamily,
    fontFamilyFallback: [arabicFallback],
    fontSize: 13,
    height: 18 / 13,
    fontWeight: FontWeight.w500,
  );

  static TextStyle get caption => const TextStyle(
    fontFamily: readingFamily,
    fontFamilyFallback: [arabicFallback],
    fontSize: 12,
    height: 16 / 12,
    fontWeight: FontWeight.w400,
  );
}

/// Builds the app ThemeData from the Smart Survey design tokens.
abstract final class AppTheme {
  static ThemeData light() {
    const colorScheme = ColorScheme(
      brightness: Brightness.light,
      primary: SsColors.brand,
      onPrimary: SsColors.surfaceRaised,
      secondary: SsColors.accent,
      onSecondary: SsColors.ink,
      // Selected chips and segments use brand tint, never saffron.
      secondaryContainer: SsColors.brandTint,
      onSecondaryContainer: SsColors.ink,
      error: SsColors.danger,
      onError: SsColors.surfaceRaised,
      surface: SsColors.surfaceRaised,
      onSurface: SsColors.ink,
      onSurfaceVariant: SsColors.inkMuted,
      outline: SsColors.lineStrong,
      outlineVariant: SsColors.line,
    );

    final textTheme = TextTheme(
      displaySmall: SsType.display,
      headlineMedium: SsType.stat,
      titleLarge: SsType.title,
      titleMedium: SsType.heading,
      bodyLarge: SsType.body,
      bodyMedium: SsType.body,
      bodySmall: SsType.caption,
      labelLarge: SsType.label,
      labelMedium: SsType.label,
    ).apply(bodyColor: SsColors.ink, displayColor: SsColors.ink);

    final mediumShape = RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(SsRadius.md),
    );
    final smallRadius = BorderRadius.circular(SsRadius.sm);
    final smallShape = RoundedRectangleBorder(borderRadius: smallRadius);
    const buttonMinimumSize = Size(64, 48);

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: SsColors.surface,
      textTheme: textTheme,
      pageTransitionsTheme: PageTransitionsTheme(
        builders: {
          for (final platform in TargetPlatform.values)
            platform: const SsPageTransitionsBuilder(),
        },
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: SsColors.brandDeep,
        foregroundColor: SsColors.surfaceRaised,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        scrolledUnderElevation: 0,
        systemOverlayStyle: SystemUiOverlayStyle.light,
        titleTextStyle: SsType.title.copyWith(color: SsColors.surfaceRaised),
      ),
      cardTheme: CardThemeData(
        color: SsColors.surfaceRaised,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: mediumShape.copyWith(
          side: const BorderSide(color: SsColors.line),
        ),
      ),
      chipTheme: ChipThemeData(
        shape: smallShape,
        side: WidgetStateBorderSide.resolveWith(
          (states) => BorderSide(
            color: states.contains(WidgetState.selected)
                ? SsColors.brand
                : SsColors.lineStrong,
          ),
        ),
        selectedColor: SsColors.brandTint,
        checkmarkColor: SsColors.brand,
        labelStyle: SsType.label.copyWith(color: SsColors.ink),
        iconTheme: const IconThemeData(size: 16, color: SsColors.inkMuted),
      ),
      segmentedButtonTheme: SegmentedButtonThemeData(
        style:
            SegmentedButton.styleFrom(
              shape: const StadiumBorder(),
              selectedBackgroundColor: SsColors.brandTint,
              selectedForegroundColor: SsColors.ink,
              textStyle: textTheme.labelLarge,
            ).copyWith(
              side: WidgetStateProperty.resolveWith(
                (states) => BorderSide(
                  color: states.contains(WidgetState.selected)
                      ? SsColors.brand
                      : SsColors.lineStrong,
                ),
              ),
            ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          shape: mediumShape,
          minimumSize: buttonMinimumSize,
          textStyle: textTheme.labelLarge,
          padding: const EdgeInsets.symmetric(
            horizontal: SsSpace.s6,
            vertical: SsSpace.s2,
          ),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(shape: mediumShape),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          shape: mediumShape,
          minimumSize: buttonMinimumSize,
          side: const BorderSide(color: SsColors.lineStrong),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(shape: mediumShape),
      ),
      inputDecorationTheme: InputDecorationTheme(
        border: OutlineInputBorder(borderRadius: smallRadius),
        enabledBorder: OutlineInputBorder(
          borderRadius: smallRadius,
          borderSide: const BorderSide(color: SsColors.lineStrong),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: smallRadius,
          borderSide: const BorderSide(color: SsColors.brand, width: 2),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: smallRadius,
          borderSide: const BorderSide(color: SsColors.danger),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: smallRadius,
          borderSide: const BorderSide(color: SsColors.danger, width: 2),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: SsColors.surfaceRaised,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        indicatorColor: SsColors.brandTint,
        labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,
        labelTextStyle: WidgetStateProperty.resolveWith(
          (states) => SsType.label.copyWith(
            color: states.contains(WidgetState.selected)
                ? SsColors.ink
                : SsColors.inkMuted,
          ),
        ),
        iconTheme: WidgetStateProperty.resolveWith(
          (states) => IconThemeData(
            color: states.contains(WidgetState.selected)
                ? SsColors.brand
                : SsColors.inkMuted,
          ),
        ),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: SsColors.ink,
        contentTextStyle: SsType.body.copyWith(color: SsColors.surfaceRaised),
        shape: smallShape,
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: SsColors.surfaceRaised,
        surfaceTintColor: Colors.transparent,
        titleTextStyle: SsType.title.copyWith(color: SsColors.ink),
        contentTextStyle: SsType.body.copyWith(color: SsColors.inkMuted),
        shape: mediumShape,
      ),
    );
  }
}

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:smart_survey_app/features/answer/survey_sent_screen.dart';
import 'package:smart_survey_app/features/answer/survey_start_screen.dart';
import 'package:smart_survey_app/features/auth/auth_models.dart';
import 'package:smart_survey_app/features/surveys/eligible_surveys_screen.dart';
import 'package:smart_survey_app/theme/app_theme.dart';

import '../support/test_api.dart';

const AppUser sara = AppUser(
  id: 7,
  email: 'sara@example.com',
  name: 'Sara',
  role: 'RESPONDENT',
);

const Map<String, Object> demoSurvey = {
  'id': 1,
  'title': 'Campus Services Survey',
  'description': 'How do you rate campus services?',
  'question_count': 5,
  'expected_minutes': 2,
  'published_on': '2026-11-18',
};

/// The list screen; [reduceMotion] reaches every pushed route too.
Future<void> pumpList(
  WidgetTester tester,
  TestApi test, {
  bool reduceMotion = false,
}) async {
  await tester.pumpWidget(
    MaterialApp(
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(context).copyWith(disableAnimations: reduceMotion),
        child: child!,
      ),
      home: EligibleSurveysScreen(
        authRepository: test.auth,
        surveysRepository: test.surveys,
        profileRepository: test.profile,
        answerRepository: test.answers,
        user: sara,
      ),
    ),
  );
}

void main() {
  testWidgets('(a) reduced motion: a tapped card opens its start screen at '
      'once', (tester) async {
    final detail = Completer<http.Response>();
    final test = TestApi(
      (request) => request.url.path.endsWith('surveys/eligible/')
          ? Future.value(jsonResponse([demoSurvey]))
          : detail.future,
    );
    await pumpList(tester, test, reduceMotion: true);
    await tester.pumpAndSettle();

    await tester.tap(find.text('Campus Services Survey'));
    await tester.pump();

    expect(find.byType(SurveyStartScreen), findsOneWidget);
    final route = ModalRoute.of(tester.element(find.byType(SurveyStartScreen)));
    expect(route!.animation!.isCompleted, isTrue);

    // Ends the start screen requests so no timer outlives the test.
    detail.complete(errorResponse(500, 'internal_error', 'Server error.'));
    await tester.pumpAndSettle();
  });

  testWidgets('(b) the list shows its skeleton while loading, then the list', (
    tester,
  ) async {
    final gate = Completer<http.Response>();
    final test = TestApi((request) => gate.future);
    await pumpList(tester, test);

    expect(find.byKey(const Key('surveys-skeleton')), findsOneWidget);
    expect(find.text('Campus Services Survey'), findsNothing);

    gate.complete(jsonResponse([demoSurvey]));
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('surveys-skeleton')), findsNothing);
    expect(find.text('Campus Services Survey'), findsOneWidget);
  });

  testWidgets('(c) the sent moment plays once and ends', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: SurveySentScreen(
          title: 'Campus Services Survey',
          answered: 5,
          total: 5,
          submittedAt: DateTime(2026, 12, 14, 17, 42),
        ),
      ),
    );

    // pumpAndSettle fails if any animation keeps going.
    await tester.pumpAndSettle();

    final check = tester.widget<ScaleTransition>(
      find
          .ancestor(
            of: find.byIcon(Icons.check),
            matching: find.byType(ScaleTransition),
          )
          .first,
    );
    expect(check.scale.value, 1);
    expect(tester.binding.hasScheduledFrame, isFalse);
  });

  testWidgets('(d) reduced motion: the page transition returns the child', (
    tester,
  ) async {
    final builders = AppTheme.light().pageTransitionsTheme.builders;
    for (final platform in TargetPlatform.values) {
      expect(builders[platform], isA<SsPageTransitionsBuilder>());
    }

    const child = SizedBox();
    final route = MaterialPageRoute<void>(builder: (_) => child);
    Widget? reduced;
    Widget? animated;
    await tester.pumpWidget(
      Builder(
        builder: (context) {
          animated = builders[TargetPlatform.android]!.buildTransitions<void>(
            route,
            context,
            kAlwaysCompleteAnimation,
            kAlwaysDismissedAnimation,
            child,
          );
          return MediaQuery(
            data: const MediaQueryData(disableAnimations: true),
            child: Builder(
              builder: (context) {
                reduced = builders[TargetPlatform.android]!
                    .buildTransitions<void>(
                      route,
                      context,
                      kAlwaysCompleteAnimation,
                      kAlwaysDismissedAnimation,
                      child,
                    );
                return const SizedBox();
              },
            ),
          );
        },
      ),
    );

    expect(reduced, same(child));
    expect(animated, isNot(same(child)));
  });
}

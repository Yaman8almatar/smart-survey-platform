import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:smart_survey_app/core/api/api_config.dart';
import 'package:smart_survey_app/features/answer/survey_start_screen.dart';
import 'package:smart_survey_app/features/auth/auth_models.dart';
import 'package:smart_survey_app/features/auth/login_screen.dart';
import 'package:smart_survey_app/features/surveys/eligible_surveys_screen.dart';
import 'package:smart_survey_app/theme/app_theme.dart';

import '../../support/test_api.dart';

const AppUser sara = AppUser(
  id: 7,
  email: 'sara@example.com',
  name: 'Sara',
  role: 'RESPONDENT',
);

/// 1 Dec 2026, late evening on the phone.
DateTime phoneNow() => DateTime(2026, 12, 1, 22, 15);

Map<String, Object> listSurvey(int id, String title, {String? closesOn}) => {
  'id': id,
  'title': title,
  'description': '',
  'question_count': 2,
  'expected_minutes': 1,
  'published_on': '2026-11-01',
  'closes_on': ?closesOn,
};

const Map<String, Object> ratingSurvey = {
  'id': 1,
  'title': 'Transport in Homs?',
  'description': 'Tell us about buses.',
  'questions': [
    {
      'id': 13,
      'text': 'How clean are the vehicles?',
      'type': 'RATING_SCALE',
      'is_required': true,
      'order_index': 1,
      'options': <Object>[],
      'rating_values': [1, 2, 3, 4, 5],
    },
  ],
};

Future<void> pumpList(
  WidgetTester tester,
  List<Map<String, Object>> surveys,
) async {
  final test = TestApi((request) async => jsonResponse(surveys));
  await tester.pumpWidget(
    MaterialApp(
      theme: AppTheme.light(),
      home: EligibleSurveysScreen(
        authRepository: test.auth,
        surveysRepository: test.surveys,
        profileRepository: test.profile,
        answerRepository: test.answers,
        user: sara,
        today: phoneNow,
      ),
    ),
  );
  await tester.pumpAndSettle();
}

/// The survey detail, no draft, and a draft save that echoes the answers.
Future<http.Response> answerHandler(http.Request request) async {
  final path = request.url.path;
  if (path.endsWith('/draft/')) {
    if (request.method == 'GET') {
      return errorResponse(404, 'draft_not_found', 'No draft for this survey.');
    }
    final now = DateTime.now().toUtc().toIso8601String();
    return jsonResponse({
      'survey_id': 1,
      'answers': <Object>[],
      'timings': <Object>[],
      'started_at': now,
      'updated_at': now,
    });
  }
  return jsonResponse(ratingSurvey);
}

Future<void> beginRatingSurvey(WidgetTester tester) async {
  final test = TestApi(answerHandler);
  await tester.pumpWidget(
    MaterialApp(
      theme: AppTheme.light(),
      home: SurveyStartScreen(
        answerRepository: test.answers,
        surveyId: 1,
        onSessionExpired: () {},
      ),
    ),
  );
  await tester.pumpAndSettle();
  await tester.tap(find.text('Start survey'));
  await tester.pumpAndSettle();
}

void main() {
  group('survey cards', () {
    testWidgets('a card has no Matches your profile badge', (tester) async {
      await pumpList(tester, [listSurvey(1, 'Campus Services Survey')]);

      expect(find.text('Campus Services Survey'), findsOneWidget);
      expect(find.text('Matches your profile'), findsNothing);
    });

    testWidgets('Closes today, Closes tomorrow, then the date', (
      tester,
    ) async {
      await pumpList(tester, [
        listSurvey(1, 'Today', closesOn: '2026-12-01'),
        listSurvey(2, 'Tomorrow', closesOn: '2026-12-02'),
        listSurvey(3, 'Later', closesOn: '2026-12-05'),
      ]);

      expect(
        find.text('2 questions · About 1 min · Closes today'),
        findsOneWidget,
      );
      expect(
        find.text('2 questions · About 1 min · Closes tomorrow'),
        findsOneWidget,
      );
      expect(
        find.text('2 questions · About 1 min · Closes 5 Dec'),
        findsOneWidget,
      );
      expect(find.textContaining('Closes 1 Dec'), findsNothing);
    });
  });

  group('questions and review', () {
    testWidgets('a rating question says Choose a number.', (tester) async {
      await beginRatingSurvey(tester);

      expect(find.text('Choose a number.'), findsOneWidget);
      expect(find.text('Lowest'), findsOneWidget);
      expect(find.text('Highest'), findsOneWidget);
      expect(find.textContaining('1 is the lowest'), findsNothing);
    });

    testWidgets('the review header is the title, then the tap hint', (
      tester,
    ) async {
      await beginRatingSurvey(tester);
      await tester.tap(find.text('4'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Review answers'));
      await tester.pumpAndSettle();

      final hint = find.text('Tap an answer to change it.');
      final title = find.text('Transport in Homs?');
      expect(hint, findsOneWidget);
      expect(title, findsWidgets);
      expect(find.textContaining('?. Tap'), findsNothing);

      final header = find.ancestor(of: hint, matching: find.byType(Column));
      final titleInHeader = find.descendant(
        of: header.first,
        matching: find.text('Transport in Homs?'),
      );
      expect(titleInHeader, findsOneWidget);
      expect(
        tester.getTopLeft(titleInHeader).dy,
        lessThan(tester.getTopLeft(hint).dy),
      );
      expect(
        tester.widget<Text>(titleInHeader).style?.fontSize,
        SsType.heading.fontSize,
      );
    });
  });

  group('log-in', () {
    testWidgets('Forgot your password? copies the reset link', (tester) async {
      final copied = <String>[];
      tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
        SystemChannels.platform,
        (call) async {
          if (call.method == 'Clipboard.setData') {
            copied.add((call.arguments as Map)['text'] as String);
          }
          return null;
        },
      );
      addTearDown(
        () => tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
          SystemChannels.platform,
          null,
        ),
      );
      final test = TestApi((request) async => jsonResponse({}));
      await tester.pumpWidget(
        MaterialApp(
          home: LoginScreen(
            authRepository: test.auth,
            surveysRepository: test.surveys,
            profileRepository: test.profile,
            answerRepository: test.answers,
          ),
        ),
      );

      await tester.tap(
        find.widgetWithText(TextButton, 'Forgot your password?'),
      );
      await tester.pump();

      expect(copied, [
        ApiConfig.baseUrl.resolve('/users/password-reset/').toString(),
      ]);
      expect(
        find.text(
          'Reset link copied. Paste it in your browser to set a new password.',
        ),
        findsOneWidget,
      );
      expect(find.byType(SelectableText), findsNothing);
    });
  });
}

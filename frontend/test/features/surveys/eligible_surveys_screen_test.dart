import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:smart_survey_app/core/api/token_store.dart';
import 'package:smart_survey_app/core/notification_seen_store.dart';
import 'package:smart_survey_app/features/auth/auth_models.dart';
import 'package:smart_survey_app/features/auth/login_screen.dart';
import 'package:smart_survey_app/features/home/home_shell.dart';
import 'package:smart_survey_app/features/profile/profile_screen.dart';
import 'package:smart_survey_app/features/surveys/answered_surveys_screen.dart';
import 'package:smart_survey_app/features/surveys/eligible_surveys_screen.dart';

import '../../support/test_api.dart';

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

Future<void> pumpList(WidgetTester tester, TestApi test) async {
  await tester.pumpWidget(
    MaterialApp(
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

/// The signed-in app with its bottom navigation bar.
Future<void> pumpShell(WidgetTester tester, TestApi test) async {
  await tester.pumpWidget(
    MaterialApp(
      home: HomeShell(
        authRepository: test.auth,
        surveysRepository: test.surveys,
        profileRepository: test.profile,
        answerRepository: test.answers,
        user: sara,
        notificationSeenStore: MemoryNotificationSeenStore(),
      ),
    ),
  );
}

void main() {
  testWidgets('shows a progress indicator while loading', (tester) async {
    final gate = Completer<http.Response>();
    final test = TestApi((request) => gate.future);

    await pumpList(tester, test);

    expect(find.byKey(const Key('surveys-skeleton')), findsOneWidget);

    gate.complete(jsonResponse([]));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('surveys-skeleton')), findsNothing);
  });

  testWidgets('shows the error with Try again, and Try again reloads', (
    tester,
  ) async {
    var calls = 0;
    final test = TestApi((request) async {
      calls++;
      return calls == 1
          ? errorResponse(500, 'internal_error', 'Something went wrong.')
          : jsonResponse([demoSurvey]);
    });

    await pumpList(tester, test);
    await tester.pumpAndSettle();

    expect(find.text('Something went wrong.'), findsOneWidget);

    await tester.tap(find.widgetWithText(FilledButton, 'Try again'));
    await tester.pumpAndSettle();

    expect(find.text('Campus Services Survey'), findsOneWidget);
  });

  testWidgets('an unreachable server shows the network message', (
    tester,
  ) async {
    final test = TestApi((request) async => throw http.ClientException('down'));

    await pumpList(tester, test);
    await tester.pumpAndSettle();

    expect(
      find.text(
        'Cannot reach the server. Check your connection and try again.',
      ),
      findsOneWidget,
    );
    expect(find.widgetWithText(FilledButton, 'Try again'), findsOneWidget);
  });

  testWidgets('shows the empty state', (tester) async {
    final test = TestApi((request) async => jsonResponse([]));

    await pumpList(tester, test);
    await tester.pumpAndSettle();

    expect(find.text('No surveys match your profile yet.'), findsOneWidget);
    expect(
      find.text(
        'New surveys appear here when a provider targets your age, gender '
        'and governorate. A complete profile matches more surveys.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('shows title, description and question count, no Start', (
    tester,
  ) async {
    final test = TestApi((request) async => jsonResponse([demoSurvey]));

    await pumpList(tester, test);
    await tester.pumpAndSettle();

    expect(find.text('Surveys'), findsOneWidget);
    expect(find.text('Campus Services Survey'), findsOneWidget);
    expect(find.text('How do you rate campus services?'), findsOneWidget);
    expect(find.text('5 questions · About 2 min'), findsOneWidget);
    expect(find.text('Matches your profile'), findsNothing);
    expect(find.text('Start'), findsNothing);
  });

  testWidgets('pull to refresh reloads the list', (tester) async {
    var calls = 0;
    final test = TestApi((request) async {
      calls++;
      return jsonResponse([demoSurvey]);
    });
    await pumpList(tester, test);
    await tester.pumpAndSettle();

    await tester.fling(find.byType(ListView), const Offset(0, 300), 1000);
    await tester.pumpAndSettle();

    expect(calls, 2);
  });

  testWidgets('logout clears tokens and returns to login', (tester) async {
    final test = TestApi(
      profileHandler,
      tokens: MemoryTokenStore(access: 'a', refresh: 'r'),
    );
    await pumpShell(tester, test);
    await tester.pumpAndSettle();

    await tester.tap(find.byTooltip('Profile'));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Log out'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(TextButton, 'Log out'));
    await tester.pumpAndSettle();

    expect(find.byType(LoginScreen), findsOneWidget);
    expect(test.tokens.refresh, isNull);
  });

  testWidgets('an ended session goes back to login with a notice', (
    tester,
  ) async {
    final test = TestApi(
      (request) async =>
          errorResponse(401, 'authentication_failed', 'Token invalid.'),
      tokens: MemoryTokenStore(access: 'a', refresh: 'r'),
    );

    await pumpList(tester, test);
    await tester.pumpAndSettle();

    expect(find.byType(LoginScreen), findsOneWidget);
    expect(
      find.text('Your session ended. Please log in again.'),
      findsOneWidget,
    );
  });

  testWidgets('the app bar opens the profile', (tester) async {
    final test = TestApi(profileHandler);
    await pumpShell(tester, test);
    await tester.pumpAndSettle();

    await tester.tap(find.byTooltip('Profile'));
    await tester.pumpAndSettle();

    expect(find.byType(ProfileScreen), findsOneWidget);
    expect(find.text('Your profile'), findsOneWidget);
  });

  testWidgets('the app bar opens the answered surveys', (tester) async {
    final test = TestApi((request) async => jsonResponse([]));
    await pumpShell(tester, test);
    await tester.pumpAndSettle();

    await tester.tap(find.byTooltip('Answered'));
    await tester.pumpAndSettle();

    expect(find.byType(AnsweredSurveysScreen), findsOneWidget);
  });

  testWidgets('the empty state opens the profile', (tester) async {
    final test = TestApi(profileHandler);
    await pumpList(tester, test);
    await tester.pumpAndSettle();

    await tester.tap(
      find.widgetWithText(OutlinedButton, 'Complete your profile'),
    );
    await tester.pumpAndSettle();

    expect(find.byType(ProfileScreen), findsOneWidget);
  });

  testWidgets('log out shows progress and is disabled while it waits', (
    tester,
  ) async {
    final gate = Completer<http.Response>();
    final test = TestApi(
      (request) => request.url.path.endsWith('auth/logout/')
          ? gate.future
          : profileHandler(request),
      tokens: MemoryTokenStore(access: 'a', refresh: 'r'),
    );
    await pumpShell(tester, test);
    await tester.pumpAndSettle();

    await tester.tap(find.byTooltip('Profile'));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Log out'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(TextButton, 'Log out'));
    await tester.pump();

    final logout = tester.widget<IconButton>(
      find.ancestor(
        of: find.byType(CircularProgressIndicator),
        matching: find.byType(IconButton),
      ),
    );
    expect(logout.onPressed, isNull);
    expect(find.byType(CircularProgressIndicator), findsOneWidget);

    gate.complete(http.Response('', 204));
    await tester.pumpAndSettle();
    expect(find.byType(LoginScreen), findsOneWidget);
  });
}

/// Empty survey list plus the profile endpoints.
Future<http.Response> profileHandler(http.Request request) async {
  final path = request.url.path;
  if (path.endsWith('profile/options/')) {
    return jsonResponse(profileOptionsJson);
  }
  if (path.endsWith('me/profile/')) return jsonResponse(profileJson);
  return jsonResponse([]);
}

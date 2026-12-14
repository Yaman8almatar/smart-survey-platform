import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:smart_survey_app/core/api/token_store.dart';
import 'package:smart_survey_app/core/notification_seen_store.dart';
import 'package:smart_survey_app/features/auth/auth_models.dart';
import 'package:smart_survey_app/features/auth/login_screen.dart';
import 'package:smart_survey_app/features/home/home_shell.dart';
import 'package:smart_survey_app/features/profile/profile_screen.dart';

import '../../support/test_api.dart';

const AppUser sara = AppUser(
  id: 7,
  email: 'sara@example.com',
  name: 'Sara',
  role: 'RESPONDENT',
);

/// Empty survey list plus the profile endpoints.
Future<http.Response> handler(http.Request request) async {
  final path = request.url.path;
  if (path.endsWith('profile/options/')) {
    return jsonResponse(profileOptionsJson);
  }
  if (path.endsWith('me/profile/')) return jsonResponse(profileJson);
  return jsonResponse([]);
}

Future<TestApi> pumpShell(WidgetTester tester) async {
  final test = TestApi(
    handler,
    tokens: MemoryTokenStore(access: 'a', refresh: 'r'),
  );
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
  await tester.pumpAndSettle();
  return test;
}

Future<void> openProfileTab(WidgetTester tester) async {
  await tester.tap(find.byTooltip('Profile'));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('the app bar says Surveys, not the user name', (tester) async {
    await pumpShell(tester);

    expect(
      find.descendant(of: find.byType(AppBar), matching: find.text('Surveys')),
      findsOneWidget,
    );
    expect(find.text('Sara'), findsNothing);
  });

  testWidgets('the bar has four destinations and the app bar none of them', (
    tester,
  ) async {
    await pumpShell(tester);

    for (final label in ['Surveys', 'Answered', 'Notifications', 'Profile']) {
      expect(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.byTooltip(label),
        ),
        findsOneWidget,
      );
    }
    expect(
      find.descendant(
        of: find.byType(AppBar),
        matching: find.byType(IconButton),
      ),
      findsNothing,
    );
    expect(find.byTooltip('Account'), findsNothing);
    expect(find.byTooltip('Log out'), findsNothing);
  });

  testWidgets('the profile tab has Log out in its app bar', (tester) async {
    await pumpShell(tester);
    await openProfileTab(tester);

    expect(find.byType(ProfileScreen), findsOneWidget);
    final logout = find.descendant(
      of: find.byType(AppBar),
      matching: find.byTooltip('Log out'),
    );
    expect(logout, findsOneWidget);
    expect(
      find.descendant(of: logout, matching: find.byIcon(Icons.logout)),
      findsOneWidget,
    );
  });

  testWidgets('Log out asks first; Cancel keeps the user signed in', (
    tester,
  ) async {
    final test = await pumpShell(tester);
    await openProfileTab(tester);
    await tester.tap(find.byTooltip('Log out'));
    await tester.pumpAndSettle();

    expect(find.text('Log out?'), findsOneWidget);
    expect(
      find.text('You will need your email and password to log in again.'),
      findsOneWidget,
    );

    await tester.tap(find.widgetWithText(TextButton, 'Cancel'));
    await tester.pumpAndSettle();

    expect(find.byType(AlertDialog), findsNothing);
    expect(find.byType(LoginScreen), findsNothing);
    expect(find.byType(HomeShell), findsOneWidget);
    expect(test.tokens.refresh, 'r');
  });

  testWidgets('confirming Log out returns to log-in', (tester) async {
    final test = await pumpShell(tester);
    await openProfileTab(tester);
    await tester.tap(find.byTooltip('Log out'));
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(TextButton, 'Log out'));
    await tester.pumpAndSettle();

    expect(find.byType(LoginScreen), findsOneWidget);
    expect(test.tokens.refresh, isNull);
  });
}

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smart_survey_app/core/api/token_store.dart';
import 'package:smart_survey_app/features/auth/auth_models.dart';
import 'package:smart_survey_app/features/auth/login_screen.dart';
import 'package:smart_survey_app/features/surveys/eligible_surveys_screen.dart';

import '../../support/test_api.dart';

const AppUser sara = AppUser(
  id: 7,
  email: 'sara@example.com',
  name: 'Sara',
  role: 'RESPONDENT',
);

Future<TestApi> pumpList(WidgetTester tester) async {
  final test = TestApi(
    (request) async => jsonResponse([]),
    tokens: MemoryTokenStore(access: 'a', refresh: 'r'),
  );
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
  await tester.pumpAndSettle();
  return test;
}

Future<void> openAccountMenu(WidgetTester tester) async {
  await tester.tap(find.byTooltip('Account'));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('the app bar says Surveys, not the user name', (tester) async {
    await pumpList(tester);

    expect(
      find.descendant(of: find.byType(AppBar), matching: find.text('Surveys')),
      findsOneWidget,
    );
    expect(find.text('Sara'), findsNothing);
  });

  testWidgets('the bar has the bell and one account button', (tester) async {
    await pumpList(tester);

    expect(find.byTooltip('Notifications'), findsOneWidget);
    expect(find.byTooltip('Account'), findsOneWidget);
    expect(find.byTooltip('Log out'), findsNothing);
    expect(find.byTooltip('Your profile'), findsNothing);
    expect(find.byTooltip('Answered surveys'), findsNothing);
  });

  testWidgets('the account menu lists profile, answered surveys and log out', (
    tester,
  ) async {
    await pumpList(tester);
    await openAccountMenu(tester);

    final profile = tester.getTopLeft(find.text('Your profile')).dy;
    final answered = tester.getTopLeft(find.text('Answered surveys')).dy;
    final logout = tester.getTopLeft(find.text('Log out')).dy;
    expect(profile, lessThan(answered));
    expect(answered, lessThan(logout));
    expect(find.byIcon(Icons.person_outline), findsOneWidget);
    expect(find.byIcon(Icons.history), findsOneWidget);
    expect(find.byIcon(Icons.logout), findsOneWidget);
    expect(find.byType(PopupMenuDivider), findsOneWidget);
  });

  testWidgets('Log out asks first; Cancel keeps the user signed in', (
    tester,
  ) async {
    final test = await pumpList(tester);
    await openAccountMenu(tester);
    await tester.tap(find.text('Log out'));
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
    expect(find.byType(EligibleSurveysScreen), findsOneWidget);
    expect(test.tokens.refresh, 'r');
  });

  testWidgets('confirming Log out returns to log-in', (tester) async {
    final test = await pumpList(tester);
    await openAccountMenu(tester);
    await tester.tap(find.text('Log out'));
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(TextButton, 'Log out'));
    await tester.pumpAndSettle();

    expect(find.byType(LoginScreen), findsOneWidget);
    expect(test.tokens.refresh, isNull);
  });
}

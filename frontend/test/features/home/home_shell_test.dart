import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:smart_survey_app/core/notification_seen_store.dart';
import 'package:smart_survey_app/features/answer/survey_start_screen.dart';
import 'package:smart_survey_app/features/auth/auth_models.dart';
import 'package:smart_survey_app/features/home/home_shell.dart';
import 'package:smart_survey_app/features/notifications/notifications_screen.dart';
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

DateTime fixedToday() => DateTime(2026, 11, 20, 15, 30);

/// One survey, new for the respondent, with one required question.
const Map<String, Object?> listedSurvey = {
  'id': 1,
  'title': 'Transport in Homs',
  'description': 'Tell us about buses.',
  'question_count': 1,
  'expected_minutes': 1,
  'published_on': '2026-11-19',
  'closes_on': null,
};

const Map<String, Object> surveyDetail = {
  'id': 1,
  'title': 'Transport in Homs',
  'description': 'Tell us about buses.',
  'questions': [
    {
      'id': 11,
      'text': 'Which kind of transport?',
      'type': 'MULTIPLE_CHOICE',
      'is_required': true,
      'order_index': 1,
      'options': [
        {'id': 101, 'text': 'City bus'},
        {'id': 102, 'text': 'Taxi'},
      ],
      'rating_values': <int>[],
    },
  ],
};

/// The list, the profile, the answered surveys and the answer flow.
class ShellApi {
  ShellApi() {
    api = TestApi(_handle);
  }

  late final TestApi api;
  int listLoads = 0;
  int profileSaves = 0;

  Future<http.Response> _handle(http.Request request) async {
    final path = request.url.path;
    if (path.endsWith('surveys/eligible/')) {
      listLoads++;
      return jsonResponse([listedSurvey]);
    }
    if (path.endsWith('me/responses/')) return jsonResponse([]);
    if (path.endsWith('profile/options/')) {
      return jsonResponse(profileOptionsJson);
    }
    if (path.endsWith('me/profile/')) {
      if (request.method == 'PUT') profileSaves++;
      return jsonResponse(profileJson);
    }
    if (path.endsWith('/draft/')) {
      if (request.method == 'GET') {
        return errorResponse(404, 'draft_not_found', 'No draft.');
      }
      if (request.method == 'DELETE') return http.Response('', 204);
      final now = DateTime.now().toUtc().toIso8601String();
      return jsonResponse({
        'survey_id': 1,
        'answers': [],
        'timings': [],
        'started_at': now,
        'updated_at': now,
      });
    }
    if (path.endsWith('/responses/')) {
      return jsonResponse({
        'id': 55,
        'survey_id': 1,
        'submitted_at': DateTime.now().toUtc().toIso8601String(),
      }, 201);
    }
    return jsonResponse(surveyDetail);
  }
}

Future<ShellApi> pumpShell(
  WidgetTester tester, {
  MemoryNotificationSeenStore? store,
}) async {
  tester.view.physicalSize = const Size(800, 2400);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);

  final server = ShellApi();
  final test = server.api;
  await tester.pumpWidget(
    MaterialApp(
      home: HomeShell(
        authRepository: test.auth,
        surveysRepository: test.surveys,
        profileRepository: test.profile,
        answerRepository: test.answers,
        user: sara,
        today: fixedToday,
        notificationSeenStore: store ?? MemoryNotificationSeenStore(),
      ),
    ),
  );
  await tester.pumpAndSettle();
  return server;
}

Future<void> selectTab(WidgetTester tester, String label) async {
  await tester.tap(find.byTooltip(label));
  await tester.pumpAndSettle();
}

Future<void> tapText(WidgetTester tester, String text) async {
  await tester.tap(find.text(text));
  await tester.pumpAndSettle();
}

int selectedTab(WidgetTester tester) =>
    tester.widget<NavigationBar>(find.byType(NavigationBar)).selectedIndex;

void main() {
  testWidgets('(a) four destinations in order, Surveys selected at start', (
    tester,
  ) async {
    await pumpShell(tester);

    final labels = ['Surveys', 'Answered', 'Notifications', 'Profile'];
    final xs = [
      for (final label in labels) tester.getCenter(find.byTooltip(label)).dx,
    ];
    expect(xs, orderedEquals([...xs]..sort()));
    for (final label in labels) {
      expect(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text(label),
        ),
        findsOneWidget,
      );
    }
    expect(selectedTab(tester), 0);
    expect(find.byType(EligibleSurveysScreen), findsOneWidget);
    expect(find.byTooltip('Account'), findsNothing);
  });

  testWidgets('(b) search text survives a visit to Profile and back', (
    tester,
  ) async {
    final server = await pumpShell(tester);
    await tester.enterText(find.byType(TextField), 'buses');
    await tester.pump();

    await selectTab(tester, 'Profile');
    expect(find.byType(ProfileScreen), findsOneWidget);
    await selectTab(tester, 'Surveys');

    expect(find.widgetWithText(TextField, 'buses'), findsOneWidget);
    expect(find.text('Transport in Homs'), findsOneWidget);
    // Switching back does not reload the list.
    expect(server.listLoads, 1);
  });

  testWidgets('(c) a survey opens above the bar, and back shows the bar', (
    tester,
  ) async {
    await pumpShell(tester);

    await tapText(tester, 'Transport in Homs');

    expect(find.byType(SurveyStartScreen), findsOneWidget);
    expect(find.byType(NavigationBar), findsNothing);

    await tester.pageBack();
    await tester.pumpAndSettle();

    expect(find.byType(SurveyStartScreen), findsNothing);
    expect(find.byType(NavigationBar), findsOneWidget);
    expect(selectedTab(tester), 0);
  });

  testWidgets('(d) a survey sent from Notifications goes back to Surveys', (
    tester,
  ) async {
    final server = await pumpShell(tester);
    await selectTab(tester, 'Notifications');
    expect(find.byType(NotificationsScreen), findsOneWidget);

    await tapText(tester, 'Transport in Homs');
    await tapText(tester, 'Start survey');
    await tapText(tester, 'Taxi');
    await tapText(tester, 'Review answers');
    await tapText(tester, 'Send answers');
    final loadsBefore = server.listLoads;

    await tapText(tester, 'Back to surveys');

    expect(find.byType(NavigationBar), findsOneWidget);
    expect(selectedTab(tester), 0);
    expect(find.byType(EligibleSurveysScreen), findsOneWidget);
    expect(find.byType(NotificationsScreen), findsNothing);
    expect(server.listLoads, loadsBefore + 1);
  });

  testWidgets('(e) Android back on Answered selects Surveys', (tester) async {
    await pumpShell(tester);
    await selectTab(tester, 'Answered');
    expect(find.byType(AnsweredSurveysScreen), findsOneWidget);

    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();

    expect(selectedTab(tester), 0);
    expect(find.byType(AnsweredSurveysScreen), findsNothing);
    expect(find.byType(EligibleSurveysScreen), findsOneWidget);
  });

  testWidgets('(f) unsaved profile edits do not block back on another tab', (
    tester,
  ) async {
    await pumpShell(tester);
    await selectTab(tester, 'Profile');
    await tester.enterText(find.byType(TextField), '31');
    await tester.pump();
    await selectTab(tester, 'Answered');

    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();

    expect(find.text('Discard your changes?'), findsNothing);
    expect(selectedTab(tester), 0);
    expect(find.byType(EligibleSurveysScreen), findsOneWidget);
  });

  testWidgets('(g) saving the profile reloads the survey list', (tester) async {
    final server = await pumpShell(tester);
    expect(server.listLoads, 1);
    await selectTab(tester, 'Profile');

    await tester.enterText(find.byType(TextField), '31');
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Save changes'));
    await tester.pumpAndSettle();

    expect(server.profileSaves, 1);
    expect(server.listLoads, 2);
  });

  testWidgets('(h) the badge clears while Notifications is open', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    final store = MemoryNotificationSeenStore();
    await pumpShell(tester, store: store);
    expect(find.text('1'), findsOneWidget);
    expect(find.bySemanticsLabel('Notifications, 1 new'), findsOneWidget);

    await selectTab(tester, 'Notifications');

    expect(find.byType(NotificationsScreen), findsOneWidget);
    expect(await store.read(7), {'new:1'});
    expect(tester.widget<Badge>(find.byType(Badge)).isLabelVisible, isFalse);
    expect(find.bySemanticsLabel('Notifications, 1 new'), findsNothing);
    // The dot follows the seen set read at the start of the visit.
    expect(find.bySemanticsLabel('New'), findsOneWidget);
    semantics.dispose();
  });

  testWidgets('(i) screen readers hear which destination is selected', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    await pumpShell(tester);
    // Inside the bar only: the app bar title also says "Surveys".
    Finder destination(String label) => find.descendant(
      of: find.byType(NavigationBar),
      matching: find.bySemanticsLabel(label),
    );

    expect(
      tester.getSemantics(destination('Surveys')),
      containsSemantics(label: 'Surveys', isButton: true, isSelected: true),
    );
    expect(
      tester.getSemantics(destination('Profile')),
      containsSemantics(label: 'Profile', isSelected: false),
    );

    await selectTab(tester, 'Profile');

    expect(
      tester.getSemantics(destination('Profile')),
      containsSemantics(label: 'Profile', isButton: true, isSelected: true),
    );
    expect(
      tester.getSemantics(destination('Surveys')),
      containsSemantics(label: 'Surveys', isSelected: false),
    );
    semantics.dispose();
  });
}

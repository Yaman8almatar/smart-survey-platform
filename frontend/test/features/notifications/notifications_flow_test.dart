import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:smart_survey_app/core/notification_seen_store.dart';
import 'package:smart_survey_app/features/answer/survey_start_screen.dart';
import 'package:smart_survey_app/features/auth/auth_models.dart';
import 'package:smart_survey_app/features/notifications/notifications_screen.dart';
import 'package:smart_survey_app/features/surveys/eligible_surveys_screen.dart';

import '../../support/test_api.dart';

const AppUser sara = AppUser(
  id: 7,
  email: 'sara@example.com',
  name: 'Sara',
  role: 'RESPONDENT',
);

DateTime fixedToday() => DateTime(2026, 11, 20, 15, 30);

Map<String, Object?> surveyJson(
  int id,
  String title, {
  String? publishedOn,
  String? closesOn,
}) => {
  'id': id,
  'title': title,
  'description': '',
  'question_count': 3,
  'expected_minutes': 2,
  'published_on': publishedOn,
  'closes_on': closesOn,
};

/// Two closing soon, two new, one with no item.
final List<Map<String, Object?>> mixed = [
  surveyJson(1, 'Old poll', publishedOn: '2026-10-01'),
  surveyJson(2, 'Library hours', publishedOn: '2026-11-18'),
  surveyJson(
    3,
    'Campus food',
    publishedOn: '2026-11-01',
    closesOn: '2026-11-22',
  ),
  surveyJson(
    4,
    'Bus routes',
    publishedOn: '2026-11-20',
    closesOn: '2026-11-20',
  ),
  surveyJson(5, 'Spring fair', publishedOn: '2026-11-19'),
];

/// The eligible list from [lists], one per request (the last one repeats),
/// or a failure where an entry is null; other paths answer 404.
class FakeServer {
  FakeServer(this.lists);

  final List<List<Map<String, Object?>>?> lists;
  int eligibleCalls = 0;

  Future<http.Response> handle(http.Request request) async {
    if (request.url.path.endsWith('surveys/eligible/')) {
      final index = eligibleCalls < lists.length
          ? eligibleCalls
          : lists.length - 1;
      eligibleCalls++;
      final list = lists[index];
      return list == null
          ? errorResponse(500, 'server_error', 'Server error.')
          : jsonResponse(list);
    }
    return errorResponse(404, 'not_found', 'Not found.');
  }
}

Future<FakeServer> pumpList(
  WidgetTester tester,
  MemoryNotificationSeenStore store,
  List<List<Map<String, Object?>>?> lists,
) async {
  tester.view.physicalSize = const Size(800, 3000);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);

  final server = FakeServer(lists);
  final test = TestApi(server.handle);
  await tester.pumpWidget(
    MaterialApp(
      home: EligibleSurveysScreen(
        authRepository: test.auth,
        surveysRepository: test.surveys,
        profileRepository: test.profile,
        answerRepository: test.answers,
        user: sara,
        today: fixedToday,
        notificationSeenStore: store,
      ),
    ),
  );
  await tester.pumpAndSettle();
  return server;
}

Finder badge() =>
    find.descendant(of: find.byType(Badge), matching: find.byType(Text));

Future<void> openBell(WidgetTester tester) async {
  await tester.tap(find.byTooltip('Notifications'));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('the bell shows 9+ with ten unseen items', (tester) async {
    final many = [
      for (var id = 1; id <= 10; id++)
        surveyJson(id, 'Survey $id', publishedOn: '2026-11-19'),
    ];
    await pumpList(tester, MemoryNotificationSeenStore(), [many]);

    expect(find.text('9+'), findsOneWidget);
  });

  testWidgets('no badge without unseen items', (tester) async {
    await pumpList(tester, MemoryNotificationSeenStore(), [
      [surveyJson(1, 'Old poll', publishedOn: '2026-10-01')],
    ]);

    expect(find.byTooltip('Notifications'), findsOneWidget);
    expect(tester.widget<Badge>(find.byType(Badge)).isLabelVisible, isFalse);
  });

  testWidgets('the bell semantics label counts unseen items', (tester) async {
    final semantics = tester.ensureSemantics();
    final store = MemoryNotificationSeenStore()..seen[7] = {'new:2'};
    await pumpList(tester, store, [mixed]);

    expect(find.bySemanticsLabel('Notifications, 3 new'), findsOneWidget);
    semantics.dispose();
  });

  testWidgets('both sections in order, with lines and dots, then no badge', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    final store = MemoryNotificationSeenStore()..seen[7] = {'new:2'};
    await pumpList(tester, store, [mixed]);
    expect(find.text('3'), findsOneWidget);

    await openBell(tester);

    expect(find.byType(NotificationsScreen), findsOneWidget);
    final order = [
      'Closing soon',
      'Bus routes',
      'Closes today.',
      'Campus food',
      'Closes in 2 days.',
      'New for you',
      'Spring fair',
      'Library hours',
    ];
    final ys = [
      for (final text in order) tester.getTopLeft(find.text(text)).dy,
    ];
    expect(ys, orderedEquals([...ys]..sort()));
    expect(
      find.text('New survey that matches your profile.'),
      findsNWidgets(2),
    );
    expect(find.text('Old poll'), findsNothing);
    // Library hours was seen before; the other three get a dot.
    expect(find.bySemanticsLabel('New'), findsNWidgets(3));

    expect(await store.read(7), {'closing:4', 'closing:3', 'new:5', 'new:2'});
    // The dots stay for this visit.
    await tester.pumpAndSettle();
    expect(find.bySemanticsLabel('New'), findsNWidgets(3));

    await tester.pageBack();
    await tester.pumpAndSettle();

    expect(tester.widget<Badge>(find.byType(Badge)).isLabelVisible, isFalse);
    expect(find.bySemanticsLabel('Notifications'), findsOneWidget);
    semantics.dispose();
  });

  testWidgets('a survey seen as new and now closing soon counts again', (
    tester,
  ) async {
    final store = MemoryNotificationSeenStore()..seen[7] = {'new:3'};
    await pumpList(tester, store, [
      [
        surveyJson(
          3,
          'Campus food',
          publishedOn: '2026-11-19',
          closesOn: '2026-11-21',
        ),
      ],
    ]);

    expect(find.text('1'), findsOneWidget);
  });

  testWidgets('saving drops keys of surveys no longer listed', (tester) async {
    final store = MemoryNotificationSeenStore()..seen[7] = {'new:99', 'new:2'};
    await pumpList(tester, store, [mixed]);

    await openBell(tester);

    expect(await store.read(7), isNot(contains('new:99')));
    expect(await store.read(7), contains('new:2'));
  });

  testWidgets('tapping an item opens the survey detail', (tester) async {
    await pumpList(tester, MemoryNotificationSeenStore(), [mixed]);
    await openBell(tester);

    await tester.tap(find.text('Campus food'));
    await tester.pumpAndSettle();

    final start = tester.widget<SurveyStartScreen>(
      find.byType(SurveyStartScreen),
    );
    expect(start.surveyId, 3);
  });

  testWidgets('with no items: the caught-up state', (tester) async {
    await pumpList(tester, MemoryNotificationSeenStore(), [
      [surveyJson(1, 'Old poll', publishedOn: '2026-10-01')],
    ]);
    await openBell(tester);

    expect(find.text("You're all caught up."), findsOneWidget);
    expect(
      find.text(
        'New surveys that match your profile, and reminders before a survey '
        'closes, appear here.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('a load error shows retry, and retry loads the items', (
    tester,
  ) async {
    // The list fails, so the screen loads it itself: fail once more, then succeed.
    final server = await pumpList(tester, MemoryNotificationSeenStore(), [
      null,
      null,
      mixed,
    ]);
    await openBell(tester);

    expect(find.text('Could not load surveys'), findsOneWidget);
    expect(server.eligibleCalls, 2);

    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();

    expect(find.text('Closing soon'), findsOneWidget);
    expect(find.text('Could not load surveys'), findsNothing);
  });

  testWidgets('pull to refresh loads the list again', (tester) async {
    final server = await pumpList(tester, MemoryNotificationSeenStore(), [
      mixed,
      [surveyJson(1, 'Old poll', publishedOn: '2026-10-01')],
    ]);
    await openBell(tester);
    expect(server.eligibleCalls, 1);

    // The view is 3000 px tall, so the pull must pass a quarter of it.
    await tester.fling(find.byType(ListView), const Offset(0, 1000), 1000);
    await tester.pumpAndSettle();

    expect(server.eligibleCalls, 2);
    expect(find.text("You're all caught up."), findsOneWidget);
  });
}

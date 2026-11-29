import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:smart_survey_app/core/api/token_store.dart';
import 'package:smart_survey_app/core/invite_store.dart';
import 'package:smart_survey_app/features/answer/survey_start_screen.dart';
import 'package:smart_survey_app/features/auth/auth_models.dart';
import 'package:smart_survey_app/features/auth/login_screen.dart';
import 'package:smart_survey_app/features/invitations/invitation_widgets.dart';
import 'package:smart_survey_app/features/profile/profile_screen.dart';
import 'package:smart_survey_app/features/surveys/eligible_surveys_screen.dart';

import '../../support/test_api.dart';

const AppUser sara = AppUser(
  id: 7,
  email: 'sara@example.com',
  name: 'Sara',
  role: 'RESPONDENT',
);

const String loginBanner =
    'You were invited to a survey. Log in or register to open it.';
const String profileBanner =
    'Complete your profile to open the survey you were invited to.';

const Map<String, Object> invitedSurvey = {
  'id': 12,
  'title': 'Library opening hours',
  'description': 'Tell us when you study.',
  'questions': [
    {
      'id': 11,
      'text': 'When do you study?',
      'type': 'MULTIPLE_CHOICE',
      'is_required': true,
      'order_index': 1,
      'options': [
        {'id': 101, 'text': 'Morning'},
        {'id': 102, 'text': 'Evening'},
      ],
      'rating_values': <int>[],
    },
  ],
};

http.Response invitation({bool complete = true}) =>
    jsonResponse({'survey_id': 12, 'profile_complete': complete});

/// The list, the invitation, the survey detail, its draft and the profile.
class InviteApi {
  InviteApi({
    String? token = 'tok_1',
    List<Future<http.Response> Function()>? resolves,
    Future<http.Response> Function()? detail,
    MemoryTokenStore? tokens,
  }) : invites = MemoryInviteStore(token: token),
       resolves = resolves ?? [() async => invitation()],
       detail = detail ?? (() async => jsonResponse(invitedSurvey)) {
    api = TestApi(
      _handle,
      tokens: tokens ?? MemoryTokenStore(access: 'acc', refresh: 'ref'),
      invites: invites,
    );
  }

  final MemoryInviteStore invites;

  /// One answer per resolve, in order; the last one repeats.
  final List<Future<http.Response> Function()> resolves;
  final Future<http.Response> Function() detail;
  late final TestApi api;
  int listLoads = 0;
  int resolveCalls = 0;

  /// Every request as "METHOD path", in order.
  final List<String> requests = [];

  Future<http.Response> _handle(http.Request request) async {
    final path = request.url.path.replaceFirst('/api/v1/', '');
    requests.add('${request.method} $path');
    if (path == 'surveys/eligible/') {
      listLoads++;
      return jsonResponse([]);
    }
    if (path.startsWith('invitations/')) {
      final index = resolveCalls < resolves.length
          ? resolveCalls
          : resolves.length - 1;
      resolveCalls++;
      return resolves[index]();
    }
    if (path == 'surveys/12/') return detail();
    if (path == 'surveys/12/draft/') {
      return errorResponse(404, 'draft_not_found', 'No draft for this survey.');
    }
    if (path == 'profile/options/') return jsonResponse(profileOptionsJson);
    if (path == 'me/profile/') {
      if (request.method == 'PUT') {
        return jsonResponse({
          ...jsonDecode(request.body) as Map<String, dynamic>,
          'completion_percent': 71,
        });
      }
      return jsonResponse(profileJson);
    }
    return errorResponse(404, 'not_found', 'Not found.');
  }
}

Future<void> pumpList(WidgetTester tester, InviteApi server) async {
  final test = server.api;
  await tester.pumpWidget(
    MaterialApp(
      home: EligibleSurveysScreen(
        authRepository: test.auth,
        surveysRepository: test.surveys,
        profileRepository: test.profile,
        answerRepository: test.answers,
        invitationRepository: test.invitations,
        user: sara,
      ),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  group('log-in banner', () {
    Future<void> pumpLogin(WidgetTester tester, InviteApi server) async {
      final test = server.api;
      await tester.pumpWidget(
        MaterialApp(
          home: LoginScreen(
            authRepository: test.auth,
            surveysRepository: test.surveys,
            profileRepository: test.profile,
            answerRepository: test.answers,
            invitationRepository: test.invitations,
          ),
        ),
      );
      await tester.pumpAndSettle();
    }

    testWidgets('shows while an invitation waits', (tester) async {
      await pumpLogin(tester, InviteApi());

      expect(find.text(loginBanner), findsOneWidget);
      expect(
        find.descendant(
          of: find.byType(InvitationBanner),
          matching: find.byIcon(Icons.mail_outline),
        ),
        findsOneWidget,
      );
    });

    testWidgets('does not show without a waiting invitation', (tester) async {
      await pumpLogin(tester, InviteApi(token: null));

      expect(find.text(loginBanner), findsNothing);
      expect(find.byType(InvitationBanner), findsNothing);
    });
  });

  testWidgets('no waiting token makes no invitations/ request', (tester) async {
    final server = InviteApi(token: null);

    await pumpList(tester, server);

    expect(server.requests.where((r) => r.contains('invitations/')), isEmpty);
    expect(find.byType(EligibleSurveysScreen), findsOneWidget);
  });

  testWidgets(
    'a complete profile and a 200 detail open the start screen and forget '
    'the token',
    (tester) async {
      final server = InviteApi();

      await pumpList(tester, server);

      expect(server.requests, contains('GET invitations/tok_1/'));
      expect(find.byType(SurveyStartScreen), findsOneWidget);
      expect(find.text('Library opening hours'), findsOneWidget);
      expect(find.text('Start survey'), findsOneWidget);
      expect(server.invites.token, isNull);
    },
  );

  group('messages', () {
    final rows =
        <
          ({
            String name,
            List<Future<http.Response> Function()>? resolves,
            Future<http.Response> Function()? detail,
            String text,
            IconData icon,
          })
        >[
          (
            name: '403 unauthorized_action',
            resolves: null,
            detail: () async => errorResponse(
              403,
              'unauthorized_action',
              'You are not eligible for this survey.',
            ),
            text:
                "This survey is for a different group of respondents, so you "
                "can't answer it.",
            icon: Icons.block,
          ),
          (
            name: '409 duplicate_response',
            resolves: null,
            detail: () async => errorResponse(
              409,
              'duplicate_response',
              'You have already responded to this survey.',
            ),
            text: 'You have already answered this survey.',
            icon: Icons.check_circle_outline,
          ),
          (
            name: '409 not_editable, paused',
            resolves: null,
            detail: () async =>
                errorResponse(409, 'not_editable', 'This survey is paused.'),
            text: 'This survey is paused. Try again later.',
            icon: Icons.pause_circle_outline,
          ),
          (
            name: '409 not_editable, not open yet',
            resolves: null,
            detail: () async => errorResponse(
              409,
              'not_editable',
              'This survey is not open yet.',
            ),
            text: 'This survey is not open yet.',
            icon: Icons.schedule,
          ),
          (
            name: '409 not_editable, closed',
            resolves: null,
            detail: () async =>
                errorResponse(409, 'not_editable', 'This survey has closed.'),
            text: 'This survey is no longer taking responses.',
            icon: Icons.lock_outline,
          ),
          (
            name: '404 survey_not_found',
            resolves: null,
            detail: () async =>
                errorResponse(404, 'survey_not_found', 'Survey not found.'),
            text: 'This invitation link is not valid.',
            icon: Icons.link_off,
          ),
          (
            name: '404 invitation_not_found',
            resolves: [
              () async => errorResponse(
                404,
                'invitation_not_found',
                'This invitation link is not valid.',
              ),
            ],
            detail: null,
            text: 'This invitation link is not valid.',
            icon: Icons.link_off,
          ),
        ];

    for (final row in rows) {
      testWidgets(
        '${row.name} shows its message, forgets the token, and the button '
        'returns to the list',
        (tester) async {
          final server = InviteApi(resolves: row.resolves, detail: row.detail);

          await pumpList(tester, server);

          expect(find.byType(InvitationMessageScreen), findsOneWidget);
          expect(find.text(row.text), findsOneWidget);
          expect(find.byIcon(row.icon), findsOneWidget);
          expect(find.text('Smart Survey'), findsOneWidget);
          expect(
            find.widgetWithText(FilledButton, 'Go to my surveys'),
            findsOneWidget,
          );
          expect(server.invites.token, isNull);
          final loadsBefore = server.listLoads;

          await tester.tap(
            find.widgetWithText(FilledButton, 'Go to my surveys'),
          );
          await tester.pumpAndSettle();

          expect(find.byType(InvitationMessageScreen), findsNothing);
          expect(find.byType(EligibleSurveysScreen), findsOneWidget);
          expect(server.listLoads, loadsBefore + 1);
        },
      );
    }
  });

  group('incomplete profile', () {
    testWidgets(
      'opens the profile with its banner; after a save that completes it, '
      'the start screen opens',
      (tester) async {
        final server = InviteApi(
          resolves: [
            () async => invitation(complete: false),
            () async => invitation(),
          ],
        );

        await pumpList(tester, server);

        expect(find.byType(ProfileScreen), findsOneWidget);
        expect(find.text(profileBanner), findsOneWidget);
        expect(server.invites.token, 'tok_1');

        await tester.enterText(find.byType(TextField), '25');
        await tester.pump();
        await tester.tap(find.widgetWithText(FilledButton, 'Save changes'));
        await tester.pumpAndSettle();

        expect(server.requests, contains('PUT me/profile/'));
        expect(server.resolveCalls, 2);
        expect(find.byType(ProfileScreen), findsNothing);
        expect(find.byType(SurveyStartScreen), findsOneWidget);
        expect(find.text('Start survey'), findsOneWidget);
        expect(server.invites.token, isNull);
      },
    );

    testWidgets('a save that leaves it incomplete keeps the profile open', (
      tester,
    ) async {
      final server = InviteApi(
        resolves: [() async => invitation(complete: false)],
      );

      await pumpList(tester, server);
      await tester.enterText(find.byType(TextField), '25');
      await tester.pump();
      await tester.tap(find.widgetWithText(FilledButton, 'Save changes'));
      await tester.pumpAndSettle();

      expect(server.resolveCalls, 2);
      expect(find.byType(ProfileScreen), findsOneWidget);
      expect(find.text(profileBanner), findsOneWidget);
      expect(server.invites.token, 'tok_1');
    });

    testWidgets('leaving the profile keeps the token', (tester) async {
      final server = InviteApi(
        resolves: [() async => invitation(complete: false)],
      );

      await pumpList(tester, server);
      await tester.pageBack();
      await tester.pumpAndSettle();

      expect(find.byType(ProfileScreen), findsNothing);
      expect(find.byType(EligibleSurveysScreen), findsOneWidget);
      expect(server.invites.token, 'tok_1');
    });
  });

  testWidgets('a network error keeps the token and shows the list', (
    tester,
  ) async {
    final server = InviteApi(
      resolves: [() async => throw http.ClientException('offline')],
    );

    await pumpList(tester, server);

    expect(server.resolveCalls, 1);
    expect(find.byType(EligibleSurveysScreen), findsOneWidget);
    expect(find.byType(InvitationMessageScreen), findsNothing);
    expect(find.byType(SurveyStartScreen), findsNothing);
    expect(server.invites.token, 'tok_1');
  });

  testWidgets('a 401 that cannot refresh goes to log-in and keeps the token', (
    tester,
  ) async {
    final server = InviteApi(
      resolves: [
        () async =>
            errorResponse(401, 'not_authenticated', 'Log in to continue.'),
      ],
      tokens: MemoryTokenStore(access: 'expired'),
    );

    await pumpList(tester, server);

    expect(find.byType(LoginScreen), findsOneWidget);
    expect(
      find.text('Your session ended. Please log in again.'),
      findsOneWidget,
    );
    expect(find.text(loginBanner), findsOneWidget);
    expect(server.invites.token, 'tok_1');
  });
}

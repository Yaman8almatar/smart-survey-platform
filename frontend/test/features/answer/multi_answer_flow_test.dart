import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:smart_survey_app/features/answer/answer_models.dart';
import 'package:smart_survey_app/features/answer/survey_answer_screen.dart';
import 'package:smart_survey_app/theme/app_theme.dart';
import 'package:smart_survey_app/widgets/answer_option.dart';

import '../../support/test_api.dart';

/// Required multi (4), optional multi (5), optional text (6).
final Map<String, Object> _survey = {
  'id': 1,
  'title': 'Transport in Homs',
  'description': '',
  'questions': [
    {
      'id': 4,
      'text': 'What problems do you meet?',
      'type': 'MULTI_SELECT',
      'is_required': true,
      'order_index': 1,
      'options': [
        {'id': 7, 'text': 'Crowding'},
        {'id': 8, 'text': 'High fares'},
        {'id': 9, 'text': 'Late buses'},
      ],
      'rating_values': <int>[],
    },
    {
      'id': 5,
      'text': 'When do you travel?',
      'type': 'MULTI_SELECT',
      'is_required': false,
      'order_index': 2,
      'options': [
        {'id': 21, 'text': 'Morning'},
        {'id': 22, 'text': 'Evening'},
      ],
      'rating_values': <int>[],
    },
    {
      'id': 6,
      'text': 'Anything else?',
      'type': 'OPEN_TEXT',
      'is_required': false,
      'order_index': 3,
      'options': <Object>[],
      'rating_values': <int>[],
    },
  ],
};

/// A fake server: the survey, the draft (kept as saved) and the send.
class _MultiApi {
  _MultiApi() {
    api = TestApi(_handle);
  }

  late final TestApi api;
  final List<Map<String, dynamic>> sent = [];
  List<Object?> _stored = const [];

  Future<http.Response> _handle(http.Request request) async {
    final path = request.url.path;
    final now = DateTime.now().toUtc().toIso8601String();
    if (path.endsWith('/draft/')) {
      if (request.method == 'PUT') {
        _stored = (jsonDecode(request.body) as Map)['answers'] as List;
      }
      return jsonResponse({
        'survey_id': 1,
        'answers': _stored,
        'timings': <Object>[],
        'started_at': now,
        'updated_at': now,
      });
    }
    if (path.endsWith('/responses/')) {
      sent.add(jsonDecode(request.body) as Map<String, dynamic>);
      return jsonResponse({'id': 55, 'survey_id': 1, 'submitted_at': now}, 201);
    }
    return jsonResponse(_survey);
  }
}

Future<void> _open(
  WidgetTester tester,
  _MultiApi server, {
  Map<int, Answer> initialAnswers = const {},
}) async {
  final survey = await server.api.answers.survey(1);
  await tester.pumpWidget(
    MaterialApp(
      theme: AppTheme.light(),
      home: SurveyAnswerScreen(
        answerRepository: server.api.answers,
        survey: survey,
        onSessionExpired: () {},
        initialAnswers: initialAnswers,
        draftExists: initialAnswers.isNotEmpty,
      ),
    ),
  );
  await tester.pumpAndSettle();
}

Future<void> _tap(WidgetTester tester, String text) async {
  await tester.tap(find.text(text));
  await tester.pumpAndSettle();
}

bool _ticked(WidgetTester tester, String label) => tester
    .widget<AnswerOption>(find.widgetWithText(AnswerOption, label))
    .selected;

void main() {
  group('multiple-answer question (FR-17)', () {
    testWidgets('shows the hint and one tick box row per option', (
      tester,
    ) async {
      await _open(tester, _MultiApi());

      expect(find.text('Choose all that apply.'), findsOneWidget);
      final rows = tester.widgetList<AnswerOption>(find.byType(AnswerOption));
      expect(rows.map((r) => r.label), [
        'Crowding',
        'High fares',
        'Late buses',
      ]);
      expect(rows.every((r) => r.multiple), isTrue);
    });

    testWidgets('ticking two marks both; tapping one again unticks it', (
      tester,
    ) async {
      await _open(tester, _MultiApi());

      await _tap(tester, 'Crowding');
      await _tap(tester, 'Late buses');
      expect(_ticked(tester, 'Crowding'), isTrue);
      expect(_ticked(tester, 'Late buses'), isTrue);
      expect(_ticked(tester, 'High fares'), isFalse);

      await _tap(tester, 'Crowding');
      expect(_ticked(tester, 'Crowding'), isFalse);
      expect(_ticked(tester, 'Late buses'), isTrue);
    });

    testWidgets('required with none ticked asks for an answer and stays', (
      tester,
    ) async {
      await _open(tester, _MultiApi());

      await _tap(tester, 'Next');

      expect(find.text('Choose an answer to continue.'), findsOneWidget);
      expect(find.text('Question 1 of 3'), findsOneWidget);
    });

    testWidgets('unticking the last removes the answer: Next becomes Skip', (
      tester,
    ) async {
      await _open(tester, _MultiApi());
      await _tap(tester, 'Crowding');
      await _tap(tester, 'Next');
      expect(find.text('Question 2 of 3'), findsOneWidget);
      expect(find.text('Skip'), findsOneWidget);

      await _tap(tester, 'Morning');
      expect(find.text('Skip'), findsNothing);
      expect(find.text('Next'), findsOneWidget);

      await _tap(tester, 'Morning');
      expect(find.text('Skip'), findsOneWidget);
    });

    testWidgets('a resumed draft shows its ticks', (tester) async {
      await _open(
        tester,
        _MultiApi(),
        initialAnswers: const {
          4: Answer.options({7, 9}),
        },
      );

      expect(_ticked(tester, 'Crowding'), isTrue);
      expect(_ticked(tester, 'High fares'), isFalse);
      expect(_ticked(tester, 'Late buses'), isTrue);
    });

    testWidgets('the review lists the ticks in shown order; the send '
        'carries the ids', (tester) async {
      final server = _MultiApi();
      await _open(tester, server);
      await _tap(tester, 'Late buses');
      await _tap(tester, 'Crowding');
      await _tap(tester, 'Next');
      await _tap(tester, 'Skip');
      await _tap(tester, 'Review answers');

      expect(find.text('Crowding, Late buses'), findsOneWidget);
      expect(find.text('Skipped'), findsNWidgets(2));

      await _tap(tester, 'Send answers');

      expect(server.sent.single['answers'], [
        {
          'question_id': 4,
          'selected_option_ids': [7, 9],
        },
      ]);
    });
  });
}

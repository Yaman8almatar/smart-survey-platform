import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:smart_survey_app/features/answer/answer_models.dart';

import '../../support/test_api.dart';

Map<String, Object> _multiQuestion() => {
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
  'rating_values': <Object>[],
};

SurveyDetail _survey() => SurveyDetail.fromJson({
  'id': 1,
  'title': 'T',
  'questions': [_multiQuestion()],
});

SurveyDraft _draftOf(Map<int, Answer> answers) => SurveyDraft(
  answers: answers,
  startedAt: DateTime.utc(2026),
  updatedAt: DateTime.utc(2026),
);

Map<String, Object> _draftJson(List<Object> answers) => {
  'survey_id': 1,
  'answers': answers,
  'started_at': '2026-11-08T09:30:00Z',
  'updated_at': '2026-11-08T09:34:00Z',
};

void main() {
  group('parsing (FR-17)', () {
    test("'MULTI_SELECT' parses to QuestionType.multi with its options", () {
      final question = _survey().questions.single;

      expect(question.type, QuestionType.multi);
      expect(question.options.map((o) => o.id), [7, 8, 9]);
      expect(question.options.map((o) => o.text), [
        'Crowding',
        'High fares',
        'Late buses',
      ]);
    });

    test("'DRAWING' still throws FormatException", () {
      expect(
        () => SurveyQuestion.fromJson({..._multiQuestion(), 'type': 'DRAWING'}),
        throwsFormatException,
      );
    });
  });

  group('Answer.options', () {
    test('equality ignores order', () {
      expect(const Answer.options({7, 9}), const Answer.options({9, 7}));
      expect(
        const Answer.options({7, 9}).hashCode,
        const Answer.options({9, 7}).hashCode,
      );
    });

    test('differs from a smaller set and from a single choice', () {
      expect(const Answer.options({7, 9}), isNot(const Answer.options({7})));
      expect(const Answer.options({7}), isNot(const Answer.option(7)));
    });

    test('the other forms have no optionIds', () {
      expect(const Answer.option(7).optionIds, isNull);
      expect(const Answer.rating(3).optionIds, isNull);
      expect(const Answer.text('x').optionIds, isNull);
    });
  });

  group('draft', () {
    test('selected_option_ids [7, 9] restores the set', () {
      final draft = SurveyDraft.fromJson(
        _draftJson([
          {
            'question_id': 4,
            'selected_option_ids': [7, 9],
          },
        ]),
      );

      expect(draft.answers, {
        4: const Answer.options({7, 9}),
      });
    });

    test('[] and null give no answer', () {
      final draft = SurveyDraft.fromJson(
        _draftJson([
          {'question_id': 4, 'selected_option_ids': <int>[]},
          {'question_id': 5, 'selected_option_ids': null},
        ]),
      );

      expect(draft.answers, isEmpty);
    });

    test('keptFor drops an id that is no longer an option', () {
      final kept = _draftOf(const {
        4: Answer.options({7, 99}),
      }).keptFor(_survey());

      expect(kept!.answers, {
        4: const Answer.options({7}),
      });
    });

    test('keptFor drops the answer when no id is left', () {
      expect(
        _draftOf(const {
          4: Answer.options({98, 99}),
        }).keptFor(_survey()),
        isNull,
      );
    });
  });

  group('request body', () {
    late http.Request captured;

    TestApi recording(http.Response response) => TestApi((request) async {
      captured = request;
      return response;
    });

    test(
      'submit sends the ids in ascending order and no other answer key',
      () async {
        final test = recording(
          jsonResponse({
            'id': 55,
            'survey_id': 1,
            'submitted_at': '2026-11-08T14:42:00Z',
          }, 201),
        );

        await test.answers.submit(1, const {
          4: Answer.options({9, 7}),
        });

        final body = jsonDecode(captured.body) as Map<String, dynamic>;
        expect(body['answers'], [
          {
            'question_id': 4,
            'selected_option_ids': [7, 9],
          },
        ]);
      },
    );

    test('the draft save sends the same body', () async {
      final test = recording(jsonResponse({}));

      await test.answers.saveDraft(1, const {
        4: Answer.options({9, 7}),
      });

      expect(jsonDecode(captured.body), {
        'answers': [
          {
            'question_id': 4,
            'selected_option_ids': [7, 9],
          },
        ],
      });
    });
  });
}

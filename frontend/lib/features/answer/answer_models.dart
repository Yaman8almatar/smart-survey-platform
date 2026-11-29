import 'package:flutter/foundation.dart' show setEquals;

enum QuestionType { choice, multi, rating, text }

/// One choice of a multiple-choice or multiple-answer question.
class QuestionOption {
  const QuestionOption({required this.id, required this.text});

  factory QuestionOption.fromJson(Map<String, dynamic> json) {
    return QuestionOption(id: json['id'] as int, text: json['text'] as String);
  }

  final int id;
  final String text;
}

/// One question of `GET /surveys/{id}/`.
class SurveyQuestion {
  const SurveyQuestion({
    required this.id,
    required this.text,
    required this.type,
    required this.isRequired,
    this.options = const [],
    this.ratingValues = const [],
  });

  factory SurveyQuestion.fromJson(Map<String, dynamic> json) {
    return SurveyQuestion(
      id: json['id'] as int,
      text: json['text'] as String,
      type: switch (json['type']) {
        'MULTIPLE_CHOICE' => QuestionType.choice,
        'MULTI_SELECT' => QuestionType.multi,
        'RATING_SCALE' => QuestionType.rating,
        'OPEN_TEXT' => QuestionType.text,
        final other => throw FormatException('Unknown question type $other'),
      },
      isRequired: json['is_required'] as bool,
      options: [
        for (final item in (json['options'] as List?) ?? const [])
          QuestionOption.fromJson(item as Map<String, dynamic>),
      ],
      ratingValues: [
        for (final value in (json['rating_values'] as List?) ?? const [])
          value as int,
      ],
    );
  }

  final int id;
  final String text;
  final QuestionType type;
  final bool isRequired;
  final List<QuestionOption> options;
  final List<int> ratingValues;
}

/// A survey ready to answer, its questions in `order_index` order.
class SurveyDetail {
  const SurveyDetail({
    required this.id,
    required this.title,
    required this.description,
    required this.questions,
  });

  factory SurveyDetail.fromJson(Map<String, dynamic> json) {
    final rows = [
      for (final item in json['questions'] as List)
        item as Map<String, dynamic>,
    ]..sort((a, b) => (a['order_index'] as int) - (b['order_index'] as int));
    return SurveyDetail(
      id: json['id'] as int,
      title: json['title'] as String,
      description: (json['description'] as String?) ?? '',
      questions: [for (final row in rows) SurveyQuestion.fromJson(row)],
    );
  }

  final int id;
  final String title;
  final String description;
  final List<SurveyQuestion> questions;

  int get optionalCount => questions.where((q) => !q.isRequired).length;
}

/// The respondent's answer to one question: exactly one field is set.
class Answer {
  const Answer.option(int this.optionId)
    : optionIds = null,
      rating = null,
      text = null;

  /// FR-17: the ticked options of a multiple-answer question; never empty.
  const Answer.options(Set<int> this.optionIds)
    : optionId = null,
      rating = null,
      text = null;

  const Answer.rating(int this.rating)
    : optionId = null,
      optionIds = null,
      text = null;

  const Answer.text(String this.text)
    : optionId = null,
      optionIds = null,
      rating = null;

  final int? optionId;
  final Set<int>? optionIds;
  final int? rating;
  final String? text;

  @override
  bool operator ==(Object other) =>
      other is Answer &&
      other.optionId == optionId &&
      setEquals(other.optionIds, optionIds) &&
      other.rating == rating &&
      other.text == text;

  @override
  int get hashCode => Object.hash(
    optionId,
    optionIds == null ? null : Object.hashAll(optionIds!.toList()..sort()),
    rating,
    text,
  );
}

/// The 200 body of `GET /surveys/{id}/draft/`: answers saved but not sent.
class SurveyDraft {
  const SurveyDraft({
    required this.answers,
    required this.startedAt,
    required this.updatedAt,
    this.timings = const {},
  });

  factory SurveyDraft.fromJson(Map<String, dynamic> json) {
    return SurveyDraft(
      answers: {
        for (final item in json['answers'] as List)
          item['question_id'] as int: ?_answerFrom(
            item as Map<String, dynamic>,
          ),
      },
      timings: {
        for (final item in (json['timings'] as List?) ?? const [])
          item['question_id'] as int: item['active_ms'] as int,
      },
      startedAt: DateTime.parse(json['started_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
    );
  }

  static Answer? _answerFrom(Map<String, dynamic> row) {
    final optionId = row['selected_option_id'] as int?;
    if (optionId != null) return Answer.option(optionId);
    final optionIds = row['selected_option_ids'] as List?;
    if (optionIds != null && optionIds.isNotEmpty) {
      return Answer.options({for (final id in optionIds) id as int});
    }
    final rating = row['rating_value'] as int?;
    if (rating != null) return Answer.rating(rating);
    final text = row['answer_value'] as String?;
    return text == null ? null : Answer.text(text);
  }

  /// Keyed by question id.
  final Map<int, Answer> answers;

  /// FR-04: saved active milliseconds, keyed by question id.
  final Map<int, int> timings;
  final DateTime startedAt;
  final DateTime updatedAt;

  /// This draft without answers [survey] no longer accepts; null when none is left.
  SurveyDraft? keptFor(SurveyDetail survey) {
    final kept = <int, Answer>{};
    for (final question in survey.questions) {
      final answer = answers[question.id];
      if (answer == null) continue;
      final optionId = answer.optionId;
      if (optionId != null && !question.options.any((o) => o.id == optionId)) {
        continue;
      }
      final optionIds = answer.optionIds;
      if (optionIds != null) {
        final still = {
          for (final id in optionIds)
            if (question.options.any((o) => o.id == id)) id,
        };
        if (still.isNotEmpty) kept[question.id] = Answer.options(still);
        continue;
      }
      kept[question.id] = answer;
    }
    if (kept.isEmpty) return null;
    return SurveyDraft(
      answers: kept,
      timings: timings,
      startedAt: startedAt,
      updatedAt: updatedAt,
    );
  }
}

/// The 201 body of `POST /surveys/{id}/responses/`.
class SubmitResult {
  const SubmitResult({required this.responseId, required this.submittedAt});

  factory SubmitResult.fromJson(Map<String, dynamic> json) {
    return SubmitResult(
      responseId: json['id'] as int,
      submittedAt: DateTime.parse(json['submitted_at'] as String),
    );
  }

  final int responseId;
  final DateTime submittedAt;
}

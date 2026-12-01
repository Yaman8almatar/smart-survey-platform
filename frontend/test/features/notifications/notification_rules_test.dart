import 'package:flutter_test/flutter_test.dart';
import 'package:smart_survey_app/features/notifications/notification_rules.dart';
import 'package:smart_survey_app/features/surveys/surveys_models.dart';

final DateTime today = DateTime(2026, 11, 20);

EligibleSurvey survey(
  int id, {
  String? title,
  DateTime? publishedOn,
  DateTime? closesOn,
}) => EligibleSurvey(
  id: id,
  title: title ?? 'Survey $id',
  description: '',
  questionCount: 1,
  expectedMinutes: 1,
  publishedOn: publishedOn,
  closesOn: closesOn,
);

DateTime day(int offset) => DateTime(2026, 11, 20 + offset);

List<SurveyNotification> run(List<EligibleSurvey> surveys) =>
    notificationsFor(surveys, today);

void main() {
  group('closing soon', () {
    test('closes today, tomorrow and in 2 days, with their lines', () {
      final items = run([
        survey(1, closesOn: day(0)),
        survey(2, closesOn: day(1)),
        survey(3, closesOn: day(2)),
      ]);

      expect(
        items.map((i) => i.kind),
        everyElement(NotificationKind.closingSoon),
      );
      expect(items.map((i) => i.line), [
        'Closes today.',
        'Closes tomorrow.',
        'Closes in 2 days.',
      ]);
    });

    test('closing in 3 days or closed yesterday is not shown', () {
      expect(run([survey(1, closesOn: day(3))]), isEmpty);
      expect(run([survey(1, closesOn: day(-1))]), isEmpty);
    });

    test('the time of day does not change the count', () {
      final items = notificationsFor([
        survey(1, closesOn: day(1)),
      ], DateTime(2026, 11, 20, 23, 59));

      expect(items.single.line, 'Closes tomorrow.');
    });
  });

  group('new for you', () {
    test('published today and 7 days ago is new', () {
      final items = run([
        survey(1, publishedOn: day(0)),
        survey(2, publishedOn: day(-7)),
      ]);

      expect(
        items.map((i) => i.kind),
        everyElement(NotificationKind.newForYou),
      );
      expect(
        items.map((i) => i.line),
        everyElement('New survey that matches your profile.'),
      );
      expect(items, hasLength(2));
    });

    test('published 8 days ago or in the future is not shown', () {
      expect(run([survey(1, publishedOn: day(-8))]), isEmpty);
      expect(run([survey(1, publishedOn: day(1))]), isEmpty);
    });
  });

  test('a survey both new and closing soon shows once, as closing', () {
    final items = run([survey(1, publishedOn: day(0), closesOn: day(1))]);

    expect(items, hasLength(1));
    expect(items.single.kind, NotificationKind.closingSoon);
    expect(items.single.key, 'closing:1');
  });

  test('null dates give no item', () {
    expect(run([survey(1)]), isEmpty);
    expect(run([survey(1, publishedOn: day(-20))]), isEmpty);
  });

  test('order: closing by date then title, then new by newest then title', () {
    final items = run([
      survey(1, title: 'Zeta', publishedOn: day(-3)),
      survey(2, title: 'Beta', closesOn: day(2)),
      survey(3, title: 'Alpha', publishedOn: day(-1)),
      survey(4, title: 'Alpha', closesOn: day(2)),
      survey(5, title: 'Gamma', closesOn: day(0)),
      survey(6, title: 'Beta', publishedOn: day(-1)),
    ]);

    expect(items.map((i) => i.survey.id), [5, 4, 2, 3, 6, 1]);
  });

  test('keys are closing:{id} and new:{id}', () {
    final items = run([
      survey(11, closesOn: day(1)),
      survey(12, publishedOn: day(-2)),
    ]);

    expect(items.map((i) => i.key), ['closing:11', 'new:12']);
  });

  test('unseenCount counts keys missing from the seen set', () {
    final items = run([
      survey(1, closesOn: day(1)),
      survey(2, publishedOn: day(-2)),
    ]);

    expect(unseenCount(items, {}), 2);
    expect(unseenCount(items, {'closing:1'}), 1);
    expect(unseenCount(items, {'new:1', 'new:2'}), 1);
  });
}

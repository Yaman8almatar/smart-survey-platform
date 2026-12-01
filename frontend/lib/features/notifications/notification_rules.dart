import '../surveys/surveys_models.dart';

/// FR-20: the two kinds of item in the notification centre.
enum NotificationKind { closingSoon, newForYou }

/// One item of the notification centre, built from an eligible survey.
class SurveyNotification {
  const SurveyNotification({
    required this.kind,
    required this.survey,
    required this.line,
  });

  final NotificationKind kind;
  final EligibleSurvey survey;

  /// The text under the survey title.
  final String line;

  /// "closing:{id}" or "new:{id}"; the seen set holds these.
  String get key =>
      '${kind == NotificationKind.closingSoon ? 'closing' : 'new'}:${survey.id}';
}

/// A survey closes soon when it closes within this many days of today.
const int closingSoonDays = 2;

/// A survey is new when it was published within this many days before today.
const int newForYouDays = 7;

const String newForYouLine = 'New survey that matches your profile.';

/// [now] at midnight, so only the date counts.
DateTime dayOf(DateTime now) => DateTime(now.year, now.month, now.day);

/// Whole days from [from] to [to], ignoring the time and daylight saving.
int _daysBetween(DateTime from, DateTime to) => DateTime.utc(
  to.year,
  to.month,
  to.day,
).difference(DateTime.utc(from.year, from.month, from.day)).inDays;

String closingLine(int days) => switch (days) {
  0 => 'Closes today.',
  1 => 'Closes tomorrow.',
  _ => 'Closes in $days days.',
};

/// The notification centre's items for [surveys] on [today]: closing soon by
/// closing date then title, then new by publish date (newest first) then
/// title. A survey appears at most once, as closing soon when both apply.
List<SurveyNotification> notificationsFor(
  List<EligibleSurvey> surveys,
  DateTime today,
) {
  final closing = <SurveyNotification>[];
  final fresh = <SurveyNotification>[];
  for (final survey in surveys) {
    final closesOn = survey.closesOn;
    final untilClose = closesOn == null ? null : _daysBetween(today, closesOn);
    if (untilClose != null &&
        untilClose >= 0 &&
        untilClose <= closingSoonDays) {
      closing.add(
        SurveyNotification(
          kind: NotificationKind.closingSoon,
          survey: survey,
          line: closingLine(untilClose),
        ),
      );
      continue;
    }
    final publishedOn = survey.publishedOn;
    final sincePublish = publishedOn == null
        ? null
        : _daysBetween(publishedOn, today);
    if (sincePublish != null &&
        sincePublish >= 0 &&
        sincePublish <= newForYouDays) {
      fresh.add(
        SurveyNotification(
          kind: NotificationKind.newForYou,
          survey: survey,
          line: newForYouLine,
        ),
      );
    }
  }
  closing.sort((a, b) {
    final byDate = a.survey.closesOn!.compareTo(b.survey.closesOn!);
    return byDate != 0 ? byDate : a.survey.title.compareTo(b.survey.title);
  });
  fresh.sort((a, b) {
    final byDate = b.survey.publishedOn!.compareTo(a.survey.publishedOn!);
    return byDate != 0 ? byDate : a.survey.title.compareTo(b.survey.title);
  });
  return [...closing, ...fresh];
}

/// How many of [items] are not in [seen].
int unseenCount(List<SurveyNotification> items, Set<String> seen) =>
    items.where((item) => !seen.contains(item.key)).length;

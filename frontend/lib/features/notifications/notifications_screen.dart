import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../../core/api/api_exception.dart';
import '../../core/notification_seen_store.dart';
import '../../theme/tokens.dart';
import '../../widgets/card_skeleton.dart';
import '../../widgets/refreshable_list.dart';
import '../../widgets/state_cross_fade.dart';
import '../../widgets/state_message.dart';
import '../answer/answer_repository.dart';
import '../answer/survey_start_screen.dart';
import '../surveys/eligible_surveys_screen.dart';
import '../surveys/surveys_models.dart';
import '../surveys/surveys_repository.dart';
import 'notification_rules.dart';

/// FR-20: surveys closing soon and surveys new for the respondent, built from
/// the eligible-surveys list.
class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({
    super.key,
    required this.surveysRepository,
    required this.answerRepository,
    required this.seenStore,
    required this.userId,
    required this.today,
    required this.onSessionExpired,
    this.initialSurveys,
    this.onSeenSaved,
    this.surveysRequests,
  });

  final SurveysRepository surveysRepository;
  final AnswerRepository answerRepository;
  final NotificationSeenStore seenStore;
  final int userId;

  /// The device's date; tests fix it.
  final DateTime Function() today;
  final VoidCallback onSessionExpired;

  /// The list the caller already loaded; null loads it here.
  final List<EligibleSurvey>? initialSurveys;

  /// Called each time the seen set is saved; null tells no one.
  final VoidCallback? onSeenSaved;

  /// Counts requests to show the survey list; when it changed while a survey
  /// was open, this screen does not reload. Null always reloads.
  final ValueListenable<int>? surveysRequests;

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  /// The surveys with the seen set read at the start of this visit.
  late Future<(List<EligibleSurvey>, Set<String>)> _data;

  /// The seen set at the start of this visit; dots follow it until the user leaves.
  late final Future<Set<String>> _seenAtOpen;

  @override
  void initState() {
    super.initState();
    _seenAtOpen = widget.seenStore.read(widget.userId);
    final initial = widget.initialSurveys;
    _data = _withSeen(initial == null ? _fetch() : Future.value(initial));
  }

  Future<List<EligibleSurvey>> _fetch() async {
    try {
      return await widget.surveysRepository.eligibleSurveys();
    } on SessionExpiredException {
      if (mounted) widget.onSessionExpired();
      return const [];
    }
  }

  Future<(List<EligibleSurvey>, Set<String>)> _withSeen(
    Future<List<EligibleSurvey>> surveys,
  ) async => (await surveys, await _seenAtOpen);

  void _retry() {
    final next = _withSeen(_fetch());
    setState(() {
      _data = next;
    });
  }

  Future<void> _refresh() async {
    final next = _withSeen(_fetch());
    setState(() {
      _data = next;
    });
    try {
      await next;
    } on ApiException {
      // The error state shows the failure; the indicator just stops.
    }
  }

  /// Adds the shown keys to the seen set, dropping keys of unlisted surveys.
  Future<void> _markSeen(
    Set<String> seenAtOpen,
    List<SurveyNotification> items,
    List<EligibleSurvey> surveys,
  ) async {
    final current = await widget.seenStore.read(widget.userId);
    final keys = {
      ...seenAtOpen,
      ...current,
      for (final item in items) item.key,
    };
    await widget.seenStore.save(
      widget.userId,
      keepListedKeys(keys, surveys.map((survey) => survey.id)),
    );
    if (mounted) widget.onSeenSaved?.call();
  }

  /// An answered survey leaves the list, so it reloads on return, unless the
  /// user went back to the survey list instead.
  Future<void> _openSurvey(EligibleSurvey survey) async {
    final requests = widget.surveysRequests?.value;
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => SurveyStartScreen(
          answerRepository: widget.answerRepository,
          surveyId: survey.id,
          onSessionExpired: widget.onSessionExpired,
        ),
      ),
    );
    if (mounted &&
        widget.surveysRequests?.value == requests &&
        (ModalRoute.of(context)?.isCurrent ?? false)) {
      _retry();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Notifications')),
      body: Align(
        alignment: AlignmentDirectional.topCenter,
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: SsLayout.contentMaxWidth),
          child: FutureBuilder<(List<EligibleSurvey>, Set<String>)>(
            future: _data,
            builder: (context, snapshot) =>
                StateCrossFade(child: _body(context, snapshot)),
          ),
        ),
      ),
    );
  }

  /// One keyed child per state, so [StateCrossFade] fades between them.
  Widget _body(
    BuildContext context,
    AsyncSnapshot<(List<EligibleSurvey>, Set<String>)> snapshot,
  ) {
    if (snapshot.connectionState != ConnectionState.done) {
      return const CardListSkeleton(key: Key('notifications-skeleton'));
    }
    if (snapshot.hasError) {
      return RefreshableList(
        key: const ValueKey('error'),
        onRefresh: _refresh,
        children: [
          StateMessage(
            icon: Icons.cloud_off_outlined,
            title: 'Could not load surveys',
            body: loadErrorText(snapshot.error),
            action: FilledButton(
              onPressed: _retry,
              child: const Text('Try again'),
            ),
          ),
        ],
      );
    }
    final (surveys, seenAtOpen) = snapshot.requireData;
    final items = notificationsFor(surveys, dayOf(widget.today()));
    WidgetsBinding.instance.addPostFrameCallback(
      (_) => _markSeen(seenAtOpen, items, surveys),
    );
    if (items.isEmpty) {
      return RefreshableList(
        key: const ValueKey('empty'),
        onRefresh: _refresh,
        children: const [
          StateMessage(
            icon: Icons.notifications_none,
            title: "You're all caught up.",
            body:
                'New surveys that match your profile, and reminders '
                'before a survey closes, appear here.',
          ),
        ],
      );
    }
    final closing = [
      for (final item in items)
        if (item.kind == NotificationKind.closingSoon) item,
    ];
    final fresh = [
      for (final item in items)
        if (item.kind == NotificationKind.newForYou) item,
    ];
    return RefreshableList(
      key: const ValueKey('content'),
      onRefresh: _refresh,
      children: [
        for (final (title, section) in [
          ('Closing soon', closing),
          ('New for you', fresh),
        ])
          if (section.isNotEmpty) ...[
            Padding(
              padding: const EdgeInsetsDirectional.only(
                top: SsSpace.s2,
                bottom: SsSpace.s2,
              ),
              child: Semantics(
                header: true,
                child: Text(
                  title,
                  style: Theme.of(context).textTheme.titleLarge,
                ),
              ),
            ),
            for (final item in section) ...[
              _NotificationTile(
                item: item,
                unseen: !seenAtOpen.contains(item.key),
                onTap: () => _openSurvey(item.survey),
              ),
              const SizedBox(height: SsSpace.s3),
            ],
          ],
      ],
    );
  }
}

class _NotificationTile extends StatelessWidget {
  const _NotificationTile({
    required this.item,
    required this.unseen,
    required this.onTap,
  });

  final SurveyNotification item;
  final bool unseen;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsetsDirectional.all(SsSpace.s4),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(item.survey.title, style: textTheme.titleMedium),
                    const SizedBox(height: SsSpace.s1),
                    Text(
                      item.line,
                      style: textTheme.bodyMedium?.copyWith(
                        color: SsColors.inkMuted,
                      ),
                    ),
                  ],
                ),
              ),
              if (unseen) ...[
                const SizedBox(width: SsSpace.s2),
                Semantics(
                  container: true,
                  label: 'New',
                  child: Container(
                    width: SsSpace.s2,
                    height: SsSpace.s2,
                    decoration: const BoxDecoration(
                      color: SsColors.accent,
                      shape: BoxShape.circle,
                    ),
                  ),
                ),
              ],
              const SizedBox(width: SsSpace.s2),
              const Icon(Icons.chevron_right, color: SsColors.inkMuted),
            ],
          ),
        ),
      ),
    );
  }
}

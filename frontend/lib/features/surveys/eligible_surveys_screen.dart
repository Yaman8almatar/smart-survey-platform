import 'package:animations/animations.dart';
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
import '../auth/auth_models.dart';
import '../auth/auth_repository.dart';
import '../auth/login_screen.dart';
import '../invitations/invitation_flow.dart';
import '../invitations/invitation_repository.dart';
import '../notifications/notification_rules.dart';
import '../notifications/notifications_screen.dart';
import '../profile/profile_repository.dart';
import '../profile/profile_screen.dart';
import 'answered_surveys_screen.dart';
import 'surveys_models.dart';
import 'surveys_repository.dart';

/// Surveys the signed-in respondent is eligible for.
class EligibleSurveysScreen extends StatefulWidget {
  const EligibleSurveysScreen({
    super.key,
    required this.authRepository,
    required this.surveysRepository,
    required this.profileRepository,
    required this.answerRepository,
    required this.user,
    this.invitationRepository,
    this.today,
    this.notificationSeenStore,
  });

  final AuthRepository authRepository;
  final SurveysRepository surveysRepository;
  final ProfileRepository profileRepository;
  final AnswerRepository answerRepository;
  final AppUser user;

  /// FR-10: null means no invitation behaviour.
  final InvitationRepository? invitationRepository;

  /// The current date for "New this week"; tests fix it, the app uses the device's.
  final DateTime Function()? today;

  /// FR-20: null uses [NotificationSeenStore.instance].
  final NotificationSeenStore? notificationSeenStore;

  @override
  State<EligibleSurveysScreen> createState() => _EligibleSurveysScreenState();
}

/// The items of the app bar's account menu.
enum _AccountAction { profile, answered, logout }

/// The FR-08 chips; exactly one is selected.
enum _ListFilter {
  all('All'),
  underFive('Under 5 min'),
  newThisWeek('New this week');

  const _ListFilter(this.label);

  final String label;
}

class _EligibleSurveysScreenState extends State<EligibleSurveysScreen> {
  static const int _shortMinutes = 5;
  static const int _weekDays = 7;

  late Future<List<EligibleSurvey>> _surveys;
  bool _loggingOut = false;
  final TextEditingController _search = TextEditingController();
  _ListFilter _filter = _ListFilter.all;

  /// FR-20: the notification keys already seen; null until read.
  Set<String>? _seen;

  NotificationSeenStore get _seenStore =>
      widget.notificationSeenStore ?? NotificationSeenStore.instance;

  DateTime Function() get _now => widget.today ?? DateTime.now;

  @override
  void initState() {
    super.initState();
    _surveys = _fetch();
    _readSeen();
    if (widget.invitationRepository != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _runInvitation());
    }
  }

  /// FR-10: opens a waiting invitation above this list, once.
  Future<void> _runInvitation() async {
    if (!mounted) return;
    final flow = InvitationFlow(
      invitations: widget.invitationRepository!,
      answers: widget.answerRepository,
      profileScreen: (inviteNotice, onSaved) => ProfileScreen(
        authRepository: widget.authRepository,
        surveysRepository: widget.surveysRepository,
        profileRepository: widget.profileRepository,
        answerRepository: widget.answerRepository,
        invitationRepository: widget.invitationRepository,
        inviteNotice: inviteNotice,
        onSaved: onSaved,
      ),
      onSessionExpired: () {
        // The list may already be on its way to log-in after its own 401.
        if (mounted && (ModalRoute.of(context)?.isActive ?? false)) {
          _openLogin(notice: 'Your session ended. Please log in again.');
        }
      },
    );
    final opened = await flow.run(context);
    if (opened && mounted && (ModalRoute.of(context)?.isCurrent ?? false)) {
      _retry();
    }
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  Future<void> _readSeen() async {
    final seen = await _seenStore.read(widget.user.id);
    if (mounted) setState(() => _seen = seen);
  }

  /// FR-20: opens the notification centre with the loaded list, then
  /// redraws the badge from the seen set it saved.
  Future<void> _openNotifications(List<EligibleSurvey>? surveys) async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => NotificationsScreen(
          surveysRepository: widget.surveysRepository,
          answerRepository: widget.answerRepository,
          seenStore: _seenStore,
          userId: widget.user.id,
          today: _now,
          initialSurveys: surveys,
          onSessionExpired: () =>
              _openLogin(notice: 'Your session ended. Please log in again.'),
        ),
      ),
    );
    if (mounted) await _readSeen();
  }

  /// The surveys passing the search text and the chip, in the server's order.
  List<EligibleSurvey> _visible(List<EligibleSurvey> surveys) {
    final query = _search.text.trim().toLowerCase();
    final now = _now();
    final today = DateTime(now.year, now.month, now.day);
    final weekStart = DateTime(now.year, now.month, now.day - (_weekDays - 1));

    bool passesChip(EligibleSurvey survey) {
      switch (_filter) {
        case _ListFilter.all:
          return true;
        case _ListFilter.underFive:
          return survey.expectedMinutes < _shortMinutes;
        case _ListFilter.newThisWeek:
          final published = survey.publishedOn;
          return published != null &&
              !published.isBefore(weekStart) &&
              !published.isAfter(today);
      }
    }

    return [
      for (final survey in surveys)
        if ((query.isEmpty ||
                survey.title.toLowerCase().contains(query) ||
                survey.description.toLowerCase().contains(query)) &&
            passesChip(survey))
          survey,
    ];
  }

  void _clearSearch() {
    setState(() {
      _search.clear();
      _filter = _ListFilter.all;
    });
  }

  Future<List<EligibleSurvey>> _fetch() async {
    try {
      return await widget.surveysRepository.eligibleSurveys();
    } on SessionExpiredException {
      if (mounted) {
        _openLogin(notice: 'Your session ended. Please log in again.');
      }
      return const [];
    }
  }

  void _retry() {
    final next = _fetch();
    setState(() {
      _surveys = next;
    });
  }

  Future<void> _refresh() async {
    final next = _fetch();
    setState(() {
      _surveys = next;
    });
    try {
      await next;
    } on ApiException {
      // The error state shows the failure; the indicator just stops.
    }
  }

  /// Asks first, because logging in again needs the email and password.
  Future<void> _confirmLogout() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Log out?'),
        content: const Text(
          'You will need your email and password to log in again.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            style: TextButton.styleFrom(foregroundColor: SsColors.danger),
            child: const Text('Log out'),
          ),
        ],
      ),
    );
    if (confirmed == true && mounted) await _logout();
  }

  Future<void> _logout() async {
    setState(() => _loggingOut = true);
    await widget.authRepository.logout();
    if (mounted) {
      _openLogin();
    }
  }

  /// Profile edits change which surveys match, so the list reloads on return.
  Future<void> _openProfile() async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => ProfileScreen(
          authRepository: widget.authRepository,
          surveysRepository: widget.surveysRepository,
          profileRepository: widget.profileRepository,
          answerRepository: widget.answerRepository,
          invitationRepository: widget.invitationRepository,
        ),
      ),
    );
    if (mounted) _retry();
  }

  /// Read-only history, so the list does not reload on return.
  void _openAnswered() {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => AnsweredSurveysScreen(
          surveysRepository: widget.surveysRepository,
          onSessionExpired: () =>
              _openLogin(notice: 'Your session ended. Please log in again.'),
        ),
      ),
    );
  }

  /// M2: the start screen the tapped card grows into.
  Widget _startScreen(EligibleSurvey survey) {
    return SurveyStartScreen(
      answerRepository: widget.answerRepository,
      surveyId: survey.id,
      onSessionExpired: () =>
          _openLogin(notice: 'Your session ended. Please log in again.'),
    );
  }

  /// An answered survey leaves the list, so it reloads on return.
  void _onSurveyClosed() {
    if (mounted && (ModalRoute.of(context)?.isCurrent ?? false)) _retry();
  }

  /// Removes every route, because the answer flow may be open above this list.
  void _openLogin({String? notice}) {
    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute<void>(
        builder: (_) => LoginScreen(
          authRepository: widget.authRepository,
          surveysRepository: widget.surveysRepository,
          profileRepository: widget.profileRepository,
          answerRepository: widget.answerRepository,
          invitationRepository: widget.invitationRepository,
          notice: notice,
        ),
      ),
      (route) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Surveys'),
        actions: [
          FutureBuilder<List<EligibleSurvey>>(
            future: _surveys,
            builder: (context, snapshot) {
              final loaded = snapshot.hasData ? snapshot.data : null;
              final seen = _seen;
              final unseen = loaded == null || seen == null
                  ? 0
                  : unseenCount(notificationsFor(loaded, dayOf(_now())), seen);
              return _NotificationBell(
                unseen: unseen,
                onPressed: _loggingOut
                    ? null
                    : () => _openNotifications(loaded),
              );
            },
          ),
          PopupMenuButton<_AccountAction>(
            tooltip: 'Account',
            enabled: !_loggingOut,
            icon: _loggingOut
                ? const SizedBox(
                    width: SsLayout.indicatorSize,
                    height: SsLayout.indicatorSize,
                    child: CircularProgressIndicator(
                      strokeWidth: SsLayout.indicatorStroke,
                      color: SsColors.surfaceRaised,
                    ),
                  )
                : const Icon(Icons.account_circle_outlined),
            onSelected: (action) {
              switch (action) {
                case _AccountAction.profile:
                  _openProfile();
                case _AccountAction.answered:
                  _openAnswered();
                case _AccountAction.logout:
                  _confirmLogout();
              }
            },
            itemBuilder: (context) => const [
              PopupMenuItem(
                value: _AccountAction.profile,
                child: ListTile(
                  leading: Icon(Icons.person_outline),
                  title: Text('Your profile'),
                ),
              ),
              PopupMenuItem(
                value: _AccountAction.answered,
                child: ListTile(
                  leading: Icon(Icons.history),
                  title: Text('Answered surveys'),
                ),
              ),
              PopupMenuDivider(),
              PopupMenuItem(
                value: _AccountAction.logout,
                child: ListTile(
                  leading: Icon(Icons.logout, color: SsColors.danger),
                  title: Text(
                    'Log out',
                    style: TextStyle(color: SsColors.danger),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
      body: Align(
        alignment: AlignmentDirectional.topCenter,
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: SsLayout.contentMaxWidth),
          child: FutureBuilder<List<EligibleSurvey>>(
            future: _surveys,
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
    AsyncSnapshot<List<EligibleSurvey>> snapshot,
  ) {
    if (snapshot.connectionState != ConnectionState.done) {
      return const CardListSkeleton(key: Key('surveys-skeleton'));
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
    final surveys = snapshot.data ?? const <EligibleSurvey>[];
    if (surveys.isEmpty) {
      return RefreshableList(
        key: const ValueKey('empty'),
        onRefresh: _refresh,
        children: [
          StateMessage(
            title: 'No surveys match your profile yet.',
            body:
                'New surveys appear here when a provider targets '
                'your age, gender and governorate. A complete '
                'profile matches more surveys.',
            action: Align(
              alignment: AlignmentDirectional.centerStart,
              child: OutlinedButton.icon(
                onPressed: _openProfile,
                icon: const Icon(Icons.account_circle_outlined),
                label: const Text('Complete your profile'),
              ),
            ),
          ),
        ],
      );
    }
    final visible = _visible(surveys);
    final duration = SsMotion.of(context, SsMotion.standard);
    return RefreshableList(
      key: const ValueKey('content'),
      onRefresh: _refresh,
      children: [
        Text(
          'Surveys that match you',
          style: Theme.of(context).textTheme.displaySmall,
        ),
        const SizedBox(height: SsSpace.s6),
        TextField(
          controller: _search,
          onChanged: (_) => setState(() {}),
          textInputAction: TextInputAction.search,
          decoration: const InputDecoration(
            hintText: 'Search surveys',
            prefixIcon: Icon(Icons.search),
          ),
        ),
        const SizedBox(height: SsSpace.s3),
        Wrap(
          spacing: SsSpace.s2,
          runSpacing: SsSpace.s2,
          children: [
            for (final filter in _ListFilter.values)
              ChoiceChip(
                label: Text(filter.label),
                selected: _filter == filter,
                onSelected: (_) => setState(() => _filter = filter),
              ),
          ],
        ),
        const SizedBox(height: SsSpace.s6),
        // M3: the results cross-fade and resize when the chip or the search
        // changes which surveys show; the field and chips stay put.
        AnimatedSize(
          duration: duration,
          curve: SsMotion.standardCurve,
          alignment: AlignmentDirectional.topCenter,
          child: AnimatedSwitcher(
            duration: duration,
            switchInCurve: SsMotion.standardCurve,
            switchOutCurve: SsMotion.standardCurve,
            layoutBuilder: topCenterLayout,
            child: Column(
              key: ValueKey(visible.map((survey) => survey.id).join(',')),
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (visible.isEmpty)
                  StateMessage(
                    title: 'No surveys match your search.',
                    action: Align(
                      alignment: AlignmentDirectional.centerStart,
                      child: OutlinedButton(
                        onPressed: _clearSearch,
                        child: const Text('Clear search'),
                      ),
                    ),
                  ),
                for (final survey in visible) ...[
                  _SurveyCard(
                    key: ValueKey(survey.id),
                    survey: survey,
                    today: dayOf(_now()),
                    openBuilder: () => _startScreen(survey),
                    onClosed: _onSurveyClosed,
                  ),
                  const SizedBox(height: SsSpace.s4),
                ],
              ],
            ),
          ),
        ),
      ],
    );
  }
}

/// The body of the "Could not load surveys" state.
String loadErrorText(Object? error) {
  if (error is ApiException) {
    return error.code == ApiException.networkError
        ? 'Cannot reach the server. Check your connection and try again.'
        : error.message;
  }
  return 'Something went wrong. Please try again.';
}

/// FR-20: the bell, with a badge of unseen notifications.
class _NotificationBell extends StatelessWidget {
  const _NotificationBell({required this.unseen, required this.onPressed});

  static const int _maxShown = 9;

  final int unseen;
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      enabled: onPressed != null,
      label: unseen > 0 ? 'Notifications, $unseen new' : 'Notifications',
      onTap: onPressed,
      excludeSemantics: true,
      child: IconButton(
        tooltip: 'Notifications',
        onPressed: onPressed,
        // M4: the badge draws its own pill so the whole pill can pop.
        icon: Badge(
          isLabelVisible: unseen > 0,
          backgroundColor: Colors.transparent,
          padding: EdgeInsets.zero,
          textColor: SsColors.ink,
          label: _BadgePop(
            count: unseen,
            child: Text(unseen > _maxShown ? '$_maxShown+' : '$unseen'),
          ),
          child: const Icon(Icons.notifications_outlined),
        ),
      ),
    );
  }
}

/// M4: the unseen badge scales in once each time its count changes.
class _BadgePop extends StatelessWidget {
  const _BadgePop({required this.count, required this.child});

  static const double _height = 16;

  final int count;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return TweenAnimationBuilder<double>(
      key: ValueKey(count),
      tween: Tween(begin: 0, end: 1),
      duration: SsMotion.of(context, SsMotion.standard),
      curve: SsMotion.emphasizedCurve,
      builder: (context, scale, child) =>
          Transform.scale(scale: scale, child: child),
      child: Container(
        height: _height,
        constraints: const BoxConstraints(minWidth: _height),
        padding: const EdgeInsetsDirectional.symmetric(horizontal: SsSpace.s1),
        alignment: Alignment.center,
        decoration: const ShapeDecoration(
          color: SsColors.accent,
          shape: StadiumBorder(),
        ),
        child: child,
      ),
    );
  }
}

/// M2: the card grows into its start screen and shrinks back on return.
class _SurveyCard extends StatelessWidget {
  const _SurveyCard({
    super.key,
    required this.survey,
    required this.today,
    required this.openBuilder,
    required this.onClosed,
  });

  static const _months = [
    'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', //
    'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
  ];

  final EligibleSurvey survey;

  /// The phone's day, at midnight.
  final DateTime today;

  /// The screen the card opens into.
  final Widget Function() openBuilder;

  /// Called once the opened screen is popped.
  final VoidCallback onClosed;

  /// " · Closes today", " · Closes tomorrow" or " · Closes 30 Nov" when the
  /// survey has a closing date (FR-11), else ''.
  String _closesSuffix(DateTime? closesOn) {
    if (closesOn == null) return '';
    return switch (daysBetween(today, closesOn)) {
      0 => ' · Closes today',
      1 => ' · Closes tomorrow',
      _ => ' · Closes ${closesOn.day} ${_months[closesOn.month - 1]}',
    };
  }

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;
    final count = survey.questionCount;

    // Not tappable itself: the one InkWell below opens it, so the card stays
    // one button for screen readers.
    return OpenContainer<void>(
      tappable: false,
      transitionDuration: SsMotion.of(context, SsMotion.standard),
      closedElevation: 0,
      openElevation: 0,
      closedColor: SsColors.surfaceRaised,
      middleColor: SsColors.surfaceRaised,
      openColor: SsColors.surface,
      closedShape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(SsRadius.md)),
        side: BorderSide(color: SsColors.line),
      ),
      onClosed: (_) => onClosed(),
      openBuilder: (context, _) => openBuilder(),
      closedBuilder: (context, open) => Semantics(
        button: true,
        child: InkWell(
          onTap: open,
          child: Padding(
            padding: const EdgeInsetsDirectional.all(SsSpace.s4),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(survey.title, style: textTheme.titleMedium),
                      if (survey.description.isNotEmpty) ...[
                        const SizedBox(height: SsSpace.s1),
                        Text(
                          survey.description,
                          style: textTheme.bodyMedium?.copyWith(
                            color: SsColors.inkMuted,
                          ),
                        ),
                      ],
                      const SizedBox(height: SsSpace.s2),
                      Text(
                        '${count == 1 ? '1 question' : '$count questions'}'
                        ' · About ${survey.expectedMinutes} min'
                        '${_closesSuffix(survey.closesOn)}',
                        style: textTheme.bodySmall?.copyWith(
                          color: SsColors.inkMuted,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: SsSpace.s2),
                const Icon(Icons.chevron_right, color: SsColors.inkMuted),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

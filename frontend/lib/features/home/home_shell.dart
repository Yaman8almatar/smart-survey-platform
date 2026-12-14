import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../../core/notification_seen_store.dart';
import '../../theme/tokens.dart';
import '../answer/answer_repository.dart';
import '../auth/auth_models.dart';
import '../auth/auth_repository.dart';
import '../auth/login_screen.dart';
import '../invitations/invitation_repository.dart';
import '../notifications/notification_rules.dart';
import '../notifications/notifications_screen.dart';
import '../profile/profile_repository.dart';
import '../profile/profile_screen.dart';
import '../surveys/answered_surveys_screen.dart';
import '../surveys/eligible_surveys_screen.dart';
import '../surveys/surveys_models.dart';
import '../surveys/surveys_repository.dart';

/// Counts requests to show the survey list; [backToSurveys] adds one and the
/// home shell, when there is one, selects its Surveys tab.
final ValueNotifier<int> surveysTabRequests = ValueNotifier<int>(0);

/// The four places of the signed-in app.
enum _Tab { surveys, answered, notifications, profile }

/// The signed-in app: the survey list, answered surveys, notifications and
/// the profile, one tab each, under a bottom navigation bar.
class HomeShell extends StatefulWidget {
  const HomeShell({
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

  /// The current date; tests fix it, the app uses the device date.
  final DateTime Function()? today;

  /// FR-20: null uses [NotificationSeenStore.instance].
  final NotificationSeenStore? notificationSeenStore;

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  _Tab _tab = _Tab.surveys;

  /// Bumped to make the survey list load again.
  final ValueNotifier<int> _reloadList = ValueNotifier<int>(0);

  /// Each visit to a fresh tab gets a new key, so it loads again.
  int _visit = 0;

  /// The tab widgets, built once: the kept tabs on their first visit, the
  /// fresh tabs once per visit.
  Widget? _surveysTab;
  Widget? _profileTab;
  Widget? _freshTab;

  /// FR-20: the list the Surveys tab loaded and the keys already seen.
  List<EligibleSurvey>? _loaded;
  Set<String>? _seen;

  NotificationSeenStore get _seenStore =>
      widget.notificationSeenStore ?? NotificationSeenStore.instance;

  DateTime Function() get _now => widget.today ?? DateTime.now;

  @override
  void initState() {
    super.initState();
    _surveysTab = _buildSurveysTab();
    _readSeen();
    surveysTabRequests.addListener(_onSurveysRequested);
  }

  @override
  void dispose() {
    surveysTabRequests.removeListener(_onSurveysRequested);
    _reloadList.dispose();
    super.dispose();
  }

  Future<void> _readSeen() async {
    final seen = await _seenStore.read(widget.user.id);
    if (!mounted) return;
    final current = _seen;
    if (current != null && setEquals(current, seen)) return;
    setState(() => _seen = seen);
  }

  void _onSurveysLoaded(List<EligibleSurvey>? surveys) {
    if (mounted) setState(() => _loaded = surveys);
  }

  /// B6: back to the list, which loads again unless it was already showing.
  void _onSurveysRequested() {
    if (!mounted) return;
    final wasShowing = _tab == _Tab.surveys;
    _select(_Tab.surveys);
    if (!wasShowing) _reloadList.value++;
  }

  void _select(_Tab tab) {
    if (tab == _tab) return;
    setState(() {
      _tab = tab;
      switch (tab) {
        case _Tab.surveys:
          _freshTab = null;
        case _Tab.answered:
          _freshTab = _buildAnsweredTab();
        case _Tab.notifications:
          _freshTab = _buildNotificationsTab();
        case _Tab.profile:
          _freshTab = null;
          _profileTab ??= _buildProfileTab();
      }
    });
  }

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

  void _sessionEnded() =>
      _openLogin(notice: 'Your session ended. Please log in again.');

  Widget _buildSurveysTab() {
    return EligibleSurveysScreen(
      authRepository: widget.authRepository,
      surveysRepository: widget.surveysRepository,
      profileRepository: widget.profileRepository,
      answerRepository: widget.answerRepository,
      invitationRepository: widget.invitationRepository,
      user: widget.user,
      today: widget.today,
      onSurveysLoaded: _onSurveysLoaded,
      reload: _reloadList,
      onOpenProfile: () => _select(_Tab.profile),
    );
  }

  Widget _buildAnsweredTab() {
    return AnsweredSurveysScreen(
      key: ValueKey(++_visit),
      surveysRepository: widget.surveysRepository,
      onSessionExpired: _sessionEnded,
      onShowSurveys: () => _select(_Tab.surveys),
    );
  }

  Widget _buildNotificationsTab() {
    return NotificationsScreen(
      key: ValueKey(++_visit),
      surveysRepository: widget.surveysRepository,
      answerRepository: widget.answerRepository,
      seenStore: _seenStore,
      userId: widget.user.id,
      today: _now,
      initialSurveys: _loaded,
      onSessionExpired: _sessionEnded,
      onSeenSaved: _readSeen,
      surveysRequests: surveysTabRequests,
    );
  }

  Widget _buildProfileTab() {
    return ProfileScreen(
      authRepository: widget.authRepository,
      surveysRepository: widget.surveysRepository,
      profileRepository: widget.profileRepository,
      answerRepository: widget.answerRepository,
      invitationRepository: widget.invitationRepository,
      leaveGuard: false,
      appBarActions: [
        _LogOutButton(
          authRepository: widget.authRepository,
          onLoggedOut: _openLogin,
        ),
      ],
      onSaved: () async {
        _reloadList.value++;
      },
    );
  }

  int get _unseen {
    final loaded = _loaded;
    final seen = _seen;
    if (loaded == null || seen == null) return 0;
    return unseenCount(notificationsFor(loaded, dayOf(_now())), seen);
  }

  @override
  Widget build(BuildContext context) {
    const empty = SizedBox.shrink();
    final fresh = _freshTab ?? empty;
    return PopScope(
      canPop: _tab == _Tab.surveys,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _select(_Tab.surveys);
      },
      child: Scaffold(
        body: IndexedStack(
          index: _tab.index,
          sizing: StackFit.expand,
          children: [
            _surveysTab ?? empty,
            if (_tab == _Tab.answered) fresh else empty,
            if (_tab == _Tab.notifications) fresh else empty,
            _profileTab ?? empty,
          ],
        ),
        bottomNavigationBar: NavigationBar(
          selectedIndex: _tab.index,
          onDestinationSelected: (index) => _select(_Tab.values[index]),
          destinations: [
            _Destination(
              label: 'Surveys',
              onTap: () => _select(_Tab.surveys),
              child: const NavigationDestination(
                icon: Icon(Icons.list_alt_outlined),
                selectedIcon: Icon(Icons.list_alt),
                label: 'Surveys',
              ),
            ),
            _Destination(
              label: 'Answered',
              onTap: () => _select(_Tab.answered),
              child: const NavigationDestination(
                icon: Icon(Icons.history),
                label: 'Answered',
              ),
            ),
            _Destination(
              label: _unseen > 0
                  ? 'Notifications, $_unseen new'
                  : 'Notifications',
              onTap: () => _select(_Tab.notifications),
              child: NavigationDestination(
                icon: _UnseenBadge(
                  unseen: _unseen,
                  icon: Icons.notifications_outlined,
                ),
                selectedIcon: _UnseenBadge(
                  unseen: _unseen,
                  icon: Icons.notifications,
                ),
                label: 'Notifications',
              ),
            ),
            _Destination(
              label: 'Profile',
              onTap: () => _select(_Tab.profile),
              child: const NavigationDestination(
                icon: Icon(Icons.person_outline),
                selectedIcon: Icon(Icons.person),
                label: 'Profile',
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// One button for screen readers, with [label] as its whole label.
class _Destination extends StatelessWidget {
  const _Destination({
    required this.label,
    required this.onTap,
    required this.child,
  });

  final String label;
  final VoidCallback onTap;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: label,
      onTap: onTap,
      excludeSemantics: true,
      child: child,
    );
  }
}

/// FR-20: the notifications icon, with a badge of unseen notifications.
class _UnseenBadge extends StatelessWidget {
  const _UnseenBadge({required this.unseen, required this.icon});

  static const int _maxShown = 9;

  final int unseen;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    // M4: the badge draws its own pill so the whole pill can pop.
    return Badge(
      isLabelVisible: unseen > 0,
      backgroundColor: Colors.transparent,
      padding: EdgeInsets.zero,
      textColor: SsColors.ink,
      label: _BadgePop(
        count: unseen,
        child: Text(unseen > _maxShown ? '$_maxShown+' : '$unseen'),
      ),
      child: Icon(icon),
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

/// B3: logs out after asking, and shows progress while the request waits.
class _LogOutButton extends StatefulWidget {
  const _LogOutButton({
    required this.authRepository,
    required this.onLoggedOut,
  });

  final AuthRepository authRepository;
  final VoidCallback onLoggedOut;

  @override
  State<_LogOutButton> createState() => _LogOutButtonState();
}

class _LogOutButtonState extends State<_LogOutButton> {
  bool _loggingOut = false;

  /// Asks first, because logging in again needs the email and password.
  Future<void> _confirm() async {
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
    if (confirmed != true || !mounted) return;
    setState(() => _loggingOut = true);
    await widget.authRepository.logout();
    if (mounted) widget.onLoggedOut();
  }

  @override
  Widget build(BuildContext context) {
    return IconButton(
      tooltip: 'Log out',
      onPressed: _loggingOut ? null : _confirm,
      icon: _loggingOut
          ? const SizedBox(
              width: SsLayout.indicatorSize,
              height: SsLayout.indicatorSize,
              child: CircularProgressIndicator(
                strokeWidth: SsLayout.indicatorStroke,
                color: SsColors.surfaceRaised,
              ),
            )
          : const Icon(Icons.logout),
    );
  }
}

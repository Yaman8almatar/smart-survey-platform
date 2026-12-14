import 'package:flutter/material.dart';

import 'features/answer/answer_repository.dart';
import 'features/auth/auth_repository.dart';
import 'features/auth/login_screen.dart';
import 'features/invitations/invitation_repository.dart';
import 'features/profile/profile_repository.dart';
import 'features/surveys/eligible_surveys_screen.dart';
import 'features/surveys/surveys_repository.dart';
import 'theme/app_theme.dart';
import 'theme/tokens.dart';

/// Root widget of the Smart Survey respondent app.
class SmartSurveyApp extends StatelessWidget {
  const SmartSurveyApp({
    super.key,
    required this.authRepository,
    required this.surveysRepository,
    required this.profileRepository,
    required this.answerRepository,
    this.invitationRepository,
  });

  final AuthRepository authRepository;
  final SurveysRepository surveysRepository;
  final ProfileRepository profileRepository;
  final AnswerRepository answerRepository;

  /// FR-10: null means no invitation behaviour.
  final InvitationRepository? invitationRepository;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Smart Survey',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light(),
      home: AuthGate(
        authRepository: authRepository,
        surveysRepository: surveysRepository,
        profileRepository: profileRepository,
        answerRepository: answerRepository,
        invitationRepository: invitationRepository,
      ),
    );
  }
}

/// Decides the first screen: the list for a valid stored session, else login.
class AuthGate extends StatefulWidget {
  const AuthGate({
    super.key,
    required this.authRepository,
    required this.surveysRepository,
    required this.profileRepository,
    required this.answerRepository,
    this.invitationRepository,
  });

  final AuthRepository authRepository;
  final SurveysRepository surveysRepository;
  final ProfileRepository profileRepository;
  final AnswerRepository answerRepository;

  /// FR-10: null means no invitation behaviour.
  final InvitationRepository? invitationRepository;

  @override
  State<AuthGate> createState() => _AuthGateState();
}

class _AuthGateState extends State<AuthGate> {
  late final Future<Widget> _firstScreen = _resolve();

  Future<Widget> _resolve() async {
    final auth = widget.authRepository;
    if (await auth.hasSession()) {
      try {
        final user = await auth.currentUser();
        return EligibleSurveysScreen(
          authRepository: auth,
          surveysRepository: widget.surveysRepository,
          profileRepository: widget.profileRepository,
          answerRepository: widget.answerRepository,
          invitationRepository: widget.invitationRepository,
          user: user,
        );
      } on Exception {
        // Expired, not a respondent, or server down: fall back to login.
      }
    }
    return LoginScreen(
      authRepository: auth,
      surveysRepository: widget.surveysRepository,
      profileRepository: widget.profileRepository,
      answerRepository: widget.answerRepository,
      invitationRepository: widget.invitationRepository,
    );
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<Widget>(
      future: _firstScreen,
      builder: (context, snapshot) {
        final first = snapshot.data;
        // M7: the brand splash cross-fades into the first screen.
        return AnimatedSwitcher(
          duration: SsMotion.of(context, SsMotion.standard),
          switchInCurve: SsMotion.standardCurve,
          switchOutCurve: SsMotion.standardCurve,
          child: first == null
              ? const _Splash(key: ValueKey('splash'))
              : KeyedSubtree(key: const ValueKey('first'), child: first),
        );
      },
    );
  }
}

/// M7: shown while the stored session is checked.
class _Splash extends StatelessWidget {
  const _Splash({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: SsColors.brandDeep,
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              'Smart Survey',
              textAlign: TextAlign.center,
              style: SsType.display.copyWith(color: SsColors.surfaceRaised),
            ),
            const SizedBox(height: SsSpace.s6),
            const SizedBox(
              width: SsLayout.indicatorSize,
              height: SsLayout.indicatorSize,
              child: CircularProgressIndicator(
                strokeWidth: SsLayout.indicatorStroke,
                color: SsColors.surfaceRaised,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

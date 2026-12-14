import 'package:flutter/material.dart';

import '../../core/api/api_exception.dart';
import '../answer/answer_repository.dart';
import '../answer/survey_start_screen.dart';
import 'invitation_models.dart';
import 'invitation_repository.dart';
import 'invitation_widgets.dart';

/// The copy of an answer that ends the invitation.
typedef _Message = ({IconData icon, String text});

const _Message _notValid = (
  icon: Icons.link_off,
  text: 'This invitation link is not valid.',
);

const _Message _noLongerOpen = (
  icon: Icons.lock_outline,
  text: 'This survey is no longer taking responses.',
);

/// The server messages of `not_editable`, as `ResponseService._ensure_open`
/// writes them: the only difference the API gives between these cases.
/// Any other message is [_noLongerOpen].
const Map<String, _Message> _notEditable = {
  'This survey is paused.': (
    icon: Icons.pause_circle_outline,
    text: 'This survey is paused. Try again later.',
  ),
  'This survey is not open yet.': (
    icon: Icons.schedule,
    text: 'This survey is not open yet.',
  ),
  'This survey has closed.': _noLongerOpen,
  'Responses are allowed only for published surveys.': _noLongerOpen,
};

/// The message for an answer that ends the invitation, or null to keep it.
_Message? _messageFor(ApiException error) => switch (error.code) {
  'invitation_not_found' || 'survey_not_found' => _notValid,
  'unauthorized_action' => (
    icon: Icons.block,
    text:
        "This survey is for a different group of respondents, so you can't "
        'answer it.',
  ),
  'duplicate_response' => (
    icon: Icons.check_circle_outline,
    text: 'You have already answered this survey.',
  ),
  'not_editable' => _notEditable[error.message] ?? _noLongerOpen,
  _ => null,
};

/// Builds the profile screen with its invitation banner and save callback.
typedef InviteProfileBuilder =
    Widget Function(String inviteNotice, Future<void> Function() onSaved);

/// FR-10: opens the survey of a waiting invitation, or says why it cannot.
///
/// The server decides; the app only follows its answers. Screens are pushed
/// above the survey list, so "Go to my surveys" returns to it.
class InvitationFlow {
  InvitationFlow({
    required this.invitations,
    required this.answers,
    required this.profileScreen,
    required this.onSessionExpired,
  });

  static const String profileNotice =
      'Complete your profile to open the survey you were invited to.';

  final InvitationRepository invitations;
  final AnswerRepository answers;
  final InviteProfileBuilder profileScreen;

  /// Opens log-in; the token stays for after it.
  final VoidCallback onSessionExpired;

  /// Runs once; true when it opened a screen that has now closed.
  ///
  /// A network error or another unexpected answer keeps the token and opens
  /// nothing, so the next start of the app tries again.
  Future<bool> run(BuildContext context) async {
    final navigator = Navigator.of(context);
    final token = await invitations.pending();
    if (token == null) return false;
    try {
      var invitation = await invitations.resolve(token);
      if (!invitation.profileComplete) {
        final completed = await _completeProfile(navigator, token);
        if (completed == null) return true;
        invitation = completed;
      }
      return await _checkSurvey(navigator, invitation.surveyId);
    } on SessionExpiredException {
      onSessionExpired();
      return false;
    } on ApiException catch (error) {
      if (error.code != 'invitation_not_found') return false;
      await _end(navigator, _notValid);
      return true;
    }
  }

  /// The profile screen until a save makes the profile complete.
  ///
  /// Returns the complete invitation, or null when the respondent left first.
  /// A "not valid" answer after a save throws, as the first resolve does.
  Future<Invitation?> _completeProfile(
    NavigatorState navigator,
    String token,
  ) async {
    Object? outcome;
    late final MaterialPageRoute<void> route;

    Future<void> onSaved() async {
      try {
        final again = await invitations.resolve(token);
        if (!again.profileComplete) return;
        outcome = again;
      } on SessionExpiredException {
        onSessionExpired();
        return;
      } on ApiException catch (error) {
        if (error.code != 'invitation_not_found') return;
        outcome = error;
      }
      if (route.isCurrent) navigator.pop();
    }

    route = MaterialPageRoute<void>(
      builder: (_) => profileScreen(profileNotice, onSaved),
    );
    await navigator.push(route);

    final result = outcome;
    if (result is ApiException) throw result;
    return result as Invitation?;
  }

  Future<bool> _checkSurvey(NavigatorState navigator, int surveyId) async {
    try {
      await answers.survey(surveyId);
    } on ApiException catch (error) {
      final message = _messageFor(error);
      if (message == null) return false;
      await _end(navigator, message);
      return true;
    }
    await invitations.forget();
    await navigator.push(
      MaterialPageRoute<void>(
        builder: (_) => SurveyStartScreen(
          answerRepository: answers,
          surveyId: surveyId,
          onSessionExpired: onSessionExpired,
        ),
      ),
    );
    return true;
  }

  /// Forgets the token, then shows why the survey does not open.
  Future<void> _end(NavigatorState navigator, _Message message) async {
    await invitations.forget();
    await navigator.push(
      MaterialPageRoute<void>(
        builder: (_) =>
            InvitationMessageScreen(icon: message.icon, text: message.text),
      ),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:http/http.dart' as http;

import 'app.dart';
import 'core/api/api_client.dart';
import 'core/api/api_config.dart';
import 'core/api/token_store.dart';
import 'core/device_id_store.dart';
import 'core/invite_store.dart';
import 'core/notification_seen_store.dart';
import 'features/answer/answer_repository.dart';
import 'features/auth/auth_repository.dart';
import 'features/invitations/invitation_repository.dart';
import 'features/profile/profile_repository.dart';
import 'features/surveys/surveys_repository.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // TASK-90: the design fonts are bundled in assets/google_fonts/; never fetch them.
  GoogleFonts.config.allowRuntimeFetching = false;
  final tokens = SecureTokenStore();
  final api = ApiClient(
    httpClient: http.Client(),
    tokenStore: tokens,
    baseUrl: ApiConfig.baseUrl,
  );
  final invitations = InvitationRepository(
    api: api,
    store: SecureInviteStore(),
  );
  // FR-10: keep the token of an opening `?invite=` link until it is used.
  await invitations.capture(Uri.base);
  // FR-20: the notification keys the user has seen.
  NotificationSeenStore.instance = SecureNotificationSeenStore();

  runApp(
    SmartSurveyApp(
      authRepository: AuthRepository(api: api, tokens: tokens),
      surveysRepository: SurveysRepository(api: api),
      profileRepository: ProfileRepository(api: api),
      answerRepository: AnswerRepository(
        api: api,
        deviceIds: SecureDeviceIdStore(),
      ),
      invitationRepository: invitations,
    ),
  );
}

import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:smart_survey_app/core/api/api_client.dart';
import 'package:smart_survey_app/core/api/token_store.dart';
import 'package:smart_survey_app/core/device_id_store.dart';
import 'package:smart_survey_app/core/invite_store.dart';
import 'package:smart_survey_app/features/answer/answer_repository.dart';
import 'package:smart_survey_app/features/auth/auth_repository.dart';
import 'package:smart_survey_app/features/invitations/invitation_repository.dart';
import 'package:smart_survey_app/features/profile/profile_repository.dart';
import 'package:smart_survey_app/features/surveys/surveys_repository.dart';

final Uri testBaseUrl = Uri.parse('https://api.test/api/v1/');

http.Response jsonResponse(Object? body, [int status = 200]) => http.Response(
  jsonEncode(body),
  status,
  headers: {'content-type': 'application/json'},
);

http.Response errorResponse(
  int status,
  String code,
  String message, {
  Map<String, List<String>>? fields,
}) => jsonResponse({
  'error': {'code': code, 'message': message, 'fields': ?fields},
}, status);

const Map<String, Object> respondentJson = {
  'id': 7,
  'email': 'sara@example.com',
  'name': 'Sara',
  'role': 'RESPONDENT',
};

/// The install ID [TestApi] sends by default.
const String testDeviceId = '0123456789abcdef0123456789abcdef';

/// Real client and repositories over a fake HTTP handler; no network.
class TestApi {
  TestApi(
    Future<http.Response> Function(http.Request request) handler, {
    MemoryTokenStore? tokens,
    DeviceIdStore? deviceIds,
    MemoryInviteStore? invites,
  }) : tokens = tokens ?? MemoryTokenStore(),
       deviceIds = deviceIds ?? MemoryDeviceIdStore(id: testDeviceId) {
    api = ApiClient(
      httpClient: MockClient(handler),
      tokenStore: this.tokens,
      baseUrl: testBaseUrl,
    );
    auth = AuthRepository(api: api, tokens: this.tokens);
    surveys = SurveysRepository(api: api);
    profile = ProfileRepository(api: api);
    answers = AnswerRepository(api: api, deviceIds: this.deviceIds);
    invitations = InvitationRepository(
      api: api,
      store: invites ?? MemoryInviteStore(),
    );
  }

  final MemoryTokenStore tokens;
  final DeviceIdStore deviceIds;
  late final ApiClient api;
  late final AuthRepository auth;
  late final SurveysRepository surveys;
  late final ProfileRepository profile;
  late final AnswerRepository answers;
  late final InvitationRepository invitations;
}

List<Map<String, String>> _choices(List<List<String>> pairs) => [
  for (final pair in pairs) {'code': pair[0], 'label': pair[1]},
];

/// A shortened `GET /profile/options/` body; codes keep the API order.
final Map<String, Object> profileOptionsJson = {
  'governorates': _choices([
    ['ALEPPO', 'Aleppo'],
    ['DAMASCUS', 'Damascus'],
    ['HOMS', 'Homs'],
    ['OUTSIDE_SYRIA', 'Outside Syria'],
  ]),
  'education': _choices([
    ['SECONDARY', 'Secondary school'],
    ['BACHELOR', "Bachelor's degree"],
    ['PREFER_NOT_TO_SAY', 'Prefer not to say'],
  ]),
  'occupation': _choices([
    ['STUDENT', 'Student'],
    ['PRIVATE_SECTOR', 'Private sector'],
    ['PREFER_NOT_TO_SAY', 'Prefer not to say'],
  ]),
  'marital_status': _choices([
    ['SINGLE', 'Single'],
    ['MARRIED', 'Married'],
    ['PREFER_NOT_TO_SAY', 'Prefer not to say'],
  ]),
  'interests': _choices([
    ['TECHNOLOGY', 'Technology'],
    ['EDUCATION', 'Education'],
    ['HEALTH', 'Health'],
    ['SPORTS', 'Sports'],
  ]),
};

/// `GET /me/profile/`: four of seven details, 57%.
const Map<String, Object> profileJson = {
  'age': 24,
  'gender': 'FEMALE',
  'region': 'DAMASCUS',
  'interests': ['TECHNOLOGY', 'EDUCATION', 'HEALTH'],
  'education': '',
  'occupation': '',
  'marital_status': '',
  'completion_percent': 57,
};

import '../../core/api/api_client.dart';
import '../../core/api/api_exception.dart';
import '../../core/invite_store.dart';
import 'invitation_models.dart';

/// The shape of an invitation token the server issues.
final RegExp _tokenShape = RegExp(r'^[A-Za-z0-9_-]{1,32}$');

/// The only class that keeps the invitation token and calls the invitation endpoint.
class InvitationRepository {
  InvitationRepository({required ApiClient api, required InviteStore store})
    : _api = api,
      _store = store;

  final ApiClient _api;
  final InviteStore _store;

  /// Keeps the `invite` query parameter of [url] when it has the token shape.
  Future<void> capture(Uri url) async {
    final token = url.queryParameters['invite'];
    if (token != null && _tokenShape.hasMatch(token)) {
      await _store.save(token);
    }
  }

  /// The kept token, or null when no invitation waits.
  Future<String?> pending() => _store.read();

  Future<void> forget() => _store.clear();

  Future<Invitation> resolve(String token) async {
    final json = await _api.get('invitations/${Uri.encodeComponent(token)}/');
    if (json is! Map<String, dynamic>) {
      throw const ApiException.unexpectedResponse(200);
    }
    try {
      return Invitation.fromJson(json);
    } on TypeError {
      throw const ApiException.unexpectedResponse(200);
    }
  }
}

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// FR-10: the invitation token from the opening link, kept until it is used.
///
/// Logout does not clear it, so the link still works after another log-in or
/// a registration.
abstract class InviteStore {
  Future<String?> read();
  Future<void> save(String token);
  Future<void> clear();
}

/// Keeps the token in the platform keystore (encrypted browser storage on web).
class SecureInviteStore implements InviteStore {
  SecureInviteStore([FlutterSecureStorage? storage])
    : _storage = storage ?? const FlutterSecureStorage();

  static const String _key = 'invite_token';

  final FlutterSecureStorage _storage;

  @override
  Future<String?> read() => _storage.read(key: _key);

  @override
  Future<void> save(String token) => _storage.write(key: _key, value: token);

  @override
  Future<void> clear() => _storage.delete(key: _key);
}

/// In-memory store for tests.
class MemoryInviteStore implements InviteStore {
  MemoryInviteStore({this.token});

  String? token;

  @override
  Future<String?> read() async => token;

  @override
  Future<void> save(String token) async => this.token = token;

  @override
  Future<void> clear() async => token = null;
}

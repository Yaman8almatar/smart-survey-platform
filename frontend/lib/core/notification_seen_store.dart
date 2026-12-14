import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// FR-20: the notification keys ("closing:{id}", "new:{id}") a user has seen.
abstract class NotificationSeenStore {
  /// The app's store; main.dart sets the secure one, tests keep the memory one.
  static NotificationSeenStore instance = MemoryNotificationSeenStore();

  Future<Set<String>> read(int userId);
  Future<void> save(int userId, Set<String> keys);
}

/// [keys] without those whose survey id is not in [listedIds], so the set
/// does not grow with surveys that left the list.
Set<String> keepListedKeys(Set<String> keys, Iterable<int> listedIds) {
  final ids = listedIds.map((id) => '$id').toSet();
  return {
    for (final key in keys)
      if (ids.contains(key.substring(key.indexOf(':') + 1))) key,
  };
}

/// Keeps the set in the platform keystore as a comma-separated string.
class SecureNotificationSeenStore implements NotificationSeenStore {
  SecureNotificationSeenStore([FlutterSecureStorage? storage])
    : _storage = storage ?? const FlutterSecureStorage();

  final FlutterSecureStorage _storage;

  static String keyFor(int userId) => 'notifications_seen_$userId';

  @override
  Future<Set<String>> read(int userId) async {
    final value = await _storage.read(key: keyFor(userId));
    if (value == null || value.isEmpty) return <String>{};
    return value.split(',').where((key) => key.isNotEmpty).toSet();
  }

  @override
  Future<void> save(int userId, Set<String> keys) => _storage.write(
    key: keyFor(userId),
    value: (keys.toList()..sort()).join(','),
  );
}

/// In-memory store for tests.
class MemoryNotificationSeenStore implements NotificationSeenStore {
  final Map<int, Set<String>> seen = {};

  @override
  Future<Set<String>> read(int userId) async => {...?seen[userId]};

  @override
  Future<void> save(int userId, Set<String> keys) async =>
      seen[userId] = {...keys};
}

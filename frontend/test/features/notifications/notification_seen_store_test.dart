import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smart_survey_app/core/notification_seen_store.dart';

void main() {
  setUp(() => FlutterSecureStorage.setMockInitialValues({}));

  test('the memory store round-trips a set per user', () async {
    final store = MemoryNotificationSeenStore();

    expect(await store.read(7), isEmpty);
    await store.save(7, {'new:1', 'closing:2'});

    expect(await store.read(7), {'new:1', 'closing:2'});
    expect(await store.read(8), isEmpty);
  });

  test('the secure store keeps a comma-separated string per user', () async {
    const storage = FlutterSecureStorage();
    final store = SecureNotificationSeenStore(storage);

    await store.save(7, {'new:3', 'closing:1'});

    expect(await storage.read(key: 'notifications_seen_7'), 'closing:1,new:3');
    expect(await store.read(7), {'closing:1', 'new:3'});
    expect(await store.read(8), isEmpty);
  });

  test('the secure store reads an empty string as an empty set', () async {
    FlutterSecureStorage.setMockInitialValues({'notifications_seen_7': ''});

    expect(await SecureNotificationSeenStore().read(7), isEmpty);
  });

  test('keys of surveys no longer listed are dropped', () {
    expect(
      keepListedKeys({'new:1', 'closing:2', 'new:12', 'closing:3'}, [1, 3]),
      {'new:1', 'closing:3'},
    );
  });

  test('the default instance is a memory store', () {
    expect(NotificationSeenStore.instance, isA<MemoryNotificationSeenStore>());
  });
}

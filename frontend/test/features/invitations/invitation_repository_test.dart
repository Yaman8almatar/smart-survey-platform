import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:smart_survey_app/core/api/api_exception.dart';
import 'package:smart_survey_app/core/api/token_store.dart';
import 'package:smart_survey_app/core/invite_store.dart';

import '../../support/test_api.dart';

void main() {
  group('capture', () {
    Future<String?> captured(String url) async {
      final store = MemoryInviteStore();
      final test = TestApi((request) async => jsonResponse({}), invites: store);
      await test.invitations.capture(Uri.parse(url));
      return store.token;
    }

    test('saves a valid token', () async {
      expect(
        await captured('http://localhost:5000/?invite=Ab3_x-9'),
        'Ab3_x-9',
      );
    });

    test('ignores a link without a token', () async {
      expect(await captured('http://localhost:5000/'), isNull);
    });

    test('ignores a token with other characters', () async {
      expect(await captured('http://localhost:5000/?invite=ab%2Fcd'), isNull);
      expect(await captured('http://localhost:5000/?invite=ab.cd'), isNull);
    });

    test('ignores a token of 33 characters', () async {
      expect(
        await captured('http://localhost:5000/?invite=${'a' * 33}'),
        isNull,
      );
      expect(
        await captured('http://localhost:5000/?invite=${'a' * 32}'),
        'a' * 32,
      );
    });

    test('a link without a token keeps the one already waiting', () async {
      final store = MemoryInviteStore(token: 'kept');
      final test = TestApi((request) async => jsonResponse({}), invites: store);
      await test.invitations.capture(Uri.parse('http://localhost:5000/'));
      expect(await test.invitations.pending(), 'kept');
    });
  });

  test('forget clears the waiting token', () async {
    final store = MemoryInviteStore(token: 'tok');
    final test = TestApi((request) async => jsonResponse({}), invites: store);

    await test.invitations.forget();

    expect(await test.invitations.pending(), isNull);
  });

  group('resolve', () {
    test('sends GET invitations/{token}/ with the bearer token', () async {
      late http.Request sent;
      final test = TestApi((request) async {
        sent = request;
        return jsonResponse({'survey_id': 12, 'profile_complete': true});
      }, tokens: MemoryTokenStore(access: 'acc', refresh: 'ref'));

      final invitation = await test.invitations.resolve('tok_1');

      expect(sent.method, 'GET');
      expect(sent.url.path, '/api/v1/invitations/tok_1/');
      expect(sent.headers['Authorization'], 'Bearer acc');
      expect(invitation.surveyId, 12);
      expect(invitation.profileComplete, isTrue);
    });

    test('parses an incomplete profile', () async {
      final test = TestApi(
        (request) async =>
            jsonResponse({'survey_id': 3, 'profile_complete': false}),
        tokens: MemoryTokenStore(access: 'acc', refresh: 'ref'),
      );

      final invitation = await test.invitations.resolve('tok');

      expect(invitation.surveyId, 3);
      expect(invitation.profileComplete, isFalse);
    });

    test('a 404 is an ApiException with code invitation_not_found', () async {
      final test = TestApi(
        (request) async => errorResponse(
          404,
          'invitation_not_found',
          'This invitation link is not valid.',
        ),
        tokens: MemoryTokenStore(access: 'acc', refresh: 'ref'),
      );

      await expectLater(
        test.invitations.resolve('tok'),
        throwsA(
          isA<ApiException>()
              .having((e) => e.statusCode, 'statusCode', 404)
              .having((e) => e.code, 'code', 'invitation_not_found'),
        ),
      );
    });

    test('a body that does not parse is an unexpected response', () async {
      final test = TestApi(
        (request) async => jsonResponse({'survey_id': 'twelve'}),
        tokens: MemoryTokenStore(access: 'acc', refresh: 'ref'),
      );

      await expectLater(
        test.invitations.resolve('tok'),
        throwsA(
          isA<ApiException>()
              .having(
                (e) => e.code,
                'code',
                ApiException.unexpectedResponseCode,
              )
              .having((e) => e.statusCode, 'statusCode', 200),
        ),
      );
    });
  });
}

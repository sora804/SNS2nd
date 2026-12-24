import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/api_client.dart';
import 'package:sns_app/core/api/token_refresher.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/features/auth/data/api_auth_repository.dart';

import '../../../core/fakes.dart';

// フェイクを組み合わせた ApiAuthRepository を作る
ApiAuthRepository buildRepository(
    ScriptedAdapter adapter, InMemoryTokenStorage storage) {
  final dio = Dio(BaseOptions(baseUrl: 'http://test'))
    ..httpClientAdapter = adapter;
  final refresher = TokenRefresher(
    tokenStorage: storage,
    requestRefresh: (_) async =>
        throw const AppError(AppErrorKind.unauthorized, 'x'),
    onSessionExpired: () {},
  );
  final client =
      ApiClient(dio: dio, tokenStorage: storage, tokenRefresher: refresher);
  return ApiAuthRepository(client, storage);
}

void main() {
  test('login_saves_tokens_and_sends_id_token_without_auth_header', () async {
    final adapter = ScriptedAdapter([
      const FakeResponse(200, {'access_token': 'a1', 'refresh_token': 'r1'}),
    ]);
    final storage = InMemoryTokenStorage();
    final repository = buildRepository(adapter, storage);

    final tokens = await repository.loginWithGoogle('google-id-token');

    expect(tokens.accessToken, 'a1');
    expect(storage.refreshToken, 'r1');
    expect(adapter.requests.single.data, {'id_token': 'google-id-token'});
    expect(
        adapter.requests.single.headers.containsKey('Authorization'), isFalse);
  });

  test('login_throws_unauthorized_and_saves_nothing_on_401', () async {
    final storage = InMemoryTokenStorage();
    final repository = buildRepository(
      ScriptedAdapter([errorResponse(401, 'unauthorized')]),
      storage,
    );

    await expectLater(
      repository.loginWithGoogle('bad'),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.unauthorized)),
    );
    expect(storage.accessToken, isNull);
  });

  test('login_throws_unknown_when_response_is_not_an_object', () async {
    final repository = buildRepository(
      ScriptedAdapter([
        const FakeResponse(200, ['x'])
      ]),
      InMemoryTokenStorage(),
    );

    await expectLater(
      repository.loginWithGoogle('t'),
      throwsA(
          isA<AppError>().having((e) => e.kind, 'kind', AppErrorKind.unknown)),
    );
  });

  test('logout_sends_refresh_token_and_clears_tokens', () async {
    final adapter = ScriptedAdapter([const FakeResponse(204, null)]);
    final storage = InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1');

    await buildRepository(adapter, storage).logout();

    expect(adapter.requests.single.data, {'refresh_token': 'r1'});
    expect(storage.accessToken, isNull);
    expect(storage.refreshToken, isNull);
  });

  test('logout_clears_tokens_even_when_server_fails', () async {
    final storage = InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1');

    await buildRepository(
      ScriptedAdapter([errorResponse(404, 'not_found')]),
      storage,
    ).logout();

    expect(storage.refreshToken, isNull);
  });

  test('logout_without_refresh_token_sends_no_request', () async {
    final adapter = ScriptedAdapter([]);

    await buildRepository(adapter, InMemoryTokenStorage()).logout();

    expect(adapter.requests, isEmpty);
  });
}

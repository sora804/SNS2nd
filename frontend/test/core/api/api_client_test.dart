import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/api_client.dart';
import 'package:sns_app/core/api/api_request.dart';
import 'package:sns_app/core/api/token_pair.dart';
import 'package:sns_app/core/api/token_refresher.dart';
import 'package:sns_app/core/error/app_error.dart';

import '../fakes.dart';

const ApiRequest getMe = ApiRequest(method: 'GET', path: '/users/me');

// フェイクを組み合わせた ApiClient を作る
ApiClient buildClient(
  ScriptedAdapter adapter,
  InMemoryTokenStorage storage,
  RefreshTokenRequester requestRefresh,
) {
  final dio = Dio(BaseOptions(baseUrl: 'http://test'))
    ..httpClientAdapter = adapter;
  final refresher = TokenRefresher(
    tokenStorage: storage,
    requestRefresh: requestRefresh,
    onSessionExpired: () {},
  );
  return ApiClient(dio: dio, tokenStorage: storage, tokenRefresher: refresher);
}

Future<TokenPair> neverRefresh(String _) async =>
    throw StateError('refresh must not be called');

void main() {
  bytesTests();

  test('send_adds_bearer_header_and_returns_body', () async {
    final adapter = ScriptedAdapter([
      const FakeResponse(200, {'id': 'u1'})
    ]);
    final client = buildClient(
        adapter, InMemoryTokenStorage(accessToken: 'a1'), neverRefresh);

    final body = await client.send(getMe);

    expect(body, {'id': 'u1'});
    expect(adapter.requests.single.headers['Authorization'], 'Bearer a1');
  });

  test('send_without_auth_does_not_add_header_and_does_not_refresh_on_401',
      () async {
    final adapter = ScriptedAdapter([errorResponse(401, 'unauthorized')]);
    final client = buildClient(
        adapter, InMemoryTokenStorage(accessToken: 'a1'), neverRefresh);

    await expectLater(
      client.send(const ApiRequest(
        method: 'POST',
        path: '/auth/google',
        requiresAuth: false,
      )),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.unauthorized)),
    );
    expect(
        adapter.requests.single.headers.containsKey('Authorization'), isFalse);
  });

  test('send_refreshes_on_401_and_retries_once_with_new_token', () async {
    final adapter = ScriptedAdapter([
      errorResponse(401, 'unauthorized'),
      const FakeResponse(200, {'id': 'u1'}),
    ]);
    final storage = InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1');
    final client = buildClient(
      adapter,
      storage,
      (_) async => const TokenPair(accessToken: 'a2', refreshToken: 'r2'),
    );

    final body = await client.send(getMe);

    expect(body, {'id': 'u1'});
    expect(adapter.requests, hasLength(2));
    expect(adapter.requests.last.headers['Authorization'], 'Bearer a2');
  });

  test('send_throws_unauthorized_when_retry_also_returns_401', () async {
    final adapter = ScriptedAdapter([
      errorResponse(401, 'unauthorized'),
      errorResponse(401, 'unauthorized'),
    ]);
    final client = buildClient(
      adapter,
      InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1'),
      (_) async => const TokenPair(accessToken: 'a2', refreshToken: 'r2'),
    );

    await expectLater(
      client.send(getMe),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.unauthorized)),
    );
    expect(adapter.requests, hasLength(2));
  });

  test('send_throws_unauthorized_and_clears_tokens_when_refresh_fails',
      () async {
    final adapter = ScriptedAdapter([errorResponse(401, 'unauthorized')]);
    final storage = InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1');
    final client = buildClient(
      adapter,
      storage,
      (_) async => throw const AppError(AppErrorKind.unauthorized, 'x'),
    );

    await expectLater(
      client.send(getMe),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.unauthorized)),
    );
    expect(storage.accessToken, isNull);
    expect(adapter.requests, hasLength(1));
  });

  test('send_does_not_refresh_on_403', () async {
    final adapter = ScriptedAdapter([errorResponse(403, 'forbidden')]);
    final client = buildClient(
        adapter, InMemoryTokenStorage(accessToken: 'a1'), neverRefresh);

    await expectLater(
      client.send(getMe),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.forbidden)),
    );
  });

  test('simultaneous_401s_trigger_only_one_refresh', () async {
    final adapter = ScriptedAdapter([
      errorResponse(401, 'unauthorized'),
      errorResponse(401, 'unauthorized'),
      const FakeResponse(200, {'n': 1}),
      const FakeResponse(200, {'n': 2}),
    ]);
    var refreshCount = 0;
    final client = buildClient(
      adapter,
      InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1'),
      (_) async {
        refreshCount++;
        return const TokenPair(accessToken: 'a2', refreshToken: 'r2');
      },
    );

    await Future.wait([client.send(getMe), client.send(getMe)]);

    expect(refreshCount, 1);
  });
}

void bytesTests() {
  test('send_with_expect_bytes_returns_bytes_and_maps_error_body', () async {
    final adapter = ScriptedAdapter([
      const FakeResponse(200, {'x': 1}),
      errorResponse(404, 'not_found'),
    ]);
    final client = buildClient(
        adapter, InMemoryTokenStorage(accessToken: 'a1'), neverRefresh);
    const request =
        ApiRequest(method: 'GET', path: '/photos/p1', expectBytes: true);

    expect(await client.send(request), isA<List<int>>());
    await expectLater(
      client.send(request),
      throwsA(
          isA<AppError>().having((e) => e.kind, 'kind', AppErrorKind.notFound)),
    );
  });
}

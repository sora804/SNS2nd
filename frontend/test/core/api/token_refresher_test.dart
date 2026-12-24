import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/token_pair.dart';
import 'package:sns_app/core/api/token_refresher.dart';
import 'package:sns_app/core/error/app_error.dart';

import '../fakes.dart';

void main() {
  const newTokens = TokenPair(accessToken: 'a2', refreshToken: 'r2');

  test('refresh_saves_new_tokens_and_returns_access_token', () async {
    final storage = InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1');
    final refresher = TokenRefresher(
      tokenStorage: storage,
      requestRefresh: (_) async => newTokens,
      onSessionExpired: () {},
    );

    expect(await refresher.refresh('a1'), 'a2');
    expect(storage.refreshToken, 'r2');
  });

  test('simultaneous_refresh_calls_request_only_once', () async {
    final storage = InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1');
    final completer = Completer<TokenPair>();
    var callCount = 0;
    final refresher = TokenRefresher(
      tokenStorage: storage,
      requestRefresh: (_) {
        callCount++;
        return completer.future;
      },
      onSessionExpired: () {},
    );

    final first = refresher.refresh('a1');
    final second = refresher.refresh('a1');
    completer.complete(newTokens);

    expect(await first, 'a2');
    expect(await second, 'a2');
    expect(callCount, 1);
  });

  test('refresh_skips_request_when_token_already_replaced', () async {
    final storage = InMemoryTokenStorage(accessToken: 'a2', refreshToken: 'r2');
    var callCount = 0;
    final refresher = TokenRefresher(
      tokenStorage: storage,
      requestRefresh: (_) async {
        callCount++;
        return newTokens;
      },
      onSessionExpired: () {},
    );

    expect(await refresher.refresh('a1'), 'a2');
    expect(callCount, 0);
  });

  test('refresh_clears_tokens_and_notifies_when_refresh_token_missing',
      () async {
    final storage = InMemoryTokenStorage(accessToken: 'a1');
    var expired = false;
    final refresher = TokenRefresher(
      tokenStorage: storage,
      requestRefresh: (_) async => newTokens,
      onSessionExpired: () => expired = true,
    );

    await expectLater(
      refresher.refresh('a1'),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.unauthorized)),
    );
    expect(expired, isTrue);
    expect(storage.accessToken, isNull);
  });

  test('refresh_clears_tokens_and_notifies_when_server_returns_unauthorized',
      () async {
    final storage = InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1');
    var expired = false;
    final refresher = TokenRefresher(
      tokenStorage: storage,
      requestRefresh: (_) async =>
          throw const AppError(AppErrorKind.unauthorized, 'x'),
      onSessionExpired: () => expired = true,
    );

    await expectLater(
      refresher.refresh('a1'),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.unauthorized)),
    );
    expect(expired, isTrue);
    expect(storage.refreshToken, isNull);
  });

  test('refresh_keeps_tokens_on_network_error', () async {
    final storage = InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1');
    var expired = false;
    final refresher = TokenRefresher(
      tokenStorage: storage,
      requestRefresh: (_) async =>
          throw const AppError(AppErrorKind.network, 'x'),
      onSessionExpired: () => expired = true,
    );

    await expectLater(
      refresher.refresh('a1'),
      throwsA(
          isA<AppError>().having((e) => e.kind, 'kind', AppErrorKind.network)),
    );
    expect(expired, isFalse);
    expect(storage.refreshToken, 'r1');
  });

  test('refresh_can_run_again_after_previous_one_finished', () async {
    final storage = InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1');
    var callCount = 0;
    final refresher = TokenRefresher(
      tokenStorage: storage,
      requestRefresh: (_) async {
        callCount++;
        return TokenPair(
            accessToken: 'a${callCount + 1}',
            refreshToken: 'r${callCount + 1}');
      },
      onSessionExpired: () {},
    );

    await refresher.refresh('a1');
    await refresher.refresh('a2');
    expect(callCount, 2);
  });
}

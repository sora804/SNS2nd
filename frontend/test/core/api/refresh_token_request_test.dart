import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/refresh_token_request.dart';
import 'package:sns_app/core/error/app_error.dart';

import '../fakes.dart';

void main() {
  test('request_returns_token_pair_on_success', () async {
    final adapter = ScriptedAdapter([
      const FakeResponse(200, {'access_token': 'a2', 'refresh_token': 'r2'}),
    ]);
    final dio = Dio()..httpClientAdapter = adapter;

    final tokens = await requestTokenRefresh(dio, 'r1');

    expect(tokens.accessToken, 'a2');
    expect(tokens.refreshToken, 'r2');
    expect(adapter.requests.single.data, {'refresh_token': 'r1'});
  });

  test('request_throws_unauthorized_on_401', () async {
    final dio = Dio()
      ..httpClientAdapter =
          ScriptedAdapter([errorResponse(401, 'unauthorized')]);

    await expectLater(
      requestTokenRefresh(dio, 'r1'),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.unauthorized)),
    );
  });

  test('request_throws_unknown_on_malformed_success_body', () async {
    final dio = Dio()
      ..httpClientAdapter = ScriptedAdapter([
        const FakeResponse(200, {'x': 1})
      ]);

    await expectLater(
      requestTokenRefresh(dio, 'r1'),
      throwsA(
          isA<AppError>().having((e) => e.kind, 'kind', AppErrorKind.unknown)),
    );
  });
}

import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/features/users/data/api_user_repository.dart';
import 'package:sns_app/features/users/domain/user.dart';

import '../../../core/fakes.dart';

ApiUserRepository build(ScriptedAdapter adapter) =>
    ApiUserRepository(buildTestApiClient(adapter));

void main() {
  test('get_me_parses_user', () async {
    final adapter = ScriptedAdapter([FakeResponse(200, userJson('u1'))]);

    final user = await build(adapter).getMe();

    expect(user.id, 'u1');
    expect(user.displayName, 'Taro');
    expect(user.createdAt, DateTime.utc(2026, 1, 1));
    expect(adapter.requests.single.path, '/users/me');
  });

  test('get_user_throws_not_found_on_404', () async {
    final repository =
        build(ScriptedAdapter([errorResponse(404, 'not_found')]));

    await expectLater(
      repository.getUser('nobody'),
      throwsA(
          isA<AppError>().having((e) => e.kind, 'kind', AppErrorKind.notFound)),
    );
  });

  test('update_profile_sends_only_given_fields', () async {
    final adapter =
        ScriptedAdapter([FakeResponse(200, userJson('u1', name: 'New'))]);

    final user = await build(adapter)
        .updateProfile(const ProfileInput(displayName: 'New'));

    expect(user.displayName, 'New');
    expect(adapter.requests.single.method, 'PATCH');
    expect(adapter.requests.single.data, {'display_name': 'New'});
  });

  test('update_profile_throws_invalid_input_on_422', () async {
    final repository =
        build(ScriptedAdapter([errorResponse(422, 'invalid_input')]));

    await expectLater(
      repository.updateProfile(const ProfileInput(displayName: '')),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.invalidInput)),
    );
  });

  test('get_user_throws_unknown_when_body_is_not_object', () async {
    final repository = build(ScriptedAdapter([
      const FakeResponse(200, ['x'])
    ]));

    await expectLater(
      repository.getUser('u1'),
      throwsA(
          isA<AppError>().having((e) => e.kind, 'kind', AppErrorKind.unknown)),
    );
  });
}

import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/page_query.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/features/follows/data/api_follow_repository.dart';

import '../../../core/fakes.dart';

ApiFollowRepository build(ScriptedAdapter adapter) =>
    ApiFollowRepository(buildTestApiClient(adapter));

void main() {
  test('follow_uses_put_and_unfollow_uses_delete', () async {
    final adapter = ScriptedAdapter(
        [const FakeResponse(204, null), const FakeResponse(204, null)]);
    final repository = build(adapter);

    await repository.follow('u2');
    await repository.unfollow('u2');

    expect(adapter.requests.map((r) => r.method), ['PUT', 'DELETE']);
    expect(adapter.requests.first.path, '/users/u2/follow');
  });

  test('follow_throws_invalid_input_when_following_self', () async {
    final repository =
        build(ScriptedAdapter([errorResponse(422, 'invalid_input')]));

    await expectLater(
      repository.follow('me'),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.invalidInput)),
    );
  });

  test('follow_throws_not_found_when_target_missing', () async {
    final repository =
        build(ScriptedAdapter([errorResponse(404, 'not_found')]));

    await expectLater(
      repository.follow('nobody'),
      throwsA(
          isA<AppError>().having((e) => e.kind, 'kind', AppErrorKind.notFound)),
    );
  });

  test('list_following_and_followers_use_their_paths', () async {
    final page = {
      'items': [userJson('u2')],
      'next_cursor': null
    };
    final adapter =
        ScriptedAdapter([FakeResponse(200, page), FakeResponse(200, page)]);
    final repository = build(adapter);

    final following = await repository.listFollowing('u1', const PageQuery());
    await repository.listFollowers('u1', const PageQuery());

    expect(following.items.single.id, 'u2');
    expect(adapter.requests.map((r) => r.path),
        ['/users/u1/following', '/users/u1/followers']);
  });
}

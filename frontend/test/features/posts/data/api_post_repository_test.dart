import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/page_query.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/features/posts/data/api_post_repository.dart';
import 'package:sns_app/features/posts/domain/post.dart';

import '../../../core/fakes.dart';

ApiPostRepository build(ScriptedAdapter adapter) =>
    ApiPostRepository(buildTestApiClient(adapter));

void main() {
  test('get_timeline_parses_posts_and_sends_cursor', () async {
    final adapter = ScriptedAdapter([
      FakeResponse(200, {
        'items': [postJson('p1')],
        'next_cursor': 'c2'
      }),
    ]);

    final page =
        await build(adapter).getTimeline(const PageQuery(cursor: 'c1'));

    expect(page.items.single.id, 'p1');
    expect(page.items.single.author.displayName, 'Taro');
    expect(page.nextCursor, 'c2');
    expect(adapter.requests.single.path, '/timeline');
    expect(adapter.requests.single.queryParameters['cursor'], 'c1');
  });

  test('create_post_sends_body_and_parent_id', () async {
    final adapter = ScriptedAdapter([FakeResponse(201, postJson('p2'))]);

    final post = await build(adapter)
        .createPost(const PostInput(body: 'hi', parentId: 'p1'));

    expect(post.id, 'p2');
    expect(adapter.requests.single.data, {'body': 'hi', 'parent_id': 'p1'});
  });

  test('create_post_throws_invalid_input_on_422', () async {
    final repository =
        build(ScriptedAdapter([errorResponse(422, 'invalid_input')]));

    await expectLater(
      repository.createPost(const PostInput(body: '')),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.invalidInput)),
    );
  });

  test('delete_post_throws_deletion_expired_on_409', () async {
    final repository =
        build(ScriptedAdapter([errorResponse(409, 'deletion_expired')]));

    await expectLater(
      repository.deletePost('p1'),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.deletionExpired)),
    );
  });

  test('reaction_uses_put_and_delete', () async {
    final adapter = ScriptedAdapter(
        [const FakeResponse(204, null), const FakeResponse(204, null)]);
    final repository = build(adapter);

    await repository.setReaction('p1');
    await repository.removeReaction('p1');

    expect(adapter.requests.map((r) => r.method), ['PUT', 'DELETE']);
    expect(adapter.requests.first.path, '/posts/p1/reaction');
  });

  test('upload_photo_returns_photo_id', () async {
    final directory = Directory.systemTemp.createTempSync();
    addTearDown(() => directory.deleteSync(recursive: true));
    final file = File('${directory.path}/a.png')..writeAsBytesSync([1, 2, 3]);
    final adapter = ScriptedAdapter([
      const FakeResponse(201, {'photo_id': 'ph1'})
    ]);

    final photoId =
        await build(adapter).uploadPhoto(PhotoInput(path: file.path));

    expect(photoId, 'ph1');
    expect(adapter.requests.single.path, '/photos');
  });

  test('upload_photo_throws_invalid_input_on_422', () async {
    final directory = Directory.systemTemp.createTempSync();
    addTearDown(() => directory.deleteSync(recursive: true));
    final file = File('${directory.path}/a.txt')..writeAsBytesSync([1]);
    final repository =
        build(ScriptedAdapter([errorResponse(422, 'invalid_input')]));

    await expectLater(
      repository.uploadPhoto(PhotoInput(path: file.path)),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.invalidInput)),
    );
  });

  test('fetch_photo_returns_bytes', () async {
    final adapter = ScriptedAdapter([
      const FakeResponse(200, {'x': 1})
    ]);

    final bytes = await build(adapter).fetchPhoto('ph1');

    expect(bytes, isNotEmpty);
    expect(adapter.requests.single.path, '/photos/ph1');
  });
}

import 'dart:typed_data';

import 'package:sns_app/core/api/page_query.dart';
import 'package:sns_app/core/api/page_result.dart';
import 'package:sns_app/features/posts/domain/post.dart';
import 'package:sns_app/features/posts/domain/post_repository.dart';
import 'package:sns_app/features/users/domain/user.dart';

User makeUser(String id) =>
    User(id: id, displayName: 'user-$id', createdAt: DateTime.utc(2026, 1, 1));

Post makePost(String id,
    {String authorId = 'u1',
    bool reacted = false,
    int count = 2,
    DateTime? createdAt}) {
  return Post(
    id: id,
    author: makeUser(authorId),
    body: 'body-$id',
    reactionCount: count,
    myReaction: reacted,
    createdAt: createdAt ?? DateTime.utc(2026, 1, 1),
  );
}

// 投稿リポジトリのフェイク。pages を呼ばれた順に返し、error があれば該当操作で投げる
class FakePostRepository implements PostRepository {
  FakePostRepository(
      {List<PageResult<Post>>? pages,
      this.error,
      this.deleteError,
      this.postToGet})
      : pages = pages ?? [const PageResult(items: [])];

  final List<PageResult<Post>> pages;
  final Object? error;
  // 削除だけを失敗させたいときに使う
  final Object? deleteError;
  final Post? postToGet;
  int pageIndex = 0;
  final List<PageQuery> queries = [];
  final List<PostInput> created = [];
  final List<String> uploadedPaths = [];
  final List<String> reactionsSet = [];
  final List<String> reactionsRemoved = [];
  final List<String> deleted = [];

  void _throwIfNeeded() {
    final failure = error;
    if (failure != null) {
      throw failure;
    }
  }

  PageResult<Post> _nextPage(PageQuery query) {
    queries.add(query);
    return pages[pageIndex++];
  }

  @override
  Future<PageResult<Post>> getTimeline(PageQuery query) async =>
      _nextPage(query);

  @override
  Future<PageResult<Post>> listReplies(String postId, PageQuery query) async =>
      _nextPage(query);

  @override
  Future<PageResult<Post>> listUserPosts(
          String userId, PageQuery query) async =>
      _nextPage(query);

  @override
  Future<Post> createPost(PostInput input) async {
    _throwIfNeeded();
    created.add(input);
    return makePost('new');
  }

  @override
  Future<Post> getPost(String postId) async {
    _throwIfNeeded();
    return postToGet ?? makePost(postId);
  }

  @override
  Future<void> deletePost(String postId) async {
    final failure = deleteError;
    if (failure != null) {
      throw failure;
    }
    deleted.add(postId);
  }

  @override
  Future<String> uploadPhoto(PhotoInput input) async {
    _throwIfNeeded();
    uploadedPaths.add(input.path);
    return 'photo-1';
  }

  @override
  Future<Uint8List> fetchPhoto(String photoId) async => Uint8List(0);

  @override
  Future<void> setReaction(String postId) async {
    _throwIfNeeded();
    reactionsSet.add(postId);
  }

  @override
  Future<void> removeReaction(String postId) async {
    _throwIfNeeded();
    reactionsRemoved.add(postId);
  }
}

class FakePhotoPicker implements PhotoPicker {
  FakePhotoPicker(this.path);

  final String? path;

  @override
  Future<String?> pickPhotoPath() async => path;
}

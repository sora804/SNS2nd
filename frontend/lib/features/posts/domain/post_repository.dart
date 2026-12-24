import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/page_query.dart';
import '../../../core/api/page_result.dart';
import 'post.dart';

// 投稿・写真・リアクション・タイムラインAPIの窓口(インターフェース)
abstract class PostRepository {
  // 投稿する。空文字や存在しない親・写真は invalidInput / notFound
  Future<Post> createPost(PostInput input);

  // 1件取得する
  Future<Post> getPost(String postId);

  // 削除する。他人のものは forbidden、24時間経過は deletionExpired
  Future<void> deletePost(String postId);

  // 写真をアップロードして photoId を返す。形式・サイズ違反は invalidInput
  Future<String> uploadPhoto(PhotoInput input);

  // 写真のバイト列を取得する
  Future<Uint8List> fetchPhoto(String photoId);

  // タイムライン(フォロー中のユーザーの投稿)
  Future<PageResult<Post>> getTimeline(PageQuery query);

  // 返信の一覧
  Future<PageResult<Post>> listReplies(String postId, PageQuery query);

  // 指定ユーザーの投稿一覧
  Future<PageResult<Post>> listUserPosts(String userId, PageQuery query);

  // リアクションを付ける(何度でも同じ結果)
  Future<void> setReaction(String postId);

  // リアクションを外す
  Future<void> removeReaction(String postId);
}

// 端末の写真を選ぶ窓口(インターフェース)
abstract class PhotoPicker {
  // 選んだ写真のパスを返す。取り消したら null
  Future<String?> pickPhotoPath();
}

// 実装は app.dart で override する
final postRepositoryProvider = Provider<PostRepository>(
  (ref) =>
      throw UnimplementedError('postRepositoryProvider must be overridden'),
);

final photoPickerProvider = Provider<PhotoPicker>(
  (ref) => throw UnimplementedError('photoPickerProvider must be overridden'),
);

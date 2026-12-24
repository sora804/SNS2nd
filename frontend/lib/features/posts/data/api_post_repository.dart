import 'dart:typed_data';

import 'package:dio/dio.dart';

import '../../../core/api/api_client.dart';
import '../../../core/api/api_request.dart';
import '../../../core/api/json_parsing.dart';
import '../../../core/api/page_query.dart';
import '../../../core/api/page_result.dart';
import '../../../core/error/app_error.dart';
import '../domain/post.dart';
import '../domain/post_repository.dart';

const String _invalidPhotoResponseMessage = 'Invalid photo response';

// 投稿系APIを呼ぶ PostRepository の実装
class ApiPostRepository implements PostRepository {
  ApiPostRepository(this._apiClient);

  final ApiClient _apiClient;

  @override
  Future<Post> createPost(PostInput input) async {
    final body = await _apiClient.send(ApiRequest(
      method: 'POST',
      path: '/posts',
      body: input.toJson(),
    ));
    return Post.fromJson(asJsonObject(body));
  }

  @override
  Future<Post> getPost(String postId) async {
    final body = await _apiClient
        .send(ApiRequest(method: 'GET', path: '/posts/$postId'));
    return Post.fromJson(asJsonObject(body));
  }

  @override
  Future<void> deletePost(String postId) async {
    await _apiClient.send(ApiRequest(method: 'DELETE', path: '/posts/$postId'));
  }

  // 写真を multipart で送り、返ってきた photo_id を返す
  // @param input PhotoInput: 端末上のファイルパス
  // @return Future<String>: photo_id
  @override
  Future<String> uploadPhoto(PhotoInput input) async {
    final form =
        FormData.fromMap({'file': await MultipartFile.fromFile(input.path)});
    final body = await _apiClient
        .send(ApiRequest(method: 'POST', path: '/photos', body: form));
    final photoId = asJsonObject(body)['photo_id'];
    if (photoId is! String) {
      throw const AppError(AppErrorKind.unknown, _invalidPhotoResponseMessage);
    }
    return photoId;
  }

  @override
  Future<Uint8List> fetchPhoto(String photoId) async {
    final body = await _apiClient.send(ApiRequest(
      method: 'GET',
      path: '/photos/$photoId',
      expectBytes: true,
    ));
    return Uint8List.fromList(body as List<int>);
  }

  @override
  Future<PageResult<Post>> getTimeline(PageQuery query) {
    return _fetchPosts('/timeline', query);
  }

  @override
  Future<PageResult<Post>> listReplies(String postId, PageQuery query) {
    return _fetchPosts('/posts/$postId/replies', query);
  }

  @override
  Future<PageResult<Post>> listUserPosts(String userId, PageQuery query) {
    return _fetchPosts('/users/$userId/posts', query);
  }

  @override
  Future<void> setReaction(String postId) async {
    await _apiClient
        .send(ApiRequest(method: 'PUT', path: '/posts/$postId/reaction'));
  }

  @override
  Future<void> removeReaction(String postId) async {
    await _apiClient
        .send(ApiRequest(method: 'DELETE', path: '/posts/$postId/reaction'));
  }

  // 投稿一覧を取得する
  // @param path String: APIのパス
  // @param query PageQuery: カーソルと件数
  // @return Future<PageResult<Post>>: 1ページ分
  Future<PageResult<Post>> _fetchPosts(String path, PageQuery query) async {
    final body = await _apiClient.send(ApiRequest(
      method: 'GET',
      path: path,
      queryParameters: query.toQueryParameters(),
    ));
    return PageResult.fromJson(body, Post.fromJson);
  }
}

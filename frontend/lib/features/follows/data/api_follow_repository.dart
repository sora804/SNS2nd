import '../../../core/api/api_client.dart';
import '../../../core/api/api_request.dart';
import '../../../core/api/page_query.dart';
import '../../../core/api/page_result.dart';
import '../../users/domain/user.dart';
import '../domain/follow_repository.dart';

// フォローAPIを呼ぶ FollowRepository の実装
class ApiFollowRepository implements FollowRepository {
  ApiFollowRepository(this._apiClient);

  final ApiClient _apiClient;

  @override
  Future<void> follow(String userId) async {
    await _apiClient
        .send(ApiRequest(method: 'PUT', path: '/users/$userId/follow'));
  }

  @override
  Future<void> unfollow(String userId) async {
    await _apiClient
        .send(ApiRequest(method: 'DELETE', path: '/users/$userId/follow'));
  }

  @override
  Future<PageResult<User>> listFollowing(String userId, PageQuery query) {
    return _fetchUsers('/users/$userId/following', query);
  }

  @override
  Future<PageResult<User>> listFollowers(String userId, PageQuery query) {
    return _fetchUsers('/users/$userId/followers', query);
  }

  // ユーザー一覧を取得する
  // @param path String: APIのパス
  // @param query PageQuery: カーソルと件数
  // @return Future<PageResult<User>>: 1ページ分
  Future<PageResult<User>> _fetchUsers(String path, PageQuery query) async {
    final body = await _apiClient.send(ApiRequest(
      method: 'GET',
      path: path,
      queryParameters: query.toQueryParameters(),
    ));
    return PageResult.fromJson(body, User.fromJson);
  }
}

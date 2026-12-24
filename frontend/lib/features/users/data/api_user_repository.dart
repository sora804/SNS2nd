import '../../../core/api/api_client.dart';
import '../../../core/api/api_request.dart';
import '../../../core/api/json_parsing.dart';
import '../domain/user.dart';
import '../domain/user_repository.dart';

// ユーザーAPIを呼ぶ UserRepository の実装
class ApiUserRepository implements UserRepository {
  ApiUserRepository(this._apiClient);

  final ApiClient _apiClient;

  @override
  Future<User> getMe() async {
    final body = await _apiClient
        .send(const ApiRequest(method: 'GET', path: '/users/me'));
    return User.fromJson(asJsonObject(body));
  }

  @override
  Future<User> getUser(String userId) async {
    final body = await _apiClient
        .send(ApiRequest(method: 'GET', path: '/users/$userId'));
    return User.fromJson(asJsonObject(body));
  }

  @override
  Future<User> updateProfile(ProfileInput input) async {
    final body = await _apiClient.send(ApiRequest(
      method: 'PATCH',
      path: '/users/me',
      body: input.toJson(),
    ));
    return User.fromJson(asJsonObject(body));
  }
}

import '../../../core/api/api_client.dart';
import '../../../core/api/api_request.dart';
import '../../../core/api/token_pair.dart';
import '../../../core/config.dart';
import '../../../core/error/app_error.dart';
import '../../../core/storage/token_storage.dart';
import '../domain/auth_repository.dart';

const String _invalidResponseMessage = 'Invalid login response';

// 認証APIを呼ぶ AuthRepository の実装
class ApiAuthRepository implements AuthRepository {
  ApiAuthRepository(this._apiClient, this._tokenStorage);

  final ApiClient _apiClient;
  final TokenStorage _tokenStorage;

  // GoogleのIDトークンでログインし、トークンを保存して返す
  // @param idToken String: GoogleのIDトークン
  // @return Future<TokenPair>: 発行されたトークンの組。失敗時は AppError
  @override
  Future<TokenPair> loginWithGoogle(String idToken) async {

    // ログインAPIを呼ぶ(ログイン前なので認証ヘッダーなし)
    final body = await _apiClient.send(ApiRequest(
      method: 'POST',
      path: googleLoginPath,
      body: {'id_token': idToken},
      requiresAuth: false,
    ));

    // レスポンスを TokenPair に変換する
    if (body is! Map<String, dynamic>) {
      throw const AppError(AppErrorKind.unknown, _invalidResponseMessage);
    }
    final tokens = TokenPair.fromJson(body);

    // 保存して返す
    await _tokenStorage.saveTokens(tokens);
    return tokens;
  }

  // サーバーでリフレッシュトークンを失効させ、端末のトークンを消す
  // @return Future<void>: なし
  @override
  Future<void> logout() async {

    // リフレッシュトークンがあればサーバーに失効を依頼する。失敗しても端末側は消す
    final refreshToken = await _tokenStorage.readRefreshToken();
    try {
      if (refreshToken != null) {
        await _apiClient.send(ApiRequest(
          method: 'POST',
          path: logoutPath,
          body: {'refresh_token': refreshToken},
        ));
      }
    } on AppError {
      // 失効に失敗してもログアウト自体は続ける(仕様: 失敗時も端末のトークンは消す)
    } finally {
      await _tokenStorage.clear();
    }
  }
}

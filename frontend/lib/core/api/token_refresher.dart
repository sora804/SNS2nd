import '../error/app_error.dart';
import '../storage/token_storage.dart';
import 'token_pair.dart';

const String _sessionExpiredMessage = 'Session expired';

// リフレッシュトークンで新しいトークンの組を取得する関数の型
typedef RefreshTokenRequester = Future<TokenPair> Function(String refreshToken);

// 401のときにトークンを更新する。同時に複数の401が来ても更新は1回にまとめる
// (更新のたびに古いリフレッシュトークンが無効になるため)
class TokenRefresher {
  TokenRefresher({
    required TokenStorage tokenStorage,
    required RefreshTokenRequester requestRefresh,
    required void Function() onSessionExpired,
  })  : _tokenStorage = tokenStorage,
        _requestRefresh = requestRefresh,
        _onSessionExpired = onSessionExpired;

  final TokenStorage _tokenStorage;
  final RefreshTokenRequester _requestRefresh;
  final void Function() _onSessionExpired;
  Future<String>? _inFlight;

  // トークンを更新して新しいアクセストークンを返す
  // @param usedAccessToken String?: 401になったリクエストで使ったアクセストークン
  // @return Future<String>: 新しいアクセストークン。更新できなければ unauthorized の AppError
  Future<String> refresh(String? usedAccessToken) {

    // 更新中なら、その結果を共有する
    final inFlight = _inFlight;
    if (inFlight != null) {
      return inFlight;
    }

    // 新しく更新を始め、終わったら進行中の記録を消す
    final started = _refreshOnce(usedAccessToken).whenComplete(() {
      _inFlight = null;
    });
    _inFlight = started;
    return started;
  }

  // 実際の更新処理
  // @param usedAccessToken String?: 401になったリクエストで使ったアクセストークン
  // @return Future<String>: 新しいアクセストークン
  Future<String> _refreshOnce(String? usedAccessToken) async {

    // 別の更新で既に入れ替わっていれば、保存済みのトークンをそのまま使う
    final currentAccessToken = await _tokenStorage.readAccessToken();
    if (currentAccessToken != null && currentAccessToken != usedAccessToken) {
      return currentAccessToken;
    }

    // リフレッシュトークンが無ければ再ログインが必要
    final refreshToken = await _tokenStorage.readRefreshToken();
    if (refreshToken == null) {
      return _expireSession();
    }

    // 更新を依頼する。401(無効・期限切れ・失効)なら再ログイン。通信失敗は保存を残して投げ直す
    final TokenPair tokens;
    try {
      tokens = await _requestRefresh(refreshToken);
    } on AppError catch (error) {
      if (error.kind == AppErrorKind.unauthorized) {
        return _expireSession();
      }
      rethrow;
    }

    // 新しいトークンを保存する
    await _tokenStorage.saveTokens(tokens);
    return tokens.accessToken;
  }

  // トークンを消してログイン画面へ戻す合図を出し、unauthorized を投げる
  // @return Never: 常に例外を投げる
  Future<Never> _expireSession() async {
    await _tokenStorage.clear();
    _onSessionExpired();
    throw const AppError(AppErrorKind.unauthorized, _sessionExpiredMessage);
  }
}

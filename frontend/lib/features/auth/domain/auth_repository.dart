import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/token_pair.dart';

// 認証APIの窓口(インターフェース)
abstract class AuthRepository {
  // GoogleのIDトークンでログインし、トークンを保存して返す。失敗時は AppError(unauthorized)
  Future<TokenPair> loginWithGoogle(String idToken);

  // ログアウトする。サーバー側の失効に失敗しても端末のトークンは必ず消す
  Future<void> logout();
}

// 実装は app.dart で override する
final authRepositoryProvider = Provider<AuthRepository>(
  (ref) =>
      throw UnimplementedError('authRepositoryProvider must be overridden'),
);

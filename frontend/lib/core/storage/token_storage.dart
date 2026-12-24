import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../api/token_pair.dart';
import '../config.dart';

// トークンの保存・取得・削除の窓口(テストでは差し替える)
abstract class TokenStorage {
  Future<String?> readAccessToken();
  Future<String?> readRefreshToken();
  Future<void> saveTokens(TokenPair tokens);
  Future<void> clear();
}

// 端末の安全な領域(flutter_secure_storage)にトークンを保存する実装
class SecureTokenStorage implements TokenStorage {
  SecureTokenStorage(this._storage);

  final FlutterSecureStorage _storage;

  @override
  Future<String?> readAccessToken() =>
      _storage.read(key: accessTokenStorageKey);

  @override
  Future<String?> readRefreshToken() =>
      _storage.read(key: refreshTokenStorageKey);

  @override
  Future<void> saveTokens(TokenPair tokens) async {
    await _storage.write(key: accessTokenStorageKey, value: tokens.accessToken);
    await _storage.write(
        key: refreshTokenStorageKey, value: tokens.refreshToken);
  }

  @override
  Future<void> clear() async {
    await _storage.delete(key: accessTokenStorageKey);
    await _storage.delete(key: refreshTokenStorageKey);
  }
}

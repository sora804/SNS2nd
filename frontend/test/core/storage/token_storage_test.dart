import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/token_pair.dart';
import 'package:sns_app/core/config.dart';
import 'package:sns_app/core/storage/token_storage.dart';

// FlutterSecureStorage のメモリ上フェイク(使うメソッドだけ実装)
class FakeSecureStorage implements FlutterSecureStorage {
  final Map<String, String> values = {};

  @override
  Future<String?> read({
    required String key,
    IOSOptions? iOptions,
    AndroidOptions? aOptions,
    LinuxOptions? lOptions,
    WebOptions? webOptions,
    MacOsOptions? mOptions,
    WindowsOptions? wOptions,
  }) async =>
      values[key];

  @override
  Future<void> write({
    required String key,
    required String? value,
    IOSOptions? iOptions,
    AndroidOptions? aOptions,
    LinuxOptions? lOptions,
    WebOptions? webOptions,
    MacOsOptions? mOptions,
    WindowsOptions? wOptions,
  }) async {
    if (value == null) {
      values.remove(key);
      return;
    }
    values[key] = value;
  }

  @override
  Future<void> delete({
    required String key,
    IOSOptions? iOptions,
    AndroidOptions? aOptions,
    LinuxOptions? lOptions,
    WebOptions? webOptions,
    MacOsOptions? mOptions,
    WindowsOptions? wOptions,
  }) async {
    values.remove(key);
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  const tokens = TokenPair(accessToken: 'a1', refreshToken: 'r1');

  test('save_then_read_returns_saved_tokens', () async {
    final storage = SecureTokenStorage(FakeSecureStorage());
    await storage.saveTokens(tokens);
    expect(await storage.readAccessToken(), 'a1');
    expect(await storage.readRefreshToken(), 'r1');
  });

  test('read_returns_null_when_nothing_saved', () async {
    final storage = SecureTokenStorage(FakeSecureStorage());
    expect(await storage.readAccessToken(), isNull);
    expect(await storage.readRefreshToken(), isNull);
  });

  test('clear_removes_both_tokens', () async {
    final fake = FakeSecureStorage();
    final storage = SecureTokenStorage(fake);
    await storage.saveTokens(tokens);
    await storage.clear();
    expect(fake.values.containsKey(accessTokenStorageKey), isFalse);
    expect(fake.values.containsKey(refreshTokenStorageKey), isFalse);
  });
}

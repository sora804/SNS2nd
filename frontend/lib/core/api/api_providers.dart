import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../session/session_notifier.dart';
import '../storage/token_storage_provider.dart';
import 'api_client.dart';
import 'base_dio.dart';
import 'refresh_token_request.dart';
import 'token_refresher.dart';

// トークン更新。更新も失敗したらログイン状態を loggedOut にする
final tokenRefresherProvider = Provider<TokenRefresher>((ref) {
  // リフレッシュAPI用は認証ヘッダーを付けない素の Dio にする
  final plainDio = createBaseDio();
  return TokenRefresher(
    tokenStorage: ref.watch(tokenStorageProvider),
    requestRefresh: (refreshToken) =>
        requestTokenRefresh(plainDio, refreshToken),
    onSessionExpired: () => ref.read(sessionProvider.notifier).markLoggedOut(),
  );
});

final apiClientProvider = Provider<ApiClient>((ref) {
  return ApiClient(
    dio: createBaseDio(),
    tokenStorage: ref.watch(tokenStorageProvider),
    tokenRefresher: ref.watch(tokenRefresherProvider),
  );
});

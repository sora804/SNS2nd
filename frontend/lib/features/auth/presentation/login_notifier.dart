import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/session/session_notifier.dart';
import '../domain/auth_repository.dart';
import '../domain/google_id_token_provider.dart';

// ログイン画面の状態(loading / data / error)を持つ
class LoginNotifier extends AutoDisposeAsyncNotifier<void> {
  @override
  Future<void> build() async {}

  // Googleログイン→APIログイン→ログイン済みへ。失敗は state のエラーに入る
  // @return Future<void>: なし
  Future<void> login() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(_loginOnce);
  }

  // 実際のログイン処理
  // @return Future<void>: なし
  Future<void> _loginOnce() async {
    // GoogleのIDトークンを得る。取り消されたら何もしない
    final idToken =
        await ref.read(googleIdTokenProviderProvider).fetchIdToken();
    if (idToken == null) {
      return;
    }

    // APIでログインし、成功したらログイン状態にする(画面遷移はルーターが行う)
    await ref.read(authRepositoryProvider).loginWithGoogle(idToken);
    ref.read(sessionProvider.notifier).markLoggedIn();
  }
}

final loginNotifierProvider =
    AsyncNotifierProvider.autoDispose<LoginNotifier, void>(LoginNotifier.new);

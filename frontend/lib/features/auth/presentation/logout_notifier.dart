import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/session/session_notifier.dart';
import '../domain/auth_repository.dart';

// ログアウト操作。完了後はログイン状態が変わり、ルーターがログイン画面へ移す
class LogoutNotifier extends AutoDisposeNotifier<void> {
  @override
  void build() {}

  // サーバーのトークンと端末のトークンを消し、ログアウト済みにする
  // @return Future<void>: なし
  Future<void> logout() async {
    await ref.read(authRepositoryProvider).logout();
    ref.read(sessionProvider.notifier).markLoggedOut();
  }
}

final logoutNotifierProvider =
    NotifierProvider.autoDispose<LogoutNotifier, void>(LogoutNotifier.new);

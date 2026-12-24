import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../storage/token_storage_provider.dart';

// ログイン状態。unknown は保存済みトークンの確認が終わるまでの間
enum SessionState { unknown, loggedOut, loggedIn }

// アプリ全体のログイン状態を持つ。401で更新も失敗したときは loggedOut にしてログイン画面へ戻す
class SessionNotifier extends Notifier<SessionState> {
  @override
  SessionState build() {
    Future.microtask(_restore);
    return SessionState.unknown;
  }

  // 保存済みのリフレッシュトークンの有無でログイン状態を復元する
  // @return Future<void>: なし
  Future<void> _restore() async {
    final refreshToken =
        await ref.read(tokenStorageProvider).readRefreshToken();
    state =
        refreshToken == null ? SessionState.loggedOut : SessionState.loggedIn;
  }

  // ログイン済みにする
  // @return void: なし
  void markLoggedIn() {
    state = SessionState.loggedIn;
  }

  // ログアウト済みにする
  // @return void: なし
  void markLoggedOut() {
    state = SessionState.loggedOut;
  }
}

final sessionProvider =
    NotifierProvider<SessionNotifier, SessionState>(SessionNotifier.new);

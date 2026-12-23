import '../config.dart';
import '../session/session_notifier.dart';

// ログイン状態と表示中のパスから、移動すべきパスを決める(移動不要なら null)
// @param session SessionState: ログイン状態
// @param location String: 今のパス
// @return String?: 移動先のパス。移動不要なら null
String? resolveRedirect(SessionState session, String location) {

  // 状態確認中は待機画面に留める
  if (session == SessionState.unknown) {
    return location == splashRoute ? null : splashRoute;
  }

  // 未ログインはログイン画面のみ(ログインしないと閲覧できない要件)
  if (session == SessionState.loggedOut) {
    return location == loginRoute ? null : loginRoute;
  }

  // ログイン済みでログイン画面や待機画面にいればホームへ
  if (location == loginRoute || location == splashRoute) {
    return homeRoute;
  }
  return null;
}

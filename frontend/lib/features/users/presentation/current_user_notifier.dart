import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/error/app_error.dart';
import '../../../core/session/session_notifier.dart';
import '../domain/user.dart';
import '../domain/user_repository.dart';

const String _notLoggedInMessage = 'Not logged in';

// ログイン中の自分の情報。ログイン状態が変わると取得し直す
class CurrentUserNotifier extends AsyncNotifier<User> {
  @override
  Future<User> build() async {
    // 未ログインのときはAPIを呼ばない
    final session = ref.watch(sessionProvider);
    if (session != SessionState.loggedIn) {
      throw const AppError(AppErrorKind.unauthorized, _notLoggedInMessage);
    }
    return ref.read(userRepositoryProvider).getMe();
  }

  // プロフィールを更新する
  // @param input ProfileInput: 更新内容
  // @return Future<AppError?>: 成功なら null、失敗ならそのエラー
  Future<AppError?> updateProfile(ProfileInput input) async {
    try {
      final user = await ref.read(userRepositoryProvider).updateProfile(input);
      state = AsyncData(user);
      return null;
    } on AppError catch (error) {
      return error;
    }
  }
}

final currentUserProvider =
    AsyncNotifierProvider<CurrentUserNotifier, User>(CurrentUserNotifier.new);

// 指定ユーザーの取得(プロフィール画面用)
final userProvider = FutureProvider.autoDispose.family<User, String>(
  (ref, userId) => ref.watch(userRepositoryProvider).getUser(userId),
);

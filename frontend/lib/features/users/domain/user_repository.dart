import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'user.dart';

// ユーザーAPIの窓口(インターフェース)
abstract class UserRepository {
  // 自分の情報を取得する
  Future<User> getMe();

  // 指定ユーザーを取得する。存在しなければ AppError(notFound)
  Future<User> getUser(String userId);

  // プロフィールを更新する。不正な入力は AppError(invalidInput)
  Future<User> updateProfile(ProfileInput input);
}

// 実装は app.dart で override する
final userRepositoryProvider = Provider<UserRepository>(
  (ref) =>
      throw UnimplementedError('userRepositoryProvider must be overridden'),
);

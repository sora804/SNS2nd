import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/page_query.dart';
import '../../../core/api/page_result.dart';
import '../../../core/error/app_error.dart';
import '../../../core/paging/paged_notifier.dart';
import '../../users/domain/user.dart';
import '../domain/follow_repository.dart';

// フォロー中の一覧(引数はユーザーID)
class FollowingListNotifier extends PagedNotifier<User, String> {
  @override
  Future<PageResult<User>> fetchPage(PageQuery query) {
    return ref.read(followRepositoryProvider).listFollowing(arg, query);
  }
}

// フォロワーの一覧(引数はユーザーID)
class FollowersListNotifier extends PagedNotifier<User, String> {
  @override
  Future<PageResult<User>> fetchPage(PageQuery query) {
    return ref.read(followRepositoryProvider).listFollowers(arg, query);
  }
}

final followingListProvider = AsyncNotifierProvider.autoDispose
    .family<FollowingListNotifier, PagedState<User>, String>(
        FollowingListNotifier.new);

final followersListProvider = AsyncNotifierProvider.autoDispose
    .family<FollowersListNotifier, PagedState<User>, String>(
        FollowersListNotifier.new);

// フォロー・フォロー解除の操作(プロフィール画面用)
class FollowActionNotifier extends Notifier<void> {
  @override
  void build() {}

  // フォローする
  // @param userId String: 相手のユーザーID
  // @return Future<AppError?>: 成功なら null、失敗ならそのエラー
  Future<AppError?> follow(String userId) async {
    try {
      await ref.read(followRepositoryProvider).follow(userId);
      return null;
    } on AppError catch (error) {
      return error;
    }
  }

  // フォローを外す
  // @param userId String: 相手のユーザーID
  // @return Future<AppError?>: 成功なら null、失敗ならそのエラー
  Future<AppError?> unfollow(String userId) async {
    try {
      await ref.read(followRepositoryProvider).unfollow(userId);
      return null;
    } on AppError catch (error) {
      return error;
    }
  }
}

final followActionProvider =
    NotifierProvider<FollowActionNotifier, void>(FollowActionNotifier.new);

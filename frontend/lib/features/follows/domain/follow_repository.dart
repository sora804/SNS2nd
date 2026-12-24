import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/page_query.dart';
import '../../../core/api/page_result.dart';
import '../../users/domain/user.dart';

// フォローAPIの窓口(インターフェース)
abstract class FollowRepository {
  // フォローする(何度でも同じ結果)。相手がいなければ notFound、自分自身は invalidInput
  Future<void> follow(String userId);

  // フォローを外す(何度でも同じ結果)
  Future<void> unfollow(String userId);

  // フォローしているユーザーの一覧
  Future<PageResult<User>> listFollowing(String userId, PageQuery query);

  // フォロワーの一覧
  Future<PageResult<User>> listFollowers(String userId, PageQuery query);
}

// 実装は app.dart で override する
final followRepositoryProvider = Provider<FollowRepository>(
  (ref) =>
      throw UnimplementedError('followRepositoryProvider must be overridden'),
);

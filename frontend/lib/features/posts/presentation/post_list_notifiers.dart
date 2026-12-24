import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/page_query.dart';
import '../../../core/api/page_result.dart';
import '../../../core/error/app_error.dart';
import '../../../core/paging/paged_notifier.dart';
import '../domain/post.dart';
import '../domain/post_repository.dart';
import '../domain/reaction_toggle.dart';

// 投稿一覧の共通部分(リアクションの付け外し)。サブクラスは fetchPage だけ実装する
abstract class PostListNotifier<A> extends PagedNotifier<Post, A> {
  // リアクションを付け外しし、成功したら一覧の該当投稿を更新する。404なら一覧から外す
  // @param post Post: 対象の投稿
  // @return Future<AppError?>: 成功なら null、失敗ならそのエラー
  Future<AppError?> toggleReaction(Post post) async {
    try {
      final updated =
          await applyReactionToggle(ref.read(postRepositoryProvider), post);
      replaceItem((item) => item.id == post.id, (_) => updated);
      return null;
    } on AppError catch (error) {
      if (error.kind == AppErrorKind.notFound) {
        removeItem((item) => item.id == post.id);
      }
      return error;
    }
  }
}

// タイムライン
class TimelineNotifier extends PostListNotifier<NoArg> {
  @override
  Future<PageResult<Post>> fetchPage(PageQuery query) {
    return ref.read(postRepositoryProvider).getTimeline(query);
  }
}

// 返信の一覧(引数は親投稿のID)
class RepliesNotifier extends PostListNotifier<String> {
  @override
  Future<PageResult<Post>> fetchPage(PageQuery query) {
    return ref.read(postRepositoryProvider).listReplies(arg, query);
  }
}

// ユーザーの投稿一覧(引数はユーザーID)
class UserPostsNotifier extends PostListNotifier<String> {
  @override
  Future<PageResult<Post>> fetchPage(PageQuery query) {
    return ref.read(postRepositoryProvider).listUserPosts(arg, query);
  }
}

final timelineProvider = AsyncNotifierProvider.autoDispose
    .family<TimelineNotifier, PagedState<Post>, NoArg>(TimelineNotifier.new);

final repliesProvider = AsyncNotifierProvider.autoDispose
    .family<RepliesNotifier, PagedState<Post>, String>(RepliesNotifier.new);

final userPostsProvider = AsyncNotifierProvider.autoDispose
    .family<UserPostsNotifier, PagedState<Post>, String>(UserPostsNotifier.new);

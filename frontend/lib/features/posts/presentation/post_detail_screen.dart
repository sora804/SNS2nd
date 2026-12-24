import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/config.dart';
import '../../../core/error/error_message.dart';
import '../../../core/rules/delete_button_rule.dart';
import '../../../core/time/now_provider.dart';
import '../../../core/widgets/error_view.dart';
import '../../users/presentation/current_user_notifier.dart';
import '../domain/post.dart';
import 'post_list_notifiers.dart';
import 'post_detail_notifier.dart';
import 'post_widgets.dart';

const String postDetailTitle = '投稿';
const String postDeleteLabel = '削除';

// 投稿詳細(スレッド)画面。上に投稿本体、下に返信の一覧
class PostDetailScreen extends ConsumerWidget {
  const PostDetailScreen({required this.postId, super.key});

  final String postId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final postState = ref.watch(postDetailProvider(postId));
    final repliesNotifier = ref.read(repliesProvider(postId).notifier);

    return Scaffold(
      appBar: AppBar(title: const Text(postDetailTitle)),
      floatingActionButton: FloatingActionButton(
        onPressed: () => context.push('$newPostRoute?$parentQueryKey=$postId'),
        child: const Icon(Icons.reply),
      ),
      body: postState.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => ErrorView(
            error: error,
            onRetry: () => ref.invalidate(postDetailProvider(postId))),
        data: (post) => PostListView(
          state: ref.watch(repliesProvider(postId)),
          onLoadMore: repliesNotifier.loadMore,
          onRetry: () => ref.invalidate(repliesProvider(postId)),
          onToggleReaction: repliesNotifier.toggleReaction,
          header: _PostHeader(post: post),
        ),
      ),
    );
  }
}

// 投稿本体と削除ボタン
class _PostHeader extends ConsumerWidget {
  const _PostHeader({required this.post});

  final Post post;

  // リアクションを付け外しする。失敗はスナックバーで表示する
  Future<void> _toggleReaction(BuildContext context, WidgetRef ref) async {
    final error =
        await ref.read(postDetailProvider(post.id).notifier).toggleReaction();
    if (error == null || !context.mounted) {
      return;
    }
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(buildErrorMessage(error))));
  }

  // 削除する。成功したら戻る。失敗(409など)はスナックバーで表示する
  Future<void> _delete(BuildContext context, WidgetRef ref) async {
    final error = await ref.read(postDetailProvider(post.id).notifier).delete();
    if (!context.mounted) {
      return;
    }
    if (error == null) {
      context.pop();
      return;
    }
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(buildErrorMessage(error))));
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final me = ref.watch(currentUserProvider).valueOrNull;
    final now = ref.watch(nowProvider)();
    final canDelete = me != null &&
        const DeleteButtonRule().isVisible(
          DeleteTarget(ownerId: post.author.id, createdAt: post.createdAt),
          me.id,
          now,
        );

    return Column(
      children: [
        PostTile(
            post: post, onToggleReaction: () => _toggleReaction(context, ref)),
        if (canDelete)
          TextButton(
              onPressed: () => _delete(context, ref),
              child: const Text(postDeleteLabel)),
      ],
    );
  }
}

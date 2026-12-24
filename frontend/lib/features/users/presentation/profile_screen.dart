import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/config.dart';
import '../../../core/error/app_error.dart';
import '../../../core/error/error_message.dart';
import '../../../core/widgets/error_view.dart';
import '../../follows/presentation/follow_notifiers.dart';
import '../../posts/presentation/post_list_notifiers.dart';
import '../../posts/presentation/post_widgets.dart';
import '../domain/user.dart';
import 'current_user_notifier.dart';

const String followLabel = 'フォロー';
const String unfollowLabel = 'フォロー解除';
const String followingLabel = 'フォロー中';
const String followersLabel = 'フォロワー';
const String messageLabel = 'メッセージ';
const String profileSettingsLabel = '設定';
const String followedMessage = 'フォローしました';
const String unfollowedMessage = 'フォローを解除しました';
const String profileTitle = 'プロフィール';

// プロフィール画面。上にユーザー情報と操作、下にそのユーザーの投稿
class ProfileScreen extends ConsumerWidget {
  const ProfileScreen({required this.userId, super.key});

  final String userId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final userState = ref.watch(userProvider(userId));
    final me = ref.watch(currentUserProvider).valueOrNull;
    final postsNotifier = ref.read(userPostsProvider(userId).notifier);

    return Scaffold(
      appBar: AppBar(title: const Text(profileTitle)),
      body: userState.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => ErrorView(
            error: error, onRetry: () => ref.invalidate(userProvider(userId))),
        data: (user) => PostListView(
          state: ref.watch(userPostsProvider(userId)),
          onLoadMore: postsNotifier.loadMore,
          onRetry: () => ref.invalidate(userPostsProvider(userId)),
          onToggleReaction: postsNotifier.toggleReaction,
          header: _ProfileHeader(user: user, isMe: me?.id == user.id),
        ),
      ),
    );
  }
}

// ユーザー情報と、フォロー・メッセージ・設定などの操作
class _ProfileHeader extends ConsumerWidget {
  const _ProfileHeader({required this.user, required this.isMe});

  final User user;
  final bool isMe;

  // フォローまたは解除を行い、結果をスナックバーで表示する
  Future<void> _runFollowAction(
    BuildContext context,
    Future<AppError?> Function() action,
    String successMessage,
  ) async {
    final error = await action();
    if (!context.mounted) {
      return;
    }
    final message = error == null ? successMessage : buildErrorMessage(error);
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final followAction = ref.read(followActionProvider.notifier);
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(user.displayName, style: Theme.of(context).textTheme.titleLarge),
          if (user.bio != null) Text(user.bio!),
          Wrap(
            spacing: 8,
            children: [
              TextButton(
                onPressed: () => context.push('/users/${user.id}/following'),
                child: const Text(followingLabel),
              ),
              TextButton(
                onPressed: () => context.push('/users/${user.id}/followers'),
                child: const Text(followersLabel),
              ),
              if (isMe)
                TextButton(
                  onPressed: () => context.push(settingsRoute),
                  child: const Text(profileSettingsLabel),
                ),
              if (!isMe) ...[
                ElevatedButton(
                  onPressed: () => _runFollowAction(context,
                      () => followAction.follow(user.id), followedMessage),
                  child: const Text(followLabel),
                ),
                OutlinedButton(
                  onPressed: () => _runFollowAction(context,
                      () => followAction.unfollow(user.id), unfollowedMessage),
                  child: const Text(unfollowLabel),
                ),
                TextButton(
                  onPressed: () => context.push('/chats/${user.id}'),
                  child: const Text(messageLabel),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }
}

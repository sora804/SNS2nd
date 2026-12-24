import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/widgets/paged_list_view.dart';
import 'follow_notifiers.dart';

const String followingTitle = 'フォロー中';
const String followersTitle = 'フォロワー';

// フォロー中 / フォロワーの一覧画面
class FollowListScreen extends ConsumerWidget {
  const FollowListScreen(
      {required this.userId, required this.showFollowers, super.key});

  final String userId;
  // true ならフォロワー、false ならフォロー中
  final bool showFollowers;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final provider = showFollowers
        ? followersListProvider(userId)
        : followingListProvider(userId);
    final state = ref.watch(provider);
    final notifier = showFollowers
        ? ref.read(followersListProvider(userId).notifier)
        : ref.read(followingListProvider(userId).notifier);

    return Scaffold(
      appBar:
          AppBar(title: Text(showFollowers ? followersTitle : followingTitle)),
      body: PagedListView(
        state: state,
        onLoadMore: notifier.loadMore,
        onRetry: () => ref.invalidate(provider),
        itemBuilder: (context, user) => ListTile(
          title: Text(user.displayName),
          subtitle: user.bio == null ? null : Text(user.bio!),
          onTap: () => context.push('/users/${user.id}'),
        ),
      ),
    );
  }
}

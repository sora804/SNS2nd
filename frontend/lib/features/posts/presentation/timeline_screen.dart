import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/config.dart';
import '../../../core/paging/paged_notifier.dart';
import 'post_list_notifiers.dart';
import 'post_widgets.dart';

const String timelineTitle = 'タイムライン';

// タイムライン画面
class TimelineScreen extends ConsumerWidget {
  const TimelineScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final provider = timelineProvider(NoArg.none);
    final notifier = ref.read(provider.notifier);
    return Scaffold(
      appBar: AppBar(title: const Text(timelineTitle)),
      floatingActionButton: FloatingActionButton(
        onPressed: () => context.push(newPostRoute),
        child: const Icon(Icons.edit),
      ),
      body: PostListView(
        state: ref.watch(provider),
        onLoadMore: notifier.loadMore,
        onRetry: () => ref.invalidate(provider),
        onToggleReaction: notifier.toggleReaction,
      ),
    );
  }
}

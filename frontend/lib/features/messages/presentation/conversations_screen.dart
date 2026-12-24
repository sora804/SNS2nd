import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/widgets/error_view.dart';
import '../../../core/widgets/paged_list_view.dart';
import 'message_notifiers.dart';

const String conversationsTitle = 'メッセージ';

// DM一覧画面
class ConversationsScreen extends ConsumerWidget {
  const ConversationsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(conversationsProvider);
    return Scaffold(
      appBar: AppBar(title: const Text(conversationsTitle)),
      body: state.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => ErrorView(
            error: error, onRetry: () => ref.invalidate(conversationsProvider)),
        data: (conversations) {
          if (conversations.isEmpty) {
            return const Center(child: Text(emptyListText));
          }
          return ListView(
            children: [
              for (final conversation in conversations)
                ListTile(
                  title: Text(conversation.peer.displayName),
                  subtitle: Text(conversation.lastMessage.body),
                  onTap: () => context.push('/chats/${conversation.peer.id}'),
                ),
            ],
          );
        },
      ),
    );
  }
}

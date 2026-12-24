import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/error/error_message.dart';
import '../../../core/rules/delete_button_rule.dart';
import '../../../core/time/now_provider.dart';
import '../../../core/widgets/paged_list_view.dart';
import '../../users/presentation/current_user_notifier.dart';
import '../domain/message.dart';
import 'message_notifiers.dart';

const String chatSendLabel = '送信';
const String messageHint = 'メッセージ';
const String chatDeleteLabel = '削除';
const double chatPadding = 8;

// DMの会話画面
class ChatScreen extends ConsumerStatefulWidget {
  const ChatScreen({required this.peerId, super.key});

  final String peerId;

  @override
  ConsumerState<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends ConsumerState<ChatScreen> {
  final TextEditingController _controller = TextEditingController();
  String? _fieldError;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  // 送信する。422は入力欄の近く、それ以外はスナックバーで表示する
  Future<void> _send() async {
    final error = await ref
        .read(chatProvider(widget.peerId).notifier)
        .send(_controller.text);
    if (!mounted) {
      return;
    }
    if (error == null) {
      _controller.clear();
    }
    setState(() => _fieldError = error?.message);
    if (error != null) {
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(buildErrorMessage(error))));
    }
  }

  // メッセージを削除する。失敗はスナックバーで表示する
  Future<void> _delete(Message message) async {
    final error = await ref
        .read(chatProvider(widget.peerId).notifier)
        .deleteMessage(message.id);
    if (error == null || !mounted) {
      return;
    }
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(buildErrorMessage(error))));
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(chatProvider(widget.peerId));
    final me = ref.watch(currentUserProvider).valueOrNull;
    final now = ref.watch(nowProvider)();
    final peerName =
        ref.watch(userProvider(widget.peerId)).valueOrNull?.displayName;

    return Scaffold(
      appBar: AppBar(title: Text(peerName ?? '')),
      body: Column(
        children: [
          Expanded(
            child: PagedListView<Message>(
              state: state,
              onLoadMore:
                  ref.read(chatProvider(widget.peerId).notifier).loadMore,
              onRetry: () => ref.invalidate(chatProvider(widget.peerId)),
              itemBuilder: (context, message) {
                final canDelete = me != null &&
                    const DeleteButtonRule().isVisible(
                      DeleteTarget(
                          ownerId: message.senderId,
                          createdAt: message.createdAt),
                      me.id,
                      now,
                    );
                return ListTile(
                  title: Text(message.body),
                  subtitle: Text(
                      message.senderId == me?.id ? '自分' : (peerName ?? '')),
                  trailing: canDelete
                      ? TextButton(
                          onPressed: () => _delete(message),
                          child: const Text(chatDeleteLabel))
                      : null,
                );
              },
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(chatPadding),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _controller,
                    decoration: InputDecoration(
                        hintText: messageHint, errorText: _fieldError),
                  ),
                ),
                ElevatedButton(
                    onPressed: _send, child: const Text(chatSendLabel)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/page_query.dart';
import '../../../core/api/page_result.dart';
import '../../../core/error/app_error.dart';
import '../../../core/paging/paged_notifier.dart';
import '../domain/message.dart';
import '../domain/message_repository.dart';

// 会話一覧画面の状態
class ConversationsNotifier extends AutoDisposeAsyncNotifier<List<Conversation>> {
  @override
  Future<List<Conversation>> build() {
    return ref.read(messageRepositoryProvider).listConversations();
  }
}

final conversationsProvider =
    AsyncNotifierProvider.autoDispose<ConversationsNotifier, List<Conversation>>(
        ConversationsNotifier.new);

// 会話画面の状態(引数は相手のユーザーID)
class ChatNotifier extends PagedNotifier<Message, String> {
  @override
  Future<PageResult<Message>> fetchPage(PageQuery query) {
    return ref.read(messageRepositoryProvider).listMessages(arg, query);
  }

  // メッセージを送り、成功したら一覧を取得し直す
  // @param body String: 本文
  // @return Future<AppError?>: 成功なら null、失敗ならそのエラー
  Future<AppError?> send(String body) async {
    try {
      await ref.read(messageRepositoryProvider).sendMessage(arg, body);
      ref.invalidateSelf();
      return null;
    } on AppError catch (error) {
      return error;
    }
  }

  // メッセージを削除し、成功したら一覧から外す。404のときも一覧から外す
  // @param messageId String: 削除するメッセージのID
  // @return Future<AppError?>: 成功なら null、失敗ならそのエラー
  Future<AppError?> deleteMessage(String messageId) async {
    try {
      await ref.read(messageRepositoryProvider).deleteMessage(messageId);
      removeItem((message) => message.id == messageId);
      return null;
    } on AppError catch (error) {
      if (error.kind == AppErrorKind.notFound) {
        removeItem((message) => message.id == messageId);
      }
      return error;
    }
  }
}

final chatProvider = AsyncNotifierProvider.autoDispose
    .family<ChatNotifier, PagedState<Message>, String>(ChatNotifier.new);

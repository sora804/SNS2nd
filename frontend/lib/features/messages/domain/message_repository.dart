import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/page_query.dart';
import '../../../core/api/page_result.dart';
import 'message.dart';

// DM APIの窓口(インターフェース)
abstract class MessageRepository {
  // 送信する。相手がいなければ notFound、空文字は invalidInput
  Future<Message> sendMessage(String userId, String body);

  // 会話の一覧
  Future<List<Conversation>> listConversations();

  // 相手とのやり取りの一覧
  Future<PageResult<Message>> listMessages(String userId, PageQuery query);

  // 削除する。他人のものは forbidden、24時間経過は deletionExpired
  Future<void> deleteMessage(String messageId);
}

// 実装は app.dart で override する
final messageRepositoryProvider = Provider<MessageRepository>(
  (ref) =>
      throw UnimplementedError('messageRepositoryProvider must be overridden'),
);

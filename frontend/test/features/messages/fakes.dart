import 'package:sns_app/core/api/page_query.dart';
import 'package:sns_app/core/api/page_result.dart';
import 'package:sns_app/features/messages/domain/message.dart';
import 'package:sns_app/features/messages/domain/message_repository.dart';
import 'package:sns_app/features/users/domain/user.dart';

Message makeMessage(String id, {String senderId = 'me', DateTime? createdAt}) {
  return Message(
    id: id,
    senderId: senderId,
    recipientId: 'peer',
    body: 'text-$id',
    createdAt: createdAt ?? DateTime.utc(2026, 1, 1),
  );
}

// DMリポジトリのフェイク。error があれば送信・削除で投げる
class FakeMessageRepository implements MessageRepository {
  FakeMessageRepository(
      {List<Message>? messages, this.conversations = const [], this.error})
      : messages = messages ?? [];

  final List<Message> messages;
  final List<Conversation> conversations;
  final Object? error;
  final List<String> sentBodies = [];
  final List<String> deletedIds = [];

  void _throwIfNeeded() {
    final failure = error;
    if (failure != null) {
      throw failure;
    }
  }

  @override
  Future<Message> sendMessage(String userId, String body) async {
    _throwIfNeeded();
    sentBodies.add(body);
    return makeMessage('sent');
  }

  @override
  Future<List<Conversation>> listConversations() async => conversations;

  @override
  Future<PageResult<Message>> listMessages(
      String userId, PageQuery query) async {
    return PageResult(items: List.of(messages));
  }

  @override
  Future<void> deleteMessage(String messageId) async {
    _throwIfNeeded();
    deletedIds.add(messageId);
  }
}

Conversation makeConversation(String peerId) {
  return Conversation(
    peer: User(
        id: peerId, displayName: 'peer-$peerId', createdAt: DateTime.utc(2026)),
    lastMessage: makeMessage('last'),
  );
}

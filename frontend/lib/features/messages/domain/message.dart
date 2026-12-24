import '../../users/domain/user.dart';

// DMのメッセージ(2system-design.md の Message)
class Message {
  const Message({
    required this.id,
    required this.senderId,
    required this.recipientId,
    required this.body,
    required this.createdAt,
  });

  // JSON(snake_case)から作る
  // @param json Map<String, dynamic>: APIのレスポンス
  // @return Message: 変換結果
  factory Message.fromJson(Map<String, dynamic> json) {
    return Message(
      id: json['id'] as String,
      senderId: json['sender_id'] as String,
      recipientId: json['recipient_id'] as String,
      body: json['body'] as String,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  final String id;
  final String senderId;
  final String recipientId;
  final String body;
  final DateTime createdAt;
}

// 会話(相手と最新のメッセージ)
class Conversation {
  const Conversation({required this.peer, required this.lastMessage});

  // JSON(snake_case)から作る
  // @param json Map<String, dynamic>: APIのレスポンス
  // @return Conversation: 変換結果
  factory Conversation.fromJson(Map<String, dynamic> json) {
    return Conversation(
      peer: User.fromJson(json['peer'] as Map<String, dynamic>),
      lastMessage:
          Message.fromJson(json['last_message'] as Map<String, dynamic>),
    );
  }

  final User peer;
  final Message lastMessage;
}

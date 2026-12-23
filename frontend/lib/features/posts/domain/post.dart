import '../../users/domain/user.dart';

// 投稿(2system-design.md の Post。返信も同じ形)
class Post {
  const Post({
    required this.id,
    required this.author,
    required this.body,
    required this.reactionCount,
    required this.myReaction,
    required this.createdAt,
    this.photoId,
    this.parentId,
  });

  // JSON(snake_case)から作る
  // @param json Map<String, dynamic>: APIのレスポンス
  // @return Post: 変換結果
  factory Post.fromJson(Map<String, dynamic> json) {
    return Post(
      id: json['id'] as String,
      author: User.fromJson(json['author'] as Map<String, dynamic>),
      body: json['body'] as String,
      photoId: json['photo_id'] as String?,
      parentId: json['parent_id'] as String?,
      reactionCount: json['reaction_count'] as int,
      myReaction: json['my_reaction'] as bool,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  final String id;
  final User author;
  final String body;
  final String? photoId;
  final String? parentId;
  final int reactionCount;
  final bool myReaction;
  final DateTime createdAt;

  // リアクションの有無を変えた新しい Post を返す(件数も1増減する)
  // @param reacted bool: 変更後にリアクション済みか
  // @return Post: 更新後の Post。変化がなければ自分自身
  Post withMyReaction(bool reacted) {
    if (reacted == myReaction) {
      return this;
    }
    return Post(
      id: id,
      author: author,
      body: body,
      photoId: photoId,
      parentId: parentId,
      reactionCount: reactionCount + (reacted ? 1 : -1),
      myReaction: reacted,
      createdAt: createdAt,
    );
  }
}

// 投稿作成の入力
class PostInput {
  const PostInput({required this.body, this.photoId, this.parentId});

  final String body;
  final String? photoId;
  final String? parentId;

  // POST /posts のボディにする
  // @return Map<String, dynamic>: null でない項目だけの Map
  Map<String, dynamic> toJson() {
    return {
      'body': body,
      if (photoId != null) 'photo_id': photoId,
      if (parentId != null) 'parent_id': parentId,
    };
  }
}

// 写真アップロードの入力(端末上のファイルパス)
class PhotoInput {
  const PhotoInput({required this.path});

  final String path;
}

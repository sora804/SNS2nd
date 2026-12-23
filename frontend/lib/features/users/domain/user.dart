// ユーザー(2system-design.md の User)
class User {
  const User({
    required this.id,
    required this.displayName,
    required this.createdAt,
    this.bio,
    this.avatarPhotoId,
  });

  // JSON(snake_case)から作る
  // @param json Map<String, dynamic>: APIのレスポンス
  // @return User: 変換結果
  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      id: json['id'] as String,
      displayName: json['display_name'] as String,
      bio: json['bio'] as String?,
      avatarPhotoId: json['avatar_photo_id'] as String?,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  final String id;
  final String displayName;
  final String? bio;
  final String? avatarPhotoId;
  final DateTime createdAt;
}

// プロフィール更新の入力。null の項目は送らない
class ProfileInput {
  const ProfileInput({this.displayName, this.bio, this.avatarPhotoId});

  final String? displayName;
  final String? bio;
  final String? avatarPhotoId;

  // PATCH /users/me のボディにする
  // @return Map<String, dynamic>: null でない項目だけの Map
  Map<String, dynamic> toJson() {
    return {
      if (displayName != null) 'display_name': displayName,
      if (bio != null) 'bio': bio,
      if (avatarPhotoId != null) 'avatar_photo_id': avatarPhotoId,
    };
  }
}

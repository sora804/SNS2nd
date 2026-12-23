// アクセストークンとリフレッシュトークンの組(2system-design.md の TokenPair)
class TokenPair {
  const TokenPair({required this.accessToken, required this.refreshToken});

  // JSON(snake_case)から作る
  // @param json Map<String, dynamic>: APIのレスポンス
  // @return TokenPair: 変換結果
  factory TokenPair.fromJson(Map<String, dynamic> json) {
    return TokenPair(
      accessToken: json['access_token'] as String,
      refreshToken: json['refresh_token'] as String,
    );
  }

  final String accessToken;
  final String refreshToken;
}

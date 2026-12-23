// APIリクエストの入力(引数を3つ以内に収めるためまとめたクラス)
class ApiRequest {
  const ApiRequest({
    required this.method,
    required this.path,
    this.queryParameters,
    this.body,
    this.requiresAuth = true,
    this.expectBytes = false,
  });

  final String method;
  final String path;
  final Map<String, dynamic>? queryParameters;
  // JSON(Map)や multipart(FormData)を渡せる
  final Object? body;
  // false のとき認証ヘッダーを付けず、401でも更新しない(ログイン用)
  final bool requiresAuth;
  // true のときレスポンスをバイト列で受け取る(写真の取得用)
  final bool expectBytes;
}

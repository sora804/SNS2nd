import '../error/app_error.dart';

const String _invalidBodyMessage = 'Invalid response body';

// レスポンスを JSON オブジェクトとして取り出す
// @param body Object?: レスポンスのボディ
// @return Map<String, dynamic>: オブジェクト。違う形なら AppError(unknown)
Map<String, dynamic> asJsonObject(Object? body) {
  if (body is Map<String, dynamic>) {
    return body;
  }
  throw const AppError(AppErrorKind.unknown, _invalidBodyMessage);
}

// JSON配列の各要素を変換する
// @param rawItems Object?: 配列のはずの値
// @param parseItem T Function(Map<String, dynamic>): 1件の変換関数
// @return List<T>: 変換結果。配列でなければ AppError(unknown)
List<T> parseObjectList<T>(
    Object? rawItems, T Function(Map<String, dynamic>) parseItem) {
  if (rawItems is! List) {
    throw const AppError(AppErrorKind.unknown, _invalidBodyMessage);
  }
  return rawItems.map((item) => parseItem(asJsonObject(item))).toList();
}

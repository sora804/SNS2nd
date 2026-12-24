import 'json_parsing.dart';

// 一覧1ページ分の結果(2system-design.md の Page<T>。Flutter の Page と名前が衝突するため PageResult)
class PageResult<T> {
  const PageResult({required this.items, this.nextCursor});

  // {"items": [...], "next_cursor": ...} から作る
  // @param body Object?: レスポンスのボディ
  // @param parseItem T Function(Map<String, dynamic>): 1件の変換関数
  // @return PageResult<T>: 変換結果
  factory PageResult.fromJson(
      Object? body, T Function(Map<String, dynamic>) parseItem) {
    final json = asJsonObject(body);
    return PageResult(
      items: parseObjectList(json['items'], parseItem),
      nextCursor: json['next_cursor'] as String?,
    );
  }

  final List<T> items;
  // null なら最後のページ
  final String? nextCursor;
}

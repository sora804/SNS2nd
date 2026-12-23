import '../config.dart';

// 一覧取得の条件(カーソルと件数)
class PageQuery {
  const PageQuery({this.cursor, this.limit = pageLimitMax});

  final String? cursor;
  final int limit;

  // クエリパラメータに変換する
  // @return Map<String, dynamic>: ?cursor=&limit= に対応する値
  Map<String, dynamic> toQueryParameters() {
    return {'limit': limit, if (cursor != null) 'cursor': cursor};
  }
}

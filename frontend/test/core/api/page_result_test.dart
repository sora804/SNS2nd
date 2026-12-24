import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/page_query.dart';
import 'package:sns_app/core/api/page_result.dart';
import 'package:sns_app/core/config.dart';
import 'package:sns_app/core/error/app_error.dart';

String parseId(Map<String, dynamic> json) => json['id'] as String;

void main() {
  test('page_result_parses_items_and_next_cursor', () {
    final page = PageResult.fromJson({
      'items': [
        {'id': 'a'},
        {'id': 'b'},
      ],
      'next_cursor': 'c1',
    }, parseId);
    expect(page.items, ['a', 'b']);
    expect(page.nextCursor, 'c1');
  });

  test('page_result_next_cursor_null_means_last_page', () {
    final page =
        PageResult.fromJson({'items': [], 'next_cursor': null}, parseId);
    expect(page.nextCursor, isNull);
  });

  test('page_result_throws_unknown_when_items_missing', () {
    expect(
      () => PageResult.fromJson({'next_cursor': null}, parseId),
      throwsA(
          isA<AppError>().having((e) => e.kind, 'kind', AppErrorKind.unknown)),
    );
  });

  test('page_query_includes_cursor_only_when_given', () {
    expect(const PageQuery().toQueryParameters(), {'limit': pageLimitMax});
    expect(const PageQuery(cursor: 'c').toQueryParameters(),
        {'limit': pageLimitMax, 'cursor': 'c'});
  });
}

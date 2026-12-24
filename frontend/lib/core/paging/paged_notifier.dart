import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../api/page_query.dart';
import '../api/page_result.dart';
import '../error/app_error.dart';

// 引数が要らない一覧(タイムラインなど)用のダミー引数
enum NoArg { none }

// 読み込み済みの一覧と、次ページの状態
class PagedState<T> {
  const PagedState({
    required this.items,
    this.nextCursor,
    this.isLoadingMore = false,
    this.loadMoreError,
  });

  final List<T> items;
  final String? nextCursor;
  final bool isLoadingMore;
  final AppError? loadMoreError;

  bool get hasMore => nextCursor != null;

  // 追加読み込み中の状態にする
  PagedState<T> loadingMore() {
    return PagedState(
        items: items, nextCursor: nextCursor, isLoadingMore: true);
  }

  // 次ページを末尾に足した状態にする
  PagedState<T> loaded(PageResult<T> page) {
    return PagedState(
        items: [...items, ...page.items], nextCursor: page.nextCursor);
  }

  // 追加読み込みに失敗した状態にする(既存の一覧は残す)
  PagedState<T> failedToLoadMore(AppError error) {
    return PagedState(
        items: items, nextCursor: nextCursor, loadMoreError: error);
  }

  // 一覧だけ差し替える
  PagedState<T> withItems(List<T> newItems) {
    return PagedState(
      items: newItems,
      nextCursor: nextCursor,
      isLoadingMore: isLoadingMore,
      loadMoreError: loadMoreError,
    );
  }
}

// カーソル方式の一覧を扱う共通の Notifier。サブクラスは fetchPage だけ実装する
abstract class PagedNotifier<T, A>
    extends AutoDisposeFamilyAsyncNotifier<PagedState<T>, A> {
  // 1ページ取得する
  Future<PageResult<T>> fetchPage(PageQuery query);

  @override
  Future<PagedState<T>> build(A arg) async {
    final page = await fetchPage(const PageQuery());
    return PagedState(items: page.items, nextCursor: page.nextCursor);
  }

  // 次ページを読み込む。最後のページや読み込み中は何もしない
  // @return Future<void>: なし
  Future<void> loadMore() async {
    // 読み込める状態か確認する
    final current = state.valueOrNull;
    if (current == null || !current.hasMore || current.isLoadingMore) {
      return;
    }

    // 次ページを取得して末尾に足す。失敗しても既存の一覧は残す
    state = AsyncData(current.loadingMore());
    try {
      final page = await fetchPage(PageQuery(cursor: current.nextCursor));
      final latest = state.valueOrNull ?? current;
      state = AsyncData(latest.loaded(page));
    } on AppError catch (error) {
      state = AsyncData(current.failedToLoadMore(error));
    }
  }

  // 条件に合う要素を更新後の要素に置き換える
  // @param matches bool Function(T): 置き換える要素の条件
  // @param update T Function(T): 更新後の要素を作る関数
  // @return void: なし
  void replaceItem(bool Function(T) matches, T Function(T) update) {
    final current = state.valueOrNull;
    if (current == null) {
      return;
    }
    final updated = current.items
        .map((item) => matches(item) ? update(item) : item)
        .toList();
    state = AsyncData(current.withItems(updated));
  }

  // 条件に合う要素を一覧から消す(404のとき一覧から外す用)
  // @param matches bool Function(T): 消す要素の条件
  // @return void: なし
  void removeItem(bool Function(T) matches) {
    final current = state.valueOrNull;
    if (current == null) {
      return;
    }
    state = AsyncData(current
        .withItems(current.items.where((item) => !matches(item)).toList()));
  }
}

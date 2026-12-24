import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../paging/paged_notifier.dart';
import 'error_view.dart';

const String emptyListText = 'まだありません';

// ページング付きの一覧。末尾まで来たら次ページを読み込む。先頭に header を置ける
class PagedListView<T> extends StatelessWidget {
  const PagedListView({
    required this.state,
    required this.itemBuilder,
    required this.onLoadMore,
    required this.onRetry,
    this.header,
    super.key,
  });

  final AsyncValue<PagedState<T>> state;
  final Widget Function(BuildContext context, T item) itemBuilder;
  final VoidCallback onLoadMore;
  final VoidCallback onRetry;
  final Widget? header;

  @override
  Widget build(BuildContext context) {
    return state.when(
      loading: () => const Center(child: CircularProgressIndicator()),
      error: (error, _) => ErrorView(error: error, onRetry: onRetry),
      data: (paged) => _buildList(context, paged),
    );
  }

  // 読み込み済みの一覧を組み立てる(先頭: header、末尾: 空表示または次ページの読み込み)
  Widget _buildList(BuildContext context, PagedState<T> paged) {
    final headerCount = header == null ? 0 : 1;
    final isEmpty = paged.items.isEmpty && !paged.hasMore;
    final footerCount = (paged.hasMore || isEmpty) ? 1 : 0;
    final itemCount = headerCount + paged.items.length + footerCount;

    return RefreshIndicator(
      onRefresh: () async => onRetry(),
      child: ListView.builder(
        physics: const AlwaysScrollableScrollPhysics(),
        itemCount: itemCount,
        itemBuilder: (context, index) {
          if (index < headerCount) {
            return header!;
          }
          final itemIndex = index - headerCount;
          if (itemIndex < paged.items.length) {
            return itemBuilder(context, paged.items[itemIndex]);
          }
          return _buildFooter(paged, isEmpty);
        },
      ),
    );
  }

  // 末尾の表示を作る
  Widget _buildFooter(PagedState<T> paged, bool isEmpty) {
    if (isEmpty) {
      return const Padding(
          padding: EdgeInsets.all(16),
          child: Center(child: Text(emptyListText)));
    }
    if (paged.loadMoreError != null) {
      return TextButton(onPressed: onLoadMore, child: const Text(retryLabel));
    }
    WidgetsBinding.instance.addPostFrameCallback((_) => onLoadMore());
    return const Padding(
        padding: EdgeInsets.all(16),
        child: Center(child: CircularProgressIndicator()));
  }
}

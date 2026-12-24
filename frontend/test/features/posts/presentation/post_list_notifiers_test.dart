import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/page_result.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/core/paging/paged_notifier.dart';
import 'package:sns_app/features/posts/domain/post_repository.dart';
import 'package:sns_app/features/posts/presentation/post_list_notifiers.dart';

import '../fakes.dart';

final timeline = timelineProvider(NoArg.none);

ProviderContainer buildContainer(FakePostRepository repository) {
  final container = ProviderContainer(
      overrides: [postRepositoryProvider.overrideWithValue(repository)]);
  addTearDown(container.dispose);
  container.listen(timeline, (_, __) {});
  return container;
}

void main() {
  test('build_loads_first_page', () async {
    final repository = FakePostRepository(pages: [
      PageResult(items: [makePost('p1')], nextCursor: 'c1'),
    ]);
    final container = buildContainer(repository);

    final state = await container.read(timeline.future);

    expect(state.items.single.id, 'p1');
    expect(state.hasMore, isTrue);
  });

  test('load_more_appends_next_page_using_cursor', () async {
    final repository = FakePostRepository(pages: [
      PageResult(items: [makePost('p1')], nextCursor: 'c1'),
      PageResult(items: [makePost('p2')]),
    ]);
    final container = buildContainer(repository);
    await container.read(timeline.future);

    await container.read(timeline.notifier).loadMore();

    final state = container.read(timeline).requireValue;
    expect(state.items.map((p) => p.id), ['p1', 'p2']);
    expect(state.hasMore, isFalse);
    expect(repository.queries.last.cursor, 'c1');
  });

  test('load_more_does_nothing_on_last_page', () async {
    final repository = FakePostRepository(pages: [
      PageResult(items: [makePost('p1')])
    ]);
    final container = buildContainer(repository);
    await container.read(timeline.future);

    await container.read(timeline.notifier).loadMore();

    expect(repository.queries, hasLength(1));
  });

  test('build_fails_with_error_when_first_page_fails', () async {
    final repository = FakePostRepository(pages: []);
    final container = buildContainer(repository);

    await expectLater(container.read(timeline.future), throwsA(anything));
    expect(container.read(timeline).hasError, isTrue);
  });

  test('toggle_reaction_updates_item_in_list', () async {
    final repository = FakePostRepository(pages: [
      PageResult(items: [makePost('p1', count: 2)])
    ]);
    final container = buildContainer(repository);
    final state = await container.read(timeline.future);

    final error = await container
        .read(timeline.notifier)
        .toggleReaction(state.items.single);

    final updated = container.read(timeline).requireValue.items.single;
    expect(error, isNull);
    expect(updated.myReaction, isTrue);
    expect(updated.reactionCount, 3);
  });

  test('toggle_reaction_removes_post_from_list_on_not_found', () async {
    final repository = FakePostRepository(
      pages: [
        PageResult(items: [makePost('p1')])
      ],
      error: const AppError(AppErrorKind.notFound, 'gone'),
    );
    final container = buildContainer(repository);
    final state = await container.read(timeline.future);

    final error = await container
        .read(timeline.notifier)
        .toggleReaction(state.items.single);

    expect(error?.kind, AppErrorKind.notFound);
    expect(container.read(timeline).requireValue.items, isEmpty);
  });

  test('toggle_reaction_keeps_list_on_other_errors', () async {
    final repository = FakePostRepository(
      pages: [
        PageResult(items: [makePost('p1')])
      ],
      error: const AppError(AppErrorKind.network, 'x'),
    );
    final container = buildContainer(repository);
    final state = await container.read(timeline.future);

    final error = await container
        .read(timeline.notifier)
        .toggleReaction(state.items.single);

    expect(error?.kind, AppErrorKind.network);
    expect(container.read(timeline).requireValue.items, hasLength(1));
  });
}

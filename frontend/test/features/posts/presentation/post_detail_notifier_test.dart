import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/features/posts/domain/post_repository.dart';
import 'package:sns_app/features/posts/presentation/post_detail_notifier.dart';

import '../fakes.dart';

ProviderContainer buildContainer(FakePostRepository repository) {
  final container = ProviderContainer(
      overrides: [postRepositoryProvider.overrideWithValue(repository)]);
  addTearDown(container.dispose);
  container.listen(postDetailProvider('p1'), (_, __) {});
  return container;
}

void main() {
  test('toggle_reaction_updates_post', () async {
    final container = buildContainer(FakePostRepository());
    await container.read(postDetailProvider('p1').future);

    final error = await container
        .read(postDetailProvider('p1').notifier)
        .toggleReaction();

    expect(error, isNull);
    expect(container.read(postDetailProvider('p1')).requireValue.myReaction,
        isTrue);
  });

  test('delete_calls_api_and_returns_null_on_success', () async {
    final repository = FakePostRepository();
    final container = buildContainer(repository);
    await container.read(postDetailProvider('p1').future);

    final error =
        await container.read(postDetailProvider('p1').notifier).delete();

    expect(error, isNull);
    expect(repository.deleted, ['p1']);
  });

  test('delete_returns_deletion_expired_error_after_24_hours', () async {
    final repository = FakePostRepository(
      deleteError: const AppError(AppErrorKind.deletionExpired, 'x'),
    );
    final container = buildContainer(repository);
    await container.read(postDetailProvider('p1').future);

    final error =
        await container.read(postDetailProvider('p1').notifier).delete();

    expect(error?.kind, AppErrorKind.deletionExpired);
    expect(repository.deleted, isEmpty);
  });
}

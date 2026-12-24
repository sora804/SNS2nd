import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/features/posts/domain/post_repository.dart';
import 'package:sns_app/features/posts/presentation/post_create_notifier.dart';

import '../fakes.dart';

ProviderContainer buildContainer(FakePostRepository repository,
    {String? pickedPath}) {
  final container = ProviderContainer(overrides: [
    postRepositoryProvider.overrideWithValue(repository),
    photoPickerProvider.overrideWithValue(FakePhotoPicker(pickedPath)),
  ]);
  addTearDown(container.dispose);
  container.listen(postCreateProvider, (_, __) {});
  return container;
}

void main() {
  test('submit_without_photo_creates_post_and_finishes', () async {
    final repository = FakePostRepository();
    final container = buildContainer(repository);

    await container.read(postCreateProvider.notifier).submit('hello', null);

    expect(repository.created.single.body, 'hello');
    expect(repository.uploadedPaths, isEmpty);
    expect(container.read(postCreateProvider).isDone, isTrue);
  });

  test('submit_with_photo_uploads_first_and_attaches_photo_id', () async {
    final repository = FakePostRepository();
    final container = buildContainer(repository, pickedPath: '/tmp/a.png');
    final notifier = container.read(postCreateProvider.notifier);
    await notifier.pickPhoto();

    await notifier.submit('hello', 'parent-1');

    expect(repository.uploadedPaths, ['/tmp/a.png']);
    expect(repository.created.single.photoId, 'photo-1');
    expect(repository.created.single.parentId, 'parent-1');
  });

  test('pick_photo_keeps_state_when_cancelled', () async {
    final container = buildContainer(FakePostRepository());

    await container.read(postCreateProvider.notifier).pickPhoto();

    expect(container.read(postCreateProvider).photoPath, isNull);
  });

  test('submit_keeps_error_and_photo_when_api_rejects', () async {
    final repository = FakePostRepository(
        error: const AppError(AppErrorKind.invalidInput, 'empty'));
    final container = buildContainer(repository);

    await container.read(postCreateProvider.notifier).submit('', null);

    final state = container.read(postCreateProvider);
    expect(state.isDone, isFalse);
    expect(state.isSubmitting, isFalse);
    expect(state.error?.kind, AppErrorKind.invalidInput);
  });
}

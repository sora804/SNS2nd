import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/features/messages/domain/message_repository.dart';
import 'package:sns_app/features/messages/presentation/message_notifiers.dart';

import '../fakes.dart';

ProviderContainer buildContainer(FakeMessageRepository repository) {
  final container = ProviderContainer(
      overrides: [messageRepositoryProvider.overrideWithValue(repository)]);
  addTearDown(container.dispose);
  container.listen(chatProvider('peer'), (_, __) {});
  return container;
}

void main() {
  test('build_loads_messages_with_peer', () async {
    final container =
        buildContainer(FakeMessageRepository(messages: [makeMessage('m1')]));

    final state = await container.read(chatProvider('peer').future);

    expect(state.items.single.id, 'm1');
  });

  test('send_posts_body_and_returns_null', () async {
    final repository = FakeMessageRepository();
    final container = buildContainer(repository);
    await container.read(chatProvider('peer').future);

    final error =
        await container.read(chatProvider('peer').notifier).send('hello');

    expect(error, isNull);
    expect(repository.sentBodies, ['hello']);
  });

  test('send_returns_invalid_input_error_on_failure', () async {
    final repository = FakeMessageRepository(
        error: const AppError(AppErrorKind.invalidInput, 'empty'));
    final container = buildContainer(repository);
    await container.read(chatProvider('peer').future);

    final error = await container.read(chatProvider('peer').notifier).send('');

    expect(error?.kind, AppErrorKind.invalidInput);
  });

  test('delete_message_removes_it_from_list', () async {
    final repository =
        FakeMessageRepository(messages: [makeMessage('m1'), makeMessage('m2')]);
    final container = buildContainer(repository);
    await container.read(chatProvider('peer').future);

    final error =
        await container.read(chatProvider('peer').notifier).deleteMessage('m1');

    expect(error, isNull);
    expect(
        container
            .read(chatProvider('peer'))
            .requireValue
            .items
            .map((m) => m.id),
        ['m2']);
  });

  test('delete_message_keeps_list_when_deletion_expired', () async {
    final repository = FakeMessageRepository(
      messages: [makeMessage('m1')],
      error: const AppError(AppErrorKind.deletionExpired, 'x'),
    );
    final container = buildContainer(repository);
    await container.read(chatProvider('peer').future);

    final error =
        await container.read(chatProvider('peer').notifier).deleteMessage('m1');

    expect(error?.kind, AppErrorKind.deletionExpired);
    expect(
        container.read(chatProvider('peer')).requireValue.items, hasLength(1));
  });

  test('delete_message_removes_it_when_not_found', () async {
    final repository = FakeMessageRepository(
      messages: [makeMessage('m1')],
      error: const AppError(AppErrorKind.notFound, 'x'),
    );
    final container = buildContainer(repository);
    await container.read(chatProvider('peer').future);

    await container.read(chatProvider('peer').notifier).deleteMessage('m1');

    expect(container.read(chatProvider('peer')).requireValue.items, isEmpty);
  });
}

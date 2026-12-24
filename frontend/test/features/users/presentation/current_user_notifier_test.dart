import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/core/session/session_notifier.dart';
import 'package:sns_app/core/storage/token_storage_provider.dart';
import 'package:sns_app/features/users/domain/user.dart';
import 'package:sns_app/features/users/domain/user_repository.dart';
import 'package:sns_app/features/users/presentation/current_user_notifier.dart';

import '../../../core/fakes.dart';
import '../fakes.dart';

ProviderContainer buildContainer(FakeUserRepository repository,
    {bool loggedIn = true}) {
  final container = ProviderContainer(overrides: [
    userRepositoryProvider.overrideWithValue(repository),
    tokenStorageProvider.overrideWithValue(
      InMemoryTokenStorage(refreshToken: loggedIn ? 'r1' : null),
    ),
  ]);
  addTearDown(container.dispose);
  container.listen(sessionProvider, (_, __) {});
  container.listen(currentUserProvider, (_, __) {});
  return container;
}

void main() {
  test('loads_me_when_logged_in', () async {
    final container = buildContainer(FakeUserRepository());
    await pumpEventQueue();

    final user = await container.read(currentUserProvider.future);

    expect(user.id, 'me');
  });

  test('fails_with_unauthorized_when_logged_out', () async {
    final container = buildContainer(FakeUserRepository(), loggedIn: false);
    await pumpEventQueue();

    final state = container.read(currentUserProvider);

    expect(state.hasError, isTrue);
    expect((state.error as AppError).kind, AppErrorKind.unauthorized);
  });

  test('update_profile_replaces_current_user', () async {
    final repository = FakeUserRepository();
    final container = buildContainer(repository);
    await pumpEventQueue();
    await container.read(currentUserProvider.future);

    final error = await container
        .read(currentUserProvider.notifier)
        .updateProfile(const ProfileInput(displayName: 'New'));

    expect(error, isNull);
    expect(container.read(currentUserProvider).requireValue.displayName, 'New');
  });

  test('update_profile_returns_error_and_keeps_user_on_failure', () async {
    final repository = FakeUserRepository(
        error: const AppError(AppErrorKind.invalidInput, 'empty'));
    final container = buildContainer(repository);
    await pumpEventQueue();
    await container.read(currentUserProvider.future);

    final error = await container
        .read(currentUserProvider.notifier)
        .updateProfile(const ProfileInput(displayName: ''));

    expect(error?.kind, AppErrorKind.invalidInput);
    expect(container.read(currentUserProvider).requireValue.displayName, 'Me');
  });
}

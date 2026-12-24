import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/core/session/session_notifier.dart';
import 'package:sns_app/core/storage/token_storage_provider.dart';
import 'package:sns_app/features/auth/domain/auth_repository.dart';
import 'package:sns_app/features/auth/domain/google_id_token_provider.dart';
import 'package:sns_app/features/auth/presentation/login_notifier.dart';

import '../../../core/fakes.dart';
import '../fakes.dart';

ProviderContainer buildContainer(
    FakeAuthRepository repository, String? idToken) {
  final container = ProviderContainer(overrides: [
    authRepositoryProvider.overrideWithValue(repository),
    googleIdTokenProviderProvider
        .overrideWithValue(FakeGoogleIdTokenProvider(idToken)),
    tokenStorageProvider.overrideWithValue(InMemoryTokenStorage()),
  ]);
  addTearDown(container.dispose);
  return container;
}

void main() {
  test('login_marks_session_logged_in_on_success', () async {
    final repository = FakeAuthRepository();
    final container = buildContainer(repository, 'id-token');
    container.listen(loginNotifierProvider, (_, __) {});

    await container.read(loginNotifierProvider.notifier).login();

    expect(repository.loggedInWith, ['id-token']);
    expect(container.read(sessionProvider), SessionState.loggedIn);
    expect(container.read(loginNotifierProvider).hasError, isFalse);
  });

  test('login_does_nothing_when_google_sign_in_cancelled', () async {
    final repository = FakeAuthRepository();
    final container = buildContainer(repository, null);
    container.listen(loginNotifierProvider, (_, __) {});

    await container.read(loginNotifierProvider.notifier).login();

    expect(repository.loggedInWith, isEmpty);
    expect(container.read(sessionProvider), isNot(SessionState.loggedIn));
  });

  test('login_keeps_error_and_session_when_api_rejects', () async {
    final repository = FakeAuthRepository(
      error: const AppError(AppErrorKind.unauthorized, 'bad token'),
    );
    final container = buildContainer(repository, 'id-token');
    container.listen(loginNotifierProvider, (_, __) {});

    await container.read(loginNotifierProvider.notifier).login();

    final state = container.read(loginNotifierProvider);
    expect(state.hasError, isTrue);
    expect((state.error as AppError).kind, AppErrorKind.unauthorized);
    expect(container.read(sessionProvider), isNot(SessionState.loggedIn));
  });
}

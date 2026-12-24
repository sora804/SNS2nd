import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/core/storage/token_storage_provider.dart';
import 'package:sns_app/features/auth/domain/auth_repository.dart';
import 'package:sns_app/features/auth/domain/google_id_token_provider.dart';
import 'package:sns_app/features/auth/presentation/login_screen.dart';

import '../../../core/fakes.dart';
import '../fakes.dart';

Widget buildScreen(FakeAuthRepository repository) {
  return ProviderScope(
    overrides: [
      authRepositoryProvider.overrideWithValue(repository),
      googleIdTokenProviderProvider
          .overrideWithValue(FakeGoogleIdTokenProvider('id-token')),
      tokenStorageProvider.overrideWithValue(InMemoryTokenStorage()),
    ],
    child: const MaterialApp(home: LoginScreen()),
  );
}

void main() {
  testWidgets('shows_login_button_and_calls_repository_on_tap', (tester) async {
    final repository = FakeAuthRepository();
    await tester.pumpWidget(buildScreen(repository));
    // build()が非同期で、最初の1フレームは読み込み中になるため、初期化を待つ
    await tester.pump();

    expect(find.text(loginButtonLabel), findsOneWidget);
    await tester.tap(find.text(loginButtonLabel));
    await tester.pump();

    expect(repository.loggedInWith, ['id-token']);
  });

  testWidgets('shows_error_message_when_login_rejected', (tester) async {
    final repository = FakeAuthRepository(
      error: const AppError(AppErrorKind.unauthorized, 'token rejected'),
    );
    await tester.pumpWidget(buildScreen(repository));
    // build()が非同期で、最初の1フレームは読み込み中になるため、初期化を待つ
    await tester.pump();

    await tester.tap(find.text(loginButtonLabel));
    await tester.pump();
    await tester.pump();

    expect(find.text('token rejected'), findsOneWidget);
    expect(find.text(loginButtonLabel), findsOneWidget);
  });

  testWidgets('shows_retry_button_on_network_error', (tester) async {
    final repository = FakeAuthRepository(
      error: const AppError(AppErrorKind.network, 'Network error'),
    );
    await tester.pumpWidget(buildScreen(repository));
    // build()が非同期で、最初の1フレームは読み込み中になるため、初期化を待つ
    await tester.pump();

    await tester.tap(find.text(loginButtonLabel));
    await tester.pump();
    await tester.pump();

    expect(find.text(loginRetryLabel), findsOneWidget);
  });
}

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/core/session/session_notifier.dart';
import 'package:sns_app/core/storage/token_storage_provider.dart';
import 'package:sns_app/features/auth/domain/auth_repository.dart';
import 'package:sns_app/features/users/domain/user_repository.dart';
import 'package:sns_app/features/users/presentation/settings_screen.dart';

import '../../../core/fakes.dart';
import '../../auth/fakes.dart';
import '../fakes.dart';

Widget buildScreen(FakeUserRepository users, FakeAuthRepository auth) {
  return ProviderScope(
    overrides: [
      userRepositoryProvider.overrideWithValue(users),
      authRepositoryProvider.overrideWithValue(auth),
      tokenStorageProvider
          .overrideWithValue(InMemoryTokenStorage(refreshToken: 'r1')),
    ],
    child: const MaterialApp(home: SettingsScreen()),
  );
}

Future<void> pumpLoggedIn(WidgetTester tester, Widget screen) async {
  await tester.pumpWidget(screen);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('save_sends_edited_display_name', (tester) async {
    final users = FakeUserRepository();
    await pumpLoggedIn(tester, buildScreen(users, FakeAuthRepository()));

    await tester.enterText(find.byType(TextField).first, 'Hanako');
    await tester.tap(find.text(saveLabel));
    await tester.pumpAndSettle();

    expect(users.updates.single.displayName, 'Hanako');
    expect(find.text(savedMessage), findsOneWidget);
  });

  testWidgets('shows_server_message_near_field_on_invalid_input',
      (tester) async {
    final users = FakeUserRepository(
        error: const AppError(AppErrorKind.invalidInput, 'name is empty'));
    await pumpLoggedIn(tester, buildScreen(users, FakeAuthRepository()));

    await tester.tap(find.text(saveLabel));
    await tester.pumpAndSettle();

    expect(find.text('name is empty'), findsWidgets);
  });

  testWidgets('logout_marks_session_logged_out', (tester) async {
    await pumpLoggedIn(
        tester, buildScreen(FakeUserRepository(), FakeAuthRepository()));
    final container =
        ProviderScope.containerOf(tester.element(find.byType(SettingsScreen)));
    container.read(sessionProvider.notifier).markLoggedIn();

    await tester.tap(find.text(logoutLabel));
    await tester.pumpAndSettle();

    expect(container.read(sessionProvider), SessionState.loggedOut);
  });
}

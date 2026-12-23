import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/session/session_notifier.dart';
import 'package:sns_app/core/storage/token_storage_provider.dart';

import '../fakes.dart';

ProviderContainer buildContainer(InMemoryTokenStorage storage) {
  final container = ProviderContainer(
    overrides: [tokenStorageProvider.overrideWithValue(storage)],
  );
  addTearDown(container.dispose);
  return container;
}

void main() {
  test('starts_unknown_then_logged_in_when_refresh_token_saved', () async {
    final container = buildContainer(InMemoryTokenStorage(refreshToken: 'r1'));
    expect(container.read(sessionProvider), SessionState.unknown);

    await pumpEventQueue();

    expect(container.read(sessionProvider), SessionState.loggedIn);
  });

  test('becomes_logged_out_when_no_refresh_token_saved', () async {
    final container = buildContainer(InMemoryTokenStorage());
    container.read(sessionProvider);

    await pumpEventQueue();

    expect(container.read(sessionProvider), SessionState.loggedOut);
  });

  test('mark_logged_in_and_out_change_state', () async {
    final container = buildContainer(InMemoryTokenStorage());
    container.read(sessionProvider);
    await pumpEventQueue();

    container.read(sessionProvider.notifier).markLoggedIn();
    expect(container.read(sessionProvider), SessionState.loggedIn);

    container.read(sessionProvider.notifier).markLoggedOut();
    expect(container.read(sessionProvider), SessionState.loggedOut);
  });
}

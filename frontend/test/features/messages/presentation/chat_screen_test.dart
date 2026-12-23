import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/storage/token_storage_provider.dart';
import 'package:sns_app/core/time/now_provider.dart';
import 'package:sns_app/features/messages/domain/message_repository.dart';
import 'package:sns_app/features/messages/presentation/chat_screen.dart';
import 'package:sns_app/features/messages/presentation/conversations_screen.dart';
import 'package:sns_app/features/messages/presentation/message_notifiers.dart';
import 'package:sns_app/features/users/domain/user_repository.dart';

import '../../../core/fakes.dart';
import '../../users/fakes.dart';
import '../fakes.dart';

final DateTime createdAt = DateTime.utc(2026, 1, 1);

Widget wrap(Widget child, FakeMessageRepository messages, DateTime now) {
  return ProviderScope(
    overrides: [
      messageRepositoryProvider.overrideWithValue(messages),
      userRepositoryProvider.overrideWithValue(FakeUserRepository()),
      tokenStorageProvider.overrideWithValue(InMemoryTokenStorage(refreshToken: 'r1')),
      nowProvider.overrideWithValue(() => now),
    ],
    child: MaterialApp(home: child),
  );
}

void main() {
  testWidgets('shows_delete_button_only_for_own_message_within_24_hours', (tester) async {
    final messages = FakeMessageRepository(messages: [
      makeMessage('mine', senderId: 'me', createdAt: createdAt),
      makeMessage('theirs', senderId: 'peer', createdAt: createdAt),
    ]);

    await tester.pumpWidget(wrap(const ChatScreen(peerId: 'peer'), messages, createdAt.add(const Duration(hours: 1))));
    await tester.pumpAndSettle();

    expect(find.text('text-mine'), findsOneWidget);
    expect(find.text(chatDeleteLabel), findsOneWidget);
  });

  testWidgets('hides_delete_button_after_24_hours', (tester) async {
    final messages = FakeMessageRepository(messages: [makeMessage('mine', createdAt: createdAt)]);

    await tester.pumpWidget(wrap(const ChatScreen(peerId: 'peer'), messages, createdAt.add(const Duration(hours: 25))));
    await tester.pumpAndSettle();

    expect(find.text(chatDeleteLabel), findsNothing);
  });

  testWidgets('send_button_posts_typed_text', (tester) async {
    final messages = FakeMessageRepository();
    await tester.pumpWidget(wrap(const ChatScreen(peerId: 'peer'), messages, createdAt));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField), 'hello');
    await tester.tap(find.text(chatSendLabel));
    await tester.pumpAndSettle();

    expect(messages.sentBodies, ['hello']);
  });

  testWidgets('conversations_screen_lists_peers', (tester) async {
    final messages = FakeMessageRepository(conversations: [makeConversation('u2')]);

    await tester.pumpWidget(wrap(const ConversationsScreen(), messages, createdAt));
    await tester.pumpAndSettle();

    expect(find.text('peer-u2'), findsOneWidget);
    expect(find.text('text-last'), findsOneWidget);
  });

  testWidgets('conversations_screen_shows_empty_text', (tester) async {
    await tester.pumpWidget(wrap(const ConversationsScreen(), FakeMessageRepository(), createdAt));
    await tester.pumpAndSettle();

    expect(find.text('まだありません'), findsOneWidget);
  });
}

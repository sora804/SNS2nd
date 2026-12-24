import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/page_query.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/features/messages/data/api_message_repository.dart';

import '../../../core/fakes.dart';

ApiMessageRepository build(ScriptedAdapter adapter) =>
    ApiMessageRepository(buildTestApiClient(adapter));

Map<String, dynamic> conversationJson() =>
    {'peer': userJson('u2'), 'last_message': messageJson('m1')};

void main() {
  test('send_message_posts_body_and_parses_message', () async {
    final adapter = ScriptedAdapter([FakeResponse(201, messageJson('m1'))]);

    final message = await build(adapter).sendMessage('u2', 'hi');

    expect(message.id, 'm1');
    expect(adapter.requests.single.path, '/conversations/u2/messages');
    expect(adapter.requests.single.data, {'body': 'hi'});
  });

  test('send_message_throws_invalid_input_when_body_empty', () async {
    final repository =
        build(ScriptedAdapter([errorResponse(422, 'invalid_input')]));

    await expectLater(
      repository.sendMessage('u2', ''),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.invalidInput)),
    );
  });

  test('list_conversations_accepts_plain_array', () async {
    final adapter = ScriptedAdapter([
      FakeResponse(200, [conversationJson()])
    ]);

    final conversations = await build(adapter).listConversations();

    expect(conversations.single.peer.id, 'u2');
    expect(conversations.single.lastMessage.body, 'hi m1');
  });

  test('list_conversations_accepts_items_object', () async {
    final adapter = ScriptedAdapter([
      FakeResponse(200, {
        'items': [conversationJson()],
        'next_cursor': null
      }),
    ]);

    expect(await build(adapter).listConversations(), hasLength(1));
  });

  test('list_conversations_throws_unknown_on_unexpected_body', () async {
    final repository = build(ScriptedAdapter([
      const FakeResponse(200, {'x': 1})
    ]));

    await expectLater(
      repository.listConversations(),
      throwsA(
          isA<AppError>().having((e) => e.kind, 'kind', AppErrorKind.unknown)),
    );
  });

  test('list_messages_parses_page', () async {
    final adapter = ScriptedAdapter([
      FakeResponse(200, {
        'items': [messageJson('m1')],
        'next_cursor': 'c'
      }),
    ]);

    final page = await build(adapter).listMessages('u2', const PageQuery());

    expect(page.items.single.id, 'm1');
    expect(page.nextCursor, 'c');
  });

  test('delete_message_throws_deletion_expired_on_409', () async {
    final repository =
        build(ScriptedAdapter([errorResponse(409, 'deletion_expired')]));

    await expectLater(
      repository.deleteMessage('m1'),
      throwsA(isA<AppError>()
          .having((e) => e.kind, 'kind', AppErrorKind.deletionExpired)),
    );
  });
}

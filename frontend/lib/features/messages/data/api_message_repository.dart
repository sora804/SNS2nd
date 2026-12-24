import '../../../core/api/api_client.dart';
import '../../../core/api/api_request.dart';
import '../../../core/api/json_parsing.dart';
import '../../../core/api/page_query.dart';
import '../../../core/api/page_result.dart';
import '../../../core/error/app_error.dart';
import '../domain/message.dart';
import '../domain/message_repository.dart';

const String _invalidListMessage = 'Invalid conversation list';

// DM APIを呼ぶ MessageRepository の実装
class ApiMessageRepository implements MessageRepository {
  ApiMessageRepository(this._apiClient);

  final ApiClient _apiClient;

  @override
  Future<Message> sendMessage(String userId, String body) async {
    final response = await _apiClient.send(ApiRequest(
      method: 'POST',
      path: '/conversations/$userId/messages',
      body: {'body': body},
    ));
    return Message.fromJson(asJsonObject(response));
  }

  // 会話の一覧を取得する。配列でも {"items": [...]} でも受け取れる
  // @return Future<List<Conversation>>: 会話の一覧
  @override
  Future<List<Conversation>> listConversations() async {
    final response = await _apiClient
        .send(const ApiRequest(method: 'GET', path: '/conversations'));
    final rawItems =
        response is Map<String, dynamic> ? response['items'] : response;
    if (rawItems is! List) {
      throw const AppError(AppErrorKind.unknown, _invalidListMessage);
    }
    return parseObjectList(rawItems, Conversation.fromJson);
  }

  @override
  Future<PageResult<Message>> listMessages(
      String userId, PageQuery query) async {
    final response = await _apiClient.send(ApiRequest(
      method: 'GET',
      path: '/conversations/$userId/messages',
      queryParameters: query.toQueryParameters(),
    ));
    return PageResult.fromJson(response, Message.fromJson);
  }

  @override
  Future<void> deleteMessage(String messageId) async {
    await _apiClient
        .send(ApiRequest(method: 'DELETE', path: '/messages/$messageId'));
  }
}

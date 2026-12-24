import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:sns_app/core/api/api_client.dart';
import 'package:sns_app/core/api/token_pair.dart';
import 'package:sns_app/core/api/token_refresher.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/core/storage/token_storage.dart';

// メモリ上に保存するトークン保存先のフェイク
class InMemoryTokenStorage implements TokenStorage {
  InMemoryTokenStorage({this.accessToken, this.refreshToken});

  String? accessToken;
  String? refreshToken;

  @override
  Future<String?> readAccessToken() async => accessToken;

  @override
  Future<String?> readRefreshToken() async => refreshToken;

  @override
  Future<void> saveTokens(TokenPair tokens) async {
    accessToken = tokens.accessToken;
    refreshToken = tokens.refreshToken;
  }

  @override
  Future<void> clear() async {
    accessToken = null;
    refreshToken = null;
  }
}

// 用意した応答を順番に返す HTTP アダプタのフェイク。受け取ったリクエストも記録する
class FakeResponse {
  const FakeResponse(this.statusCode, this.body);
  final int statusCode;
  final Object? body;
}

class ScriptedAdapter implements HttpClientAdapter {
  ScriptedAdapter(this._responses);

  final List<FakeResponse> _responses;
  final List<RequestOptions> requests = [];

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    requests.add(options);

    // 本物のアダプタと同様に本文を最後まで読み、アップロード元ファイルのハンドルを解放する
    // 理由: 読み捨てないと Windows で一時ファイルを削除できず、テストの後片付けが失敗する
    await requestStream?.drain<void>();

    final response = _responses.removeAt(0);
    return ResponseBody.fromString(
      jsonEncode(response.body),
      response.statusCode,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}

// {"error": {"code", "message"}} 形式のエラー応答を作る
FakeResponse errorResponse(int statusCode, String code) {
  return FakeResponse(statusCode, {
    'error': {'code': code, 'message': 'msg-$code'},
  });
}

// フェイクのアダプタとストレージを組み合わせた ApiClient を作る(トークン更新は常に失敗する)
ApiClient buildTestApiClient(ScriptedAdapter adapter,
    {InMemoryTokenStorage? storage}) {
  final tokenStorage =
      storage ?? InMemoryTokenStorage(accessToken: 'a1', refreshToken: 'r1');
  final dio = Dio(BaseOptions(baseUrl: 'http://test'))
    ..httpClientAdapter = adapter;
  final refresher = TokenRefresher(
    tokenStorage: tokenStorage,
    requestRefresh: (_) async =>
        throw const AppError(AppErrorKind.unauthorized, 'x'),
    onSessionExpired: () {},
  );
  return ApiClient(
      dio: dio, tokenStorage: tokenStorage, tokenRefresher: refresher);
}

// テスト用のJSON
Map<String, dynamic> userJson(String id, {String name = 'Taro'}) => {
      'id': id,
      'display_name': name,
      'bio': null,
      'avatar_photo_id': null,
      'created_at': '2026-01-01T00:00:00Z',
    };

Map<String, dynamic> postJson(String id, {String authorId = 'u1'}) => {
      'id': id,
      'author': userJson(authorId),
      'body': 'hello $id',
      'photo_id': null,
      'parent_id': null,
      'reaction_count': 2,
      'my_reaction': false,
      'created_at': '2026-01-01T00:00:00Z',
    };

Map<String, dynamic> messageJson(String id) => {
      'id': id,
      'sender_id': 'u1',
      'recipient_id': 'u2',
      'body': 'hi $id',
      'created_at': '2026-01-01T00:00:00Z',
    };

import 'package:dio/dio.dart';

import '../config.dart';
import '../error/api_error_mapper.dart';
import '../error/app_error.dart';
import '../storage/token_storage.dart';
import 'api_request.dart';
import 'token_refresher.dart';

// HTTPを送る。認証ヘッダーの付与と、401時の更新→1回だけ再送を行う
class ApiClient {
  ApiClient({
    required Dio dio,
    required TokenStorage tokenStorage,
    required TokenRefresher tokenRefresher,
  })  : _dio = dio,
        _tokenStorage = tokenStorage,
        _tokenRefresher = tokenRefresher;

  final Dio _dio;
  final TokenStorage _tokenStorage;
  final TokenRefresher _tokenRefresher;

  // リクエストを送ってレスポンスのボディを返す
  // @param request ApiRequest: 送る内容
  // @return Future<dynamic>: デコード済みのレスポンスボディ。失敗時は AppError
  Future<dynamic> send(ApiRequest request) async {

    // 認証不要のリクエストは、そのまま1回だけ送る
    if (!request.requiresAuth) {
      return _execute(request, null);
    }

    // 1回目を送る。401以外の失敗はそのまま呼び出し元へ
    final usedAccessToken = await _tokenStorage.readAccessToken();
    try {
      return await _execute(request, usedAccessToken);
    } on AppError catch (error) {
      if (error.kind != AppErrorKind.unauthorized) {
        rethrow;
      }
    }

    // 401だったのでトークンを更新して1回だけ再送する(更新も失敗なら unauthorized が投げられる)
    final newAccessToken = await _tokenRefresher.refresh(usedAccessToken);
    return _execute(request, newAccessToken);
  }

  // 実際に1回送り、dioの例外を AppError に変換する
  // @param request ApiRequest: 送る内容
  // @param accessToken String?: 付けるアクセストークン(null なら付けない)
  // @return Future<dynamic>: レスポンスボディ
  Future<dynamic> _execute(ApiRequest request, String? accessToken) async {

    // 認証ヘッダーを組み立てる
    final headers = <String, dynamic>{};
    if (accessToken != null) {
      headers[authorizationHeader] = '$bearerPrefix$accessToken';
    }

    // 送信し、失敗は AppError にする
    try {
      final response = await _dio.request<dynamic>(
        request.path,
        data: request.body,
        queryParameters: request.queryParameters,
        options: Options(
          method: request.method,
          headers: headers,
          responseType: request.expectBytes ? ResponseType.bytes : null,
        ),
      );
      return response.data;
    } on DioException catch (exception) {
      throw mapDioException(exception);
    }
  }
}

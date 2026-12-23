import 'package:dio/dio.dart';

import '../config.dart';
import '../error/api_error_mapper.dart';
import '../error/app_error.dart';
import 'token_pair.dart';

// POST /auth/refresh を呼ぶ。認証ヘッダーを付けない素の Dio を渡すこと(401の再帰を防ぐため)
// @param dio Dio: インターセプターなしの Dio
// @param refreshToken String: 保存してあるリフレッシュトークン
// @return Future<TokenPair>: 新しいトークンの組。失敗時は AppError
Future<TokenPair> requestTokenRefresh(Dio dio, String refreshToken) async {

  // リフレッシュAPIを呼び、通信エラーは AppError に変換する
  try {
    final response = await dio.post<Map<String, dynamic>>(
      refreshPath,
      data: {'refresh_token': refreshToken},
    );
    return TokenPair.fromJson(response.data!);
  } on DioException catch (exception) {
    throw mapDioException(exception);
  } on TypeError {
    throw const AppError(AppErrorKind.unknown, 'Invalid refresh response');
  }
}

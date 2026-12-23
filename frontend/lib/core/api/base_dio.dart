import 'package:dio/dio.dart';

import '../config.dart';

// 接続先とタイムアウトを設定した Dio を作る(app.dart で組み立てる際に使う)
// @return Dio: 共通設定済みの Dio
Dio createBaseDio() {
  return Dio(
    BaseOptions(
      baseUrl: '$apiBaseUrl$apiPathPrefix',
      connectTimeout: const Duration(seconds: connectTimeoutSeconds),
      receiveTimeout: const Duration(seconds: receiveTimeoutSeconds),
    ),
  );
}

import 'dart:convert';

import 'package:dio/dio.dart';

import 'app_error.dart';

// APIのエラーコード(2system-design.md の「エラーコード」)
const String _errorBodyKey = 'error';
const String _errorCodeKey = 'code';
const String _errorMessageKey = 'message';

const Map<String, AppErrorKind> _kindByErrorCode = {
  'unauthorized': AppErrorKind.unauthorized,
  'forbidden': AppErrorKind.forbidden,
  'not_found': AppErrorKind.notFound,
  'deletion_expired': AppErrorKind.deletionExpired,
  'invalid_input': AppErrorKind.invalidInput,
};

const String _networkErrorMessage = 'Network error';
const String _unknownErrorMessage = 'Unknown error';

const Set<DioExceptionType> _networkExceptionTypes = {
  DioExceptionType.connectionTimeout,
  DioExceptionType.sendTimeout,
  DioExceptionType.receiveTimeout,
  DioExceptionType.connectionError,
};

// dioの例外を AppError に変換する
// @param exception DioException: dioが投げた例外
// @return AppError: 画面が分岐できる種類つきのエラー
AppError mapDioException(DioException exception) {

  // 通信自体の失敗(タイムアウト・接続不可)はネットワークエラーにする
  if (_networkExceptionTypes.contains(exception.type)) {
    return const AppError(AppErrorKind.network, _networkErrorMessage);
  }

  // レスポンスが {"error": {"code", "message"}} の形でなければ不明なエラーにする
  final body = _decodeBody(exception.response?.data);
  if (body is! Map<String, dynamic>) {
    return const AppError(AppErrorKind.unknown, _unknownErrorMessage);
  }
  final error = body[_errorBodyKey];
  if (error is! Map<String, dynamic>) {
    return const AppError(AppErrorKind.unknown, _unknownErrorMessage);
  }

  // code を種類に変換する。未知のコードは unknown にする
  final kind = _kindByErrorCode[error[_errorCodeKey]] ?? AppErrorKind.unknown;
  final message = error[_errorMessageKey];
  return AppError(kind, message is String ? message : _unknownErrorMessage);
}

// バイト列で受け取ったエラー応答をJSONに戻す。戻せなければ null
// @param data Object?: レスポンスのボディ
// @return Object?: デコード後のボディ
Object? _decodeBody(Object? data) {
  if (data is! List<int>) {
    return data;
  }
  try {
    return jsonDecode(utf8.decode(data));
  } on FormatException {
    return null;
  }
}

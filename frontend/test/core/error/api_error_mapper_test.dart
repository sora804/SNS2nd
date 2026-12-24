import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/error/api_error_mapper.dart';
import 'package:sns_app/core/error/app_error.dart';

// 指定のレスポンスつきの DioException を作る
DioException badResponse(Object? body) {
  final options = RequestOptions(path: '/x');
  return DioException(
    requestOptions: options,
    type: DioExceptionType.badResponse,
    response:
        Response<Object?>(requestOptions: options, statusCode: 400, data: body),
  );
}

void main() {
  group('mapDioException', () {
    const codeToKind = {
      'unauthorized': AppErrorKind.unauthorized,
      'forbidden': AppErrorKind.forbidden,
      'not_found': AppErrorKind.notFound,
      'deletion_expired': AppErrorKind.deletionExpired,
      'invalid_input': AppErrorKind.invalidInput,
    };

    codeToKind.forEach((code, kind) {
      test('maps_error_code_$code', () {
        final error = mapDioException(badResponse({
          'error': {'code': code, 'message': 'hello'},
        }));
        expect(error.kind, kind);
        expect(error.message, 'hello');
      });
    });

    test('maps_unknown_code_to_unknown', () {
      final error = mapDioException(badResponse({
        'error': {'code': 'something_new', 'message': 'm'},
      }));
      expect(error.kind, AppErrorKind.unknown);
    });

    test('maps_body_without_error_key_to_unknown', () {
      expect(mapDioException(badResponse({'detail': 'x'})).kind,
          AppErrorKind.unknown);
    });

    test('maps_non_json_body_to_unknown', () {
      expect(mapDioException(badResponse('plain text')).kind,
          AppErrorKind.unknown);
    });

    for (final type in [
      DioExceptionType.connectionTimeout,
      DioExceptionType.sendTimeout,
      DioExceptionType.receiveTimeout,
      DioExceptionType.connectionError,
    ]) {
      test('maps_${type.name}_to_network', () {
        final exception = DioException(
            requestOptions: RequestOptions(path: '/x'), type: type);
        expect(mapDioException(exception).kind, AppErrorKind.network);
      });
    }
  });
}

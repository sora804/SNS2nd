import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/core/error/error_message.dart';

void main() {
  test('maps_each_kind_to_its_message', () {
    expect(buildErrorMessage(const AppError(AppErrorKind.forbidden, 'x')),
        forbiddenMessage);
    expect(buildErrorMessage(const AppError(AppErrorKind.notFound, 'x')),
        notFoundMessage);
    expect(buildErrorMessage(const AppError(AppErrorKind.deletionExpired, 'x')),
        deletionExpiredMessage);
    expect(buildErrorMessage(const AppError(AppErrorKind.network, 'x')),
        networkMessage);
    expect(buildErrorMessage(const AppError(AppErrorKind.unknown, 'x')),
        unknownMessage);
  });

  test('invalid_input_shows_server_message', () {
    expect(
        buildErrorMessage(
            const AppError(AppErrorKind.invalidInput, 'body is empty')),
        'body is empty');
  });
}

import 'app_error.dart';

const String forbiddenMessage = '権限がありません';
const String notFoundMessage = '見つかりません';
const String deletionExpiredMessage = '削除できる時間を過ぎました';
const String networkMessage = '通信に失敗しました。もう一度お試しください';
const String unknownMessage = 'エラーが発生しました';

// エラーの種類から画面に出す文言を決める(2system-design.md の「エラー表示」)
// @param error AppError: 発生したエラー
// @return String: 表示する文言
String buildErrorMessage(AppError error) {
  switch (error.kind) {
    case AppErrorKind.forbidden:
      return forbiddenMessage;
    case AppErrorKind.notFound:
      return notFoundMessage;
    case AppErrorKind.deletionExpired:
      return deletionExpiredMessage;
    case AppErrorKind.network:
      return networkMessage;
    case AppErrorKind.invalidInput:
      return error.message;
    case AppErrorKind.unauthorized:
    case AppErrorKind.unknown:
      return unknownMessage;
  }
}

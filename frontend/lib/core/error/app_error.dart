// 画面が分岐に使うエラーの種類(2system-design.md の「エラー表示」の表に対応)
enum AppErrorKind {
  unauthorized,
  forbidden,
  notFound,
  deletionExpired,
  invalidInput,
  network,
  unknown,
}

// APIや通信の失敗を表す例外。画面は kind で分岐し、message を表示に使う
class AppError implements Exception {
  const AppError(this.kind, this.message);

  final AppErrorKind kind;
  final String message;

  @override
  String toString() => 'AppError(${kind.name}: $message)';
}

import '../config.dart';

// 削除対象(投稿やDM)の持ち主と作成時刻
class DeleteTarget {
  const DeleteTarget({required this.ownerId, required this.createdAt});

  final String ownerId;
  final DateTime createdAt;
}

// 削除ボタンを表示するかの判定。見た目だけの判定で、拒否の判断はAPIの409/403が行う
class DeleteButtonRule {
  const DeleteButtonRule();

  // 本人かつ作成から24時間以内なら true
  // @param target DeleteTarget: 削除対象
  // @param currentUserId String: ログイン中のユーザーID
  // @param now DateTime: 現在時刻(テストで固定できるよう引数で受け取る)
  // @return bool: 表示するなら true
  bool isVisible(DeleteTarget target, String currentUserId, DateTime now) {
    if (target.ownerId != currentUserId) {
      return false;
    }
    final elapsed = now.difference(target.createdAt);
    return elapsed <= const Duration(hours: deletableHours);
  }
}

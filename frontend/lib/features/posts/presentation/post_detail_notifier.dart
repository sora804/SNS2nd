import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/error/app_error.dart';
import '../domain/post.dart';
import '../domain/post_repository.dart';
import '../domain/reaction_toggle.dart';
import 'post_list_notifiers.dart';

// 投稿詳細画面の投稿本体(引数は投稿ID)
class PostDetailNotifier extends AutoDisposeFamilyAsyncNotifier<Post, String> {
  @override
  Future<Post> build(String arg) {
    return ref.read(postRepositoryProvider).getPost(arg);
  }

  // リアクションを付け外しする
  // @return Future<AppError?>: 成功なら null、失敗ならそのエラー
  Future<AppError?> toggleReaction() async {
    final current = state.valueOrNull;
    if (current == null) {
      return null;
    }
    try {
      state = AsyncData(
          await applyReactionToggle(ref.read(postRepositoryProvider), current));
      return null;
    } on AppError catch (error) {
      return error;
    }
  }

  // 投稿を削除し、成功したらタイムラインを取得し直させる
  // @return Future<AppError?>: 成功なら null、失敗ならそのエラー(409は24時間経過)
  Future<AppError?> delete() async {
    try {
      await ref.read(postRepositoryProvider).deletePost(arg);
      ref.invalidate(timelineProvider);
      ref.invalidate(userPostsProvider);
      return null;
    } on AppError catch (error) {
      return error;
    }
  }
}

final postDetailProvider = AsyncNotifierProvider.autoDispose
    .family<PostDetailNotifier, Post, String>(PostDetailNotifier.new);

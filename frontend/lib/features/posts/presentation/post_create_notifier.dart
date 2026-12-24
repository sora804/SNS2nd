import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/error/app_error.dart';
import '../domain/post.dart';
import '../domain/post_repository.dart';
import 'post_list_notifiers.dart';

// 投稿作成画面の状態
class PostCreateState {
  const PostCreateState({
    this.photoPath,
    this.isSubmitting = false,
    this.error,
    this.isDone = false,
  });

  final String? photoPath;
  final bool isSubmitting;
  final AppError? error;
  final bool isDone;
}

// 投稿作成画面(返信も同じ画面)
class PostCreateNotifier extends AutoDisposeNotifier<PostCreateState> {
  @override
  PostCreateState build() => const PostCreateState();

  // 写真を選ぶ。取り消したら何も変えない
  // @return Future<void>: なし
  Future<void> pickPhoto() async {
    final path = await ref.read(photoPickerProvider).pickPhotoPath();
    if (path == null) {
      return;
    }
    state = PostCreateState(photoPath: path);
  }

  // 選んだ写真を外す
  // @return void: なし
  void removePhoto() {
    state = const PostCreateState();
  }

  // 写真があればアップロードしてから投稿する。成功したら一覧を取得し直させる
  // @param body String: 本文
  // @param parentId String?: 返信先の投稿ID。通常の投稿なら null
  // @return Future<void>: なし(結果は state に入る)
  Future<void> submit(String body, String? parentId) async {
    // 送信中にする
    final photoPath = state.photoPath;
    state = PostCreateState(photoPath: photoPath, isSubmitting: true);

    // 写真→投稿の順に送る。失敗したら写真は残したままエラーを持つ
    final repository = ref.read(postRepositoryProvider);
    try {
      final photoId = photoPath == null
          ? null
          : await repository.uploadPhoto(PhotoInput(path: photoPath));
      await repository.createPost(
          PostInput(body: body, photoId: photoId, parentId: parentId));
    } on AppError catch (error) {
      state = PostCreateState(photoPath: photoPath, error: error);
      return;
    }

    // 成功したら一覧を古い扱いにして完了にする
    ref.invalidate(timelineProvider);
    ref.invalidate(repliesProvider);
    ref.invalidate(userPostsProvider);
    state = const PostCreateState(isDone: true);
  }
}

final postCreateProvider =
    NotifierProvider.autoDispose<PostCreateNotifier, PostCreateState>(
        PostCreateNotifier.new);

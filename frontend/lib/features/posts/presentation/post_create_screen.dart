import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/error/app_error.dart';
import '../../../core/error/error_message.dart';
import 'post_create_notifier.dart';

const String postCreateTitle = '投稿';
const String postBodyHint = 'いまどうしてる?';
const String postSubmitLabel = '投稿する';
const String pickPhotoLabel = '写真を選ぶ';
const String removePhotoLabel = '写真を外す';
const String photoSelectedText = '写真を選択中';
const double postCreatePadding = 16;

// 投稿作成画面。parentId があれば返信
class PostCreateScreen extends ConsumerStatefulWidget {
  const PostCreateScreen({this.parentId, super.key});

  final String? parentId;

  @override
  ConsumerState<PostCreateScreen> createState() => _PostCreateScreenState();
}

class _PostCreateScreenState extends ConsumerState<PostCreateScreen> {
  final TextEditingController _controller = TextEditingController();

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // 完了したら前の画面へ戻る
    ref.listen(postCreateProvider, (_, next) {
      if (next.isDone) {
        context.pop();
      }
    });

    final state = ref.watch(postCreateProvider);
    final notifier = ref.read(postCreateProvider.notifier);
    final error = state.error;
    // 422は入力欄の近くに、それ以外は文言で表示する
    final isInputError = error?.kind == AppErrorKind.invalidInput;

    return Scaffold(
      appBar: AppBar(title: const Text(postCreateTitle)),
      body: ListView(
        padding: const EdgeInsets.all(postCreatePadding),
        children: [
          TextField(
            controller: _controller,
            maxLines: null,
            decoration: InputDecoration(
              hintText: postBodyHint,
              errorText: isInputError ? error!.message : null,
            ),
          ),
          if (error != null && !isInputError) Text(buildErrorMessage(error)),
          if (state.photoPath != null) ...[
            const Text(photoSelectedText),
            TextButton(
                onPressed: notifier.removePhoto,
                child: const Text(removePhotoLabel)),
          ] else
            TextButton(
                onPressed: notifier.pickPhoto,
                child: const Text(pickPhotoLabel)),
          ElevatedButton(
            onPressed: state.isSubmitting
                ? null
                : () => notifier.submit(_controller.text, widget.parentId),
            child: const Text(postSubmitLabel),
          ),
        ],
      ),
    );
  }
}

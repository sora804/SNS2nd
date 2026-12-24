import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/error/error_message.dart';
import '../../../core/error/app_error.dart';
import '../../../core/paging/paged_notifier.dart';
import '../../../core/widgets/paged_list_view.dart';
import '../domain/post.dart';
import '../domain/post_repository.dart';

const double photoMaxHeight = 240;

// 写真のバイト列(認証が必要なのでAPI経由で取得する)
final photoBytesProvider = FutureProvider.autoDispose.family<Uint8List, String>(
  (ref, photoId) => ref.watch(postRepositoryProvider).fetchPhoto(photoId),
);

// 写真を表示する
class PhotoView extends ConsumerWidget {
  const PhotoView({required this.photoId, super.key});

  final String photoId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return ref.watch(photoBytesProvider(photoId)).when(
          loading: () => const SizedBox(
              height: photoMaxHeight,
              child: Center(child: CircularProgressIndicator())),
          error: (_, __) => const Icon(Icons.broken_image),
          data: (bytes) =>
              Image.memory(bytes, height: photoMaxHeight, fit: BoxFit.cover),
        );
  }
}

// 投稿1件の表示(著者、本文、写真、リアクション)
class PostTile extends StatelessWidget {
  const PostTile(
      {required this.post,
      required this.onToggleReaction,
      this.onTap,
      super.key});

  final Post post;
  final VoidCallback onToggleReaction;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              GestureDetector(
                onTap: () => context.push('/users/${post.author.id}'),
                child: Text(post.author.displayName,
                    style: const TextStyle(fontWeight: FontWeight.bold)),
              ),
              Text(post.body),
              if (post.photoId != null) PhotoView(photoId: post.photoId!),
              Row(
                children: [
                  IconButton(
                    key: const Key('reaction_button'),
                    icon: Icon(post.myReaction
                        ? Icons.favorite
                        : Icons.favorite_border),
                    onPressed: onToggleReaction,
                  ),
                  Text('${post.reactionCount}'),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

// 投稿の一覧(タイムライン・返信・ユーザーの投稿で共通)
class PostListView extends StatelessWidget {
  const PostListView({
    required this.state,
    required this.onLoadMore,
    required this.onRetry,
    required this.onToggleReaction,
    this.header,
    super.key,
  });

  final AsyncValue<PagedState<Post>> state;
  final VoidCallback onLoadMore;
  final VoidCallback onRetry;
  final Future<AppError?> Function(Post post) onToggleReaction;
  final Widget? header;

  @override
  Widget build(BuildContext context) {
    return PagedListView<Post>(
      state: state,
      onLoadMore: onLoadMore,
      onRetry: onRetry,
      header: header,
      itemBuilder: (context, post) => PostTile(
        post: post,
        onTap: () => context.push('/posts/${post.id}'),
        onToggleReaction: () async {
          final error = await onToggleReaction(post);
          if (error == null || !context.mounted) {
            return;
          }
          ScaffoldMessenger.of(context)
              .showSnackBar(SnackBar(content: Text(buildErrorMessage(error))));
        },
      ),
    );
  }
}

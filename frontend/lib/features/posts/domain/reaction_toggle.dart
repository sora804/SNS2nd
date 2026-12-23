import 'post.dart';
import 'post_repository.dart';

// リアクションの付け外しをAPIに反映し、更新後の Post を返す
// @param repository PostRepository: 投稿リポジトリ
// @param post Post: 対象の投稿(今の状態)
// @return Future<Post>: リアクションを反転させた投稿。API失敗時は AppError
Future<Post> applyReactionToggle(PostRepository repository, Post post) async {
  final reacted = !post.myReaction;
  if (reacted) {
    await repository.setReaction(post.id);
  } else {
    await repository.removeReaction(post.id);
  }
  return post.withMyReaction(reacted);
}

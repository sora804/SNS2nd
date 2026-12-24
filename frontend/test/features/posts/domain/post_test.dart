import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/features/posts/domain/post.dart';
import 'package:sns_app/features/posts/domain/reaction_toggle.dart';

import '../fakes.dart';

void main() {
  test('with_my_reaction_adds_one_to_count', () {
    final updated = makePost('p1', count: 2).withMyReaction(true);
    expect(updated.myReaction, isTrue);
    expect(updated.reactionCount, 3);
  });

  test('with_my_reaction_removes_one_from_count', () {
    expect(
        makePost('p1', reacted: true, count: 2)
            .withMyReaction(false)
            .reactionCount,
        1);
  });

  test('with_my_reaction_is_unchanged_when_same_value', () {
    final post = makePost('p1', reacted: true, count: 2);
    expect(identical(post.withMyReaction(true), post), isTrue);
  });

  test('post_input_json_omits_null_fields', () {
    expect(const PostInput(body: 'a').toJson(), {'body': 'a'});
    expect(
      const PostInput(body: 'a', photoId: 'p', parentId: 'q').toJson(),
      {'body': 'a', 'photo_id': 'p', 'parent_id': 'q'},
    );
  });

  test('apply_reaction_toggle_sets_when_not_reacted', () async {
    final repository = FakePostRepository();
    final updated = await applyReactionToggle(repository, makePost('p1'));
    expect(repository.reactionsSet, ['p1']);
    expect(updated.myReaction, isTrue);
  });

  test('apply_reaction_toggle_removes_when_reacted', () async {
    final repository = FakePostRepository();
    final updated =
        await applyReactionToggle(repository, makePost('p1', reacted: true));
    expect(repository.reactionsRemoved, ['p1']);
    expect(updated.myReaction, isFalse);
  });
}

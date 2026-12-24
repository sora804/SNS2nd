import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/page_query.dart';
import 'package:sns_app/core/api/page_result.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/features/follows/domain/follow_repository.dart';
import 'package:sns_app/features/follows/presentation/follow_notifiers.dart';
import 'package:sns_app/features/users/domain/user.dart';

// フォローリポジトリのフェイク。error があれば操作で投げる
class FakeFollowRepository implements FollowRepository {
  FakeFollowRepository({this.error});

  final Object? error;
  final List<String> followed = [];
  final List<String> unfollowed = [];

  void _throwIfNeeded() {
    final failure = error;
    if (failure != null) {
      throw failure;
    }
  }

  @override
  Future<void> follow(String userId) async {
    _throwIfNeeded();
    followed.add(userId);
  }

  @override
  Future<void> unfollow(String userId) async {
    _throwIfNeeded();
    unfollowed.add(userId);
  }

  @override
  Future<PageResult<User>> listFollowing(String userId, PageQuery query) async {
    return PageResult(items: [
      User(id: 'f1', displayName: 'F1', createdAt: DateTime.utc(2026))
    ]);
  }

  @override
  Future<PageResult<User>> listFollowers(String userId, PageQuery query) async {
    return const PageResult(items: []);
  }
}

ProviderContainer buildContainer(FakeFollowRepository repository) {
  final container = ProviderContainer(
      overrides: [followRepositoryProvider.overrideWithValue(repository)]);
  addTearDown(container.dispose);
  return container;
}

void main() {
  test('follow_and_unfollow_return_null_on_success', () async {
    final repository = FakeFollowRepository();
    final notifier =
        buildContainer(repository).read(followActionProvider.notifier);

    expect(await notifier.follow('u2'), isNull);
    expect(await notifier.unfollow('u2'), isNull);
    expect(repository.followed, ['u2']);
    expect(repository.unfollowed, ['u2']);
  });

  test('follow_returns_error_on_failure', () async {
    final repository =
        FakeFollowRepository(error: const AppError(AppErrorKind.notFound, 'x'));
    final notifier =
        buildContainer(repository).read(followActionProvider.notifier);

    final error = await notifier.follow('nobody');

    expect(error?.kind, AppErrorKind.notFound);
  });

  test('following_list_loads_users_of_given_user', () async {
    final container = buildContainer(FakeFollowRepository());
    container.listen(followingListProvider('u1'), (_, __) {});

    final state = await container.read(followingListProvider('u1').future);

    expect(state.items.single.id, 'f1');
  });

  test('followers_list_is_empty_when_no_followers', () async {
    final container = buildContainer(FakeFollowRepository());
    container.listen(followersListProvider('u1'), (_, __) {});

    final state = await container.read(followersListProvider('u1').future);

    expect(state.items, isEmpty);
  });
}

import 'package:sns_app/features/users/domain/user.dart';
import 'package:sns_app/features/users/domain/user_repository.dart';

// ユーザーリポジトリのフェイク。error があれば更新で投げる
class FakeUserRepository implements UserRepository {
  FakeUserRepository({this.error});

  final Object? error;
  final List<ProfileInput> updates = [];

  User _user(String id, String name) =>
      User(id: id, displayName: name, createdAt: DateTime.utc(2026, 1, 1));

  @override
  Future<User> getMe() async => _user('me', 'Me');

  @override
  Future<User> getUser(String userId) async => _user(userId, 'user-$userId');

  @override
  Future<User> updateProfile(ProfileInput input) async {
    final failure = error;
    if (failure != null) {
      throw failure;
    }
    updates.add(input);
    return _user('me', input.displayName ?? 'Me');
  }
}

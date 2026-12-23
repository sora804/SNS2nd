import 'package:sns_app/core/api/token_pair.dart';
import 'package:sns_app/features/auth/domain/auth_repository.dart';
import 'package:sns_app/features/auth/domain/google_id_token_provider.dart';

// 認証リポジトリのフェイク。error があれば login で投げる
class FakeAuthRepository implements AuthRepository {
  FakeAuthRepository({this.error});

  final Object? error;
  final List<String> loggedInWith = [];

  @override
  Future<TokenPair> loginWithGoogle(String idToken) async {
    loggedInWith.add(idToken);
    final failure = error;
    if (failure != null) {
      throw failure;
    }
    return const TokenPair(accessToken: 'a', refreshToken: 'r');
  }

  @override
  Future<void> logout() async {}
}

// IDトークン取得のフェイク。idToken が null なら取り消し扱い
class FakeGoogleIdTokenProvider implements GoogleIdTokenProvider {
  FakeGoogleIdTokenProvider(this.idToken);

  final String? idToken;

  @override
  Future<String?> fetchIdToken() async => idToken;
}

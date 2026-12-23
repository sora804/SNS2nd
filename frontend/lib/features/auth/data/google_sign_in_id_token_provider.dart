import 'package:google_sign_in/google_sign_in.dart';

import '../../../core/error/app_error.dart';
import '../domain/google_id_token_provider.dart';

const String _googleSignInFailedMessage = 'Google sign-in failed';

// google_sign_in パッケージで IDトークンを得る実装
class GoogleSignInIdTokenProvider implements GoogleIdTokenProvider {
  GoogleSignInIdTokenProvider(this._googleSignIn);

  final GoogleSignIn _googleSignIn;

  // Googleのログイン画面を出してIDトークンを返す
  // @return Future<String?>: IDトークン。取り消しは null。失敗時は AppError
  @override
  Future<String?> fetchIdToken() async {
    try {
      final account = await _googleSignIn.signIn();
      if (account == null) {
        return null;
      }
      final authentication = await account.authentication;
      return authentication.idToken;
    } on Exception {
      throw const AppError(AppErrorKind.unknown, _googleSignInFailedMessage);
    }
  }
}

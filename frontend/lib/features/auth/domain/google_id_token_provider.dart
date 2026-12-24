import 'package:flutter_riverpod/flutter_riverpod.dart';

// Googleログインを行ってIDトークンを得る窓口(インターフェース)
abstract class GoogleIdTokenProvider {
  // IDトークンを返す。ユーザーが取り消したら null。失敗時は AppError
  Future<String?> fetchIdToken();
}

// 実装は app.dart で override する
final googleIdTokenProviderProvider = Provider<GoogleIdTokenProvider>(
  (ref) => throw UnimplementedError(
      'googleIdTokenProviderProvider must be overridden'),
);

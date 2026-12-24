import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/error/app_error.dart';
import 'login_notifier.dart';

const String loginTitle = 'SNS';
const String loginButtonLabel = 'Googleでログイン';
const String loginRetryLabel = '再試行';
const String loginFailedMessage = 'ログインに失敗しました';
const double loginSpacing = 16;

// ログイン画面。成功後の遷移はルーターがログイン状態を見て行う
class LoginScreen extends ConsumerWidget {
  const LoginScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(loginNotifierProvider);
    final error = state.error;

    // 通信エラーは再試行ボタン、それ以外はメッセージを出す
    final isNetworkError =
        error is AppError && error.kind == AppErrorKind.network;
    final errorText = error is AppError ? error.message : loginFailedMessage;

    return Scaffold(
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(loginTitle),
            const SizedBox(height: loginSpacing),
            if (state.hasError) Text(errorText),
            const SizedBox(height: loginSpacing),
            if (state.isLoading)
              const CircularProgressIndicator()
            else
              ElevatedButton(
                onPressed: () =>
                    ref.read(loginNotifierProvider.notifier).login(),
                child:
                    Text(isNetworkError ? loginRetryLabel : loginButtonLabel),
              ),
          ],
        ),
      ),
    );
  }
}

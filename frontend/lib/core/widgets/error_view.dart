import 'package:flutter/material.dart';

import '../error/app_error.dart';
import '../error/error_message.dart';

const String retryLabel = '再試行';

// エラー文言と再試行ボタンを出す
class ErrorView extends StatelessWidget {
  const ErrorView({required this.error, required this.onRetry, super.key});

  final Object error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final message = error is AppError
        ? buildErrorMessage(error as AppError)
        : unknownMessage;
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(message),
          TextButton(onPressed: onRetry, child: const Text(retryLabel)),
        ],
      ),
    );
  }
}

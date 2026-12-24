import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/error/error_message.dart';
import '../../../core/widgets/error_view.dart';
import '../../auth/presentation/logout_notifier.dart';
import '../domain/user.dart';
import 'current_user_notifier.dart';

const String settingsTitle = '設定';
const String displayNameLabel = '表示名';
const String bioLabel = '自己紹介';
const String saveLabel = '保存';
const String logoutLabel = 'ログアウト';
const String savedMessage = '保存しました';
const double settingsPadding = 16;

// 設定画面。表示名と自己紹介の更新、ログアウト
class SettingsScreen extends ConsumerWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final userState = ref.watch(currentUserProvider);
    return Scaffold(
      appBar: AppBar(title: const Text(settingsTitle)),
      body: userState.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => ErrorView(
            error: error, onRetry: () => ref.invalidate(currentUserProvider)),
        data: (user) => _SettingsForm(user: user),
      ),
    );
  }
}

class _SettingsForm extends ConsumerStatefulWidget {
  const _SettingsForm({required this.user});

  final User user;

  @override
  ConsumerState<_SettingsForm> createState() => _SettingsFormState();
}

class _SettingsFormState extends ConsumerState<_SettingsForm> {
  late final TextEditingController _displayNameController;
  late final TextEditingController _bioController;
  String? _fieldError;

  @override
  void initState() {
    super.initState();
    _displayNameController =
        TextEditingController(text: widget.user.displayName);
    _bioController = TextEditingController(text: widget.user.bio ?? '');
  }

  @override
  void dispose() {
    _displayNameController.dispose();
    _bioController.dispose();
    super.dispose();
  }

  // 保存する。422は入力欄の近く、それ以外はスナックバーで表示する
  Future<void> _save() async {
    final input = ProfileInput(
      displayName: _displayNameController.text,
      bio: _bioController.text,
    );
    final error =
        await ref.read(currentUserProvider.notifier).updateProfile(input);
    if (!mounted) {
      return;
    }
    setState(() => _fieldError = error?.message);
    final message = error == null ? savedMessage : buildErrorMessage(error);
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(settingsPadding),
      children: [
        TextField(
          controller: _displayNameController,
          decoration: InputDecoration(
              labelText: displayNameLabel, errorText: _fieldError),
        ),
        TextField(
          controller: _bioController,
          decoration: const InputDecoration(labelText: bioLabel),
        ),
        const SizedBox(height: settingsPadding),
        ElevatedButton(onPressed: _save, child: const Text(saveLabel)),
        TextButton(
          onPressed: () => ref.read(logoutNotifierProvider.notifier).logout(),
          child: const Text(logoutLabel),
        ),
      ],
    );
  }
}

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'core/widgets/error_view.dart';
import 'features/messages/presentation/conversations_screen.dart';
import 'features/posts/presentation/timeline_screen.dart';
import 'features/users/presentation/current_user_notifier.dart';
import 'features/users/presentation/profile_screen.dart';

const String timelineTabLabel = 'タイムライン';
const String messagesTabLabel = 'DM';
const String profileTabLabel = 'プロフィール';

// 下部タブ(タイムライン / DM一覧 / 自分のプロフィール)
class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: IndexedStack(
        index: _index,
        children: const [
          TimelineScreen(),
          ConversationsScreen(),
          _MyProfileTab()
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (index) => setState(() => _index = index),
        destinations: const [
          NavigationDestination(
              icon: Icon(Icons.home), label: timelineTabLabel),
          NavigationDestination(
              icon: Icon(Icons.mail), label: messagesTabLabel),
          NavigationDestination(
              icon: Icon(Icons.person), label: profileTabLabel),
        ],
      ),
    );
  }
}

// 自分のプロフィール(自分のIDを取得してから表示する)
class _MyProfileTab extends ConsumerWidget {
  const _MyProfileTab();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return ref.watch(currentUserProvider).when(
          loading: () => const Center(child: CircularProgressIndicator()),
          error: (error, _) => ErrorView(
              error: error, onRetry: () => ref.invalidate(currentUserProvider)),
          data: (user) => ProfileScreen(userId: user.id),
        );
  }
}

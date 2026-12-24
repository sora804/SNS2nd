import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:google_sign_in/google_sign_in.dart';
import 'package:image_picker/image_picker.dart';

import 'core/api/api_providers.dart';
import 'core/config.dart';
import 'core/routing/redirect_rule.dart';
import 'core/session/session_notifier.dart';
import 'core/storage/token_storage_provider.dart';
import 'features/auth/data/api_auth_repository.dart';
import 'features/auth/data/google_sign_in_id_token_provider.dart';
import 'features/auth/domain/auth_repository.dart';
import 'features/auth/domain/google_id_token_provider.dart';
import 'features/auth/presentation/login_screen.dart';
import 'features/follows/data/api_follow_repository.dart';
import 'features/follows/domain/follow_repository.dart';
import 'features/follows/presentation/follow_list_screen.dart';
import 'features/messages/data/api_message_repository.dart';
import 'features/messages/domain/message_repository.dart';
import 'features/messages/presentation/chat_screen.dart';
import 'features/posts/data/api_post_repository.dart';
import 'features/posts/data/image_picker_photo_picker.dart';
import 'features/posts/domain/post_repository.dart';
import 'features/posts/presentation/post_create_screen.dart';
import 'features/posts/presentation/post_detail_screen.dart';
import 'features/users/data/api_user_repository.dart';
import 'features/users/domain/user_repository.dart';
import 'features/users/presentation/profile_screen.dart';
import 'features/users/presentation/settings_screen.dart';
import 'home_shell.dart';

// 実装を domain のインターフェースに差し込む(依存の組み立て)
final List<Override> appOverrides = [
  authRepositoryProvider.overrideWith(
    (ref) => ApiAuthRepository(
        ref.watch(apiClientProvider), ref.watch(tokenStorageProvider)),
  ),
  googleIdTokenProviderProvider.overrideWith(
    (ref) => GoogleSignInIdTokenProvider(
      GoogleSignIn(
          scopes: googleSignInScopes, serverClientId: googleServerClientId),
    ),
  ),
  userRepositoryProvider
      .overrideWith((ref) => ApiUserRepository(ref.watch(apiClientProvider))),
  postRepositoryProvider
      .overrideWith((ref) => ApiPostRepository(ref.watch(apiClientProvider))),
  photoPickerProvider
      .overrideWith((ref) => ImagePickerPhotoPicker(ImagePicker())),
  followRepositoryProvider
      .overrideWith((ref) => ApiFollowRepository(ref.watch(apiClientProvider))),
  messageRepositoryProvider.overrideWith(
      (ref) => ApiMessageRepository(ref.watch(apiClientProvider))),
];

// ログイン状態に応じて画面を切り替えるルーター
final routerProvider = Provider<GoRouter>((ref) {
  // ログイン状態が変わったらリダイレクトを再評価させる
  final refresh = ValueNotifier<int>(0);
  ref.listen(sessionProvider, (_, __) => refresh.value++);
  ref.onDispose(refresh.dispose);

  return GoRouter(
    initialLocation: splashRoute,
    refreshListenable: refresh,
    redirect: (context, state) =>
        resolveRedirect(ref.read(sessionProvider), state.matchedLocation),
    routes: [
      GoRoute(path: splashRoute, builder: (_, __) => const _SplashScreen()),
      GoRoute(path: loginRoute, builder: (_, __) => const LoginScreen()),
      GoRoute(path: homeRoute, builder: (_, __) => const HomeShell()),
      GoRoute(path: settingsRoute, builder: (_, __) => const SettingsScreen()),
      // '/posts/new' は '/posts/:id' より先に書く(newがIDとして解釈されないように)
      GoRoute(
        path: newPostRoute,
        builder: (_, state) => PostCreateScreen(
            parentId: state.uri.queryParameters[parentQueryKey]),
      ),
      GoRoute(
        path: '/posts/:id',
        builder: (_, state) =>
            PostDetailScreen(postId: state.pathParameters['id']!),
      ),
      GoRoute(
        path: '/users/:id',
        builder: (_, state) =>
            ProfileScreen(userId: state.pathParameters['id']!),
      ),
      GoRoute(
        path: '/users/:id/following',
        builder: (_, state) => FollowListScreen(
            userId: state.pathParameters['id']!, showFollowers: false),
      ),
      GoRoute(
        path: '/users/:id/followers',
        builder: (_, state) => FollowListScreen(
            userId: state.pathParameters['id']!, showFollowers: true),
      ),
      GoRoute(
        path: '/chats/:id',
        builder: (_, state) => ChatScreen(peerId: state.pathParameters['id']!),
      ),
    ],
  );
});

class SnsApp extends ConsumerWidget {
  const SnsApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return MaterialApp.router(routerConfig: ref.watch(routerProvider));
  }
}

class _SplashScreen extends StatelessWidget {
  const _SplashScreen();

  @override
  Widget build(BuildContext context) {
    return const Scaffold(body: Center(child: CircularProgressIndicator()));
  }
}

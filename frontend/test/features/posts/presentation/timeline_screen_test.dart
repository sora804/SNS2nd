import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/api/page_result.dart';
import 'package:sns_app/core/error/app_error.dart';
import 'package:sns_app/core/error/error_message.dart';
import 'package:sns_app/core/widgets/error_view.dart';
import 'package:sns_app/features/posts/domain/post_repository.dart';
import 'package:sns_app/features/posts/presentation/timeline_screen.dart';

import '../fakes.dart';

Widget buildScreen(FakePostRepository repository) {
  return ProviderScope(
    overrides: [postRepositoryProvider.overrideWithValue(repository)],
    child: const MaterialApp(home: TimelineScreen()),
  );
}

void main() {
  testWidgets('shows_posts_from_repository', (tester) async {
    final repository = FakePostRepository(pages: [
      PageResult(items: [makePost('p1')])
    ]);

    await tester.pumpWidget(buildScreen(repository));
    await tester.pumpAndSettle();

    expect(find.text('body-p1'), findsOneWidget);
    expect(find.text('user-u1'), findsOneWidget);
  });

  testWidgets('shows_empty_text_when_no_posts', (tester) async {
    await tester.pumpWidget(buildScreen(FakePostRepository()));
    await tester.pumpAndSettle();

    expect(find.text('まだありません'), findsOneWidget);
  });

  testWidgets('tapping_reaction_button_increments_count', (tester) async {
    final repository = FakePostRepository(pages: [
      PageResult(items: [makePost('p1', count: 2)])
    ]);
    await tester.pumpWidget(buildScreen(repository));
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const Key('reaction_button')));
    await tester.pumpAndSettle();

    expect(find.text('3'), findsOneWidget);
    expect(repository.reactionsSet, ['p1']);
  });

  testWidgets('shows_snack_bar_when_reaction_fails', (tester) async {
    final repository = FakePostRepository(
      pages: [
        PageResult(items: [makePost('p1')])
      ],
      error: const AppError(AppErrorKind.forbidden, 'x'),
    );
    await tester.pumpWidget(buildScreen(repository));
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const Key('reaction_button')));
    await tester.pump();

    expect(find.text(forbiddenMessage), findsOneWidget);
  });

  testWidgets('shows_error_view_with_retry_when_load_fails', (tester) async {
    // pages が空だと取得時に例外になる
    await tester.pumpWidget(buildScreen(FakePostRepository(pages: [])));
    await tester.pumpAndSettle();

    expect(find.byType(ErrorView), findsOneWidget);
    expect(find.text(retryLabel), findsOneWidget);
  });
}

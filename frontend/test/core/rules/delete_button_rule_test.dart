import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/config.dart';
import 'package:sns_app/core/rules/delete_button_rule.dart';

void main() {
  final createdAt = DateTime.utc(2026, 1, 1);
  final target = DeleteTarget(ownerId: 'u1', createdAt: createdAt);
  const rule = DeleteButtonRule();

  test('visible_for_owner_within_deletable_hours', () {
    expect(
        rule.isVisible(
            target, 'u1', createdAt.add(const Duration(hours: deletableHours))),
        isTrue);
  });

  test('hidden_for_owner_after_deletable_hours', () {
    final now =
        createdAt.add(const Duration(hours: deletableHours, seconds: 1));
    expect(rule.isVisible(target, 'u1', now), isFalse);
  });

  test('hidden_for_other_user', () {
    expect(rule.isVisible(target, 'u2', createdAt), isFalse);
  });
}

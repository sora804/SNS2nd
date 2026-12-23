import 'package:flutter_test/flutter_test.dart';
import 'package:sns_app/core/config.dart';
import 'package:sns_app/core/routing/redirect_rule.dart';
import 'package:sns_app/core/session/session_notifier.dart';

void main() {
  test('unknown_session_redirects_to_splash', () {
    expect(resolveRedirect(SessionState.unknown, homeRoute), splashRoute);
  });

  test('unknown_session_stays_on_splash', () {
    expect(resolveRedirect(SessionState.unknown, splashRoute), isNull);
  });

  test('logged_out_redirects_to_login_from_any_page', () {
    expect(resolveRedirect(SessionState.loggedOut, homeRoute), loginRoute);
  });

  test('logged_out_stays_on_login', () {
    expect(resolveRedirect(SessionState.loggedOut, loginRoute), isNull);
  });

  test('logged_in_leaves_login_and_splash_for_home', () {
    expect(resolveRedirect(SessionState.loggedIn, loginRoute), homeRoute);
    expect(resolveRedirect(SessionState.loggedIn, splashRoute), homeRoute);
  });

  test('logged_in_stays_on_other_pages', () {
    expect(resolveRedirect(SessionState.loggedIn, homeRoute), isNull);
  });
}

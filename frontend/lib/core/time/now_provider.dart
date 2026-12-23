import 'package:flutter_riverpod/flutter_riverpod.dart';

// 現在時刻を返す関数。テストでは固定値に差し替える
final nowProvider = Provider<DateTime Function()>((ref) => DateTime.now);

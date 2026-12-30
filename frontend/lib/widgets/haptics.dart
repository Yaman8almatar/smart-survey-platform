import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';

/// A light tick when an answer is chosen; nothing on the web.
void selectionHaptic() {
  if (!kIsWeb) HapticFeedback.selectionClick();
}

/// One success pulse when answers are sent; nothing on the web.
void successHaptic() {
  if (!kIsWeb) HapticFeedback.successNotification();
}

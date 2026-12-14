import 'package:flutter/material.dart';

import '../../theme/app_theme.dart';
import '../../theme/tokens.dart';
import '../answer/survey_parts.dart';

/// Board A-10: the note that an invitation waits, on log-in and profile.
class InvitationBanner extends StatelessWidget {
  const InvitationBanner({super.key, required this.text});

  /// Corner radius on board A-10; no shared token has this value.
  static const double _radius = 10;

  final String text;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      liveRegion: true,
      child: Container(
        width: double.infinity,
        padding: const EdgeInsetsDirectional.all(SsSpace.s3),
        decoration: BoxDecoration(
          color: SsColors.accentTint,
          border: Border.all(color: SsColors.accent, width: SsLayout.hairline),
          borderRadius: BorderRadius.circular(_radius),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Icon(
              Icons.mail_outline,
              size: SsLayout.iconMedium,
              color: SsColors.ink,
            ),
            const SizedBox(width: SsSpace.s2),
            Expanded(
              child: Text(
                text,
                style: SsType.body.copyWith(color: SsColors.ink),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Board A-10: why an invitation cannot open its survey, and the way back.
class InvitationMessageScreen extends StatelessWidget {
  const InvitationMessageScreen({
    super.key,
    required this.icon,
    required this.text,
  });

  /// Icon circle and icon sizes on board A-10.
  static const double _circle = 72;
  static const double _iconSize = 36;

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Smart Survey')),
      body: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsetsDirectional.all(SsSpace.s4),
          child: ConstrainedBox(
            constraints: const BoxConstraints(
              maxWidth: SsLayout.contentMaxWidth,
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  width: _circle,
                  height: _circle,
                  decoration: const BoxDecoration(
                    color: SsColors.brandTint,
                    shape: BoxShape.circle,
                  ),
                  child: Icon(icon, size: _iconSize, color: SsColors.brand),
                ),
                const SizedBox(height: SsSpace.s4),
                Text(
                  text,
                  textAlign: TextAlign.center,
                  style: SsType.heading.copyWith(color: SsColors.ink),
                ),
              ],
            ),
          ),
        ),
      ),
      bottomNavigationBar: AnswerBottomBar(
        children: [
          FilledButton(
            onPressed: () => backToSurveys(context),
            child: const Text('Go to my surveys'),
          ),
        ],
      ),
    );
  }
}

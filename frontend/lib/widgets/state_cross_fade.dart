import 'package:flutter/widgets.dart';

import '../theme/tokens.dart';

/// M3: cross-fades between loading, error, empty and content; each state's
/// child carries its own key. Under reduced motion the new state shows at once.
class StateCrossFade extends StatelessWidget {
  const StateCrossFade({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    return AnimatedSwitcher(
      duration: SsMotion.of(context, SsMotion.standard),
      switchInCurve: SsMotion.standardCurve,
      switchOutCurve: SsMotion.standardCurve,
      layoutBuilder: topCenterLayout,
      child: child,
    );
  }
}

/// Stacks the outgoing and incoming children from the top, as lists read.
Widget topCenterLayout(Widget? current, List<Widget> previous) {
  return Stack(
    alignment: AlignmentDirectional.topCenter,
    children: [...previous, ?current],
  );
}

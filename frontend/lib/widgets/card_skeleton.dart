import 'package:flutter/material.dart';

import '../theme/tokens.dart';

/// Loading placeholder shaped like a list of cards; it pulses only while shown.
class CardListSkeleton extends StatefulWidget {
  const CardListSkeleton({super.key, this.cards = 3, this.heading = true});

  /// How many card shapes to draw.
  final int cards;

  /// Draws a heading bar above the cards.
  final bool heading;

  @override
  State<CardListSkeleton> createState() => _CardListSkeletonState();
}

class _CardListSkeletonState extends State<CardListSkeleton>
    with SingleTickerProviderStateMixin {
  static const double _dimmest = 0.5;

  late final AnimationController _pulse = AnimationController(
    vsync: this,
    duration: SsMotion.pulse,
    value: 1,
  );
  late final Animation<double> _opacity = Tween<double>(
    begin: _dimmest,
    end: 1,
  ).animate(_pulse);

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final animate = SsMotion.of(context, SsMotion.pulse) > Duration.zero;
    if (animate && !_pulse.isAnimating) {
      _pulse.repeat(reverse: true);
    } else if (!animate) {
      _pulse
        ..stop()
        ..value = 1;
    }
  }

  @override
  void dispose() {
    _pulse.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ExcludeSemantics(
      child: FadeTransition(
        opacity: _opacity,
        // Scroll view only so short screens clip instead of overflowing.
        child: SingleChildScrollView(
          physics: const NeverScrollableScrollPhysics(),
          padding: const EdgeInsetsDirectional.all(SsSpace.s4),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (widget.heading) ...[
                const _Bar(widthFactor: 0.6, height: SsSpace.s8),
                const SizedBox(height: SsSpace.s6),
              ],
              for (var i = 0; i < widget.cards; i++) ...[
                const _CardShape(),
                const SizedBox(height: SsSpace.s4),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

/// A card outline with a title line, a body line and a short meta line.
class _CardShape extends StatelessWidget {
  const _CardShape();

  @override
  Widget build(BuildContext context) {
    return const DecoratedBox(
      decoration: ShapeDecoration(
        color: SsColors.surfaceRaised,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.all(Radius.circular(SsRadius.md)),
          side: BorderSide(color: SsColors.line),
        ),
      ),
      child: Padding(
        padding: EdgeInsetsDirectional.all(SsSpace.s4),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _Bar(widthFactor: 0.55, height: SsSpace.s4),
            SizedBox(height: SsSpace.s2),
            _Bar(widthFactor: 0.9),
            SizedBox(height: SsSpace.s3),
            _Bar(widthFactor: 0.4),
          ],
        ),
      ),
    );
  }
}

class _Bar extends StatelessWidget {
  const _Bar({required this.widthFactor, this.height = SsLayout.skeletonLine});

  final double widthFactor;
  final double height;

  @override
  Widget build(BuildContext context) {
    return FractionallySizedBox(
      alignment: AlignmentDirectional.centerStart,
      widthFactor: widthFactor,
      child: SizedBox(
        height: height,
        child: const DecoratedBox(
          decoration: BoxDecoration(
            color: SsColors.line,
            borderRadius: BorderRadius.all(Radius.circular(SsRadius.sm)),
          ),
        ),
      ),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smart_survey_app/theme/app_theme.dart';
import 'package:smart_survey_app/theme/tokens.dart';
import 'package:smart_survey_app/widgets/answer_option.dart';

Widget _host(Widget child) => MaterialApp(
  theme: AppTheme.light(),
  home: Scaffold(body: child),
);

BoxDecoration _checkDecoration(WidgetTester tester) {
  final box = tester.widget<AnimatedContainer>(
    find.descendant(
      of: find.byType(AnswerOption),
      matching: find.byType(AnimatedContainer),
    ),
  );
  return box.decoration! as BoxDecoration;
}

void main() {
  group('AnswerOption multiple (FR-17)', () {
    testWidgets('is checked but not in a mutually exclusive group', (
      tester,
    ) async {
      final semantics = tester.ensureSemantics();
      await tester.pumpWidget(
        _host(
          AnswerOption(
            label: 'Crowding',
            selected: true,
            multiple: true,
            onTap: () {},
          ),
        ),
      );

      expect(
        tester.getSemantics(find.byType(AnswerOption)),
        isSemantics(
          label: 'Crowding',
          isInMutuallyExclusiveGroup: false,
          hasCheckedState: true,
          isChecked: true,
          hasTapAction: true,
        ),
      );
      semantics.dispose();
    });

    testWidgets('the default keeps the exclusive-group semantics', (
      tester,
    ) async {
      final semantics = tester.ensureSemantics();
      await tester.pumpWidget(
        _host(AnswerOption(label: 'Taxi', selected: false, onTap: () {})),
      );

      expect(
        tester.getSemantics(find.byType(AnswerOption)),
        isSemantics(
          label: 'Taxi',
          isInMutuallyExclusiveGroup: true,
          hasCheckedState: true,
          isChecked: false,
          hasTapAction: true,
        ),
      );
      semantics.dispose();
    });

    testWidgets('the check is a rounded square of the same size', (
      tester,
    ) async {
      await tester.pumpWidget(
        _host(
          AnswerOption(
            label: 'Crowding',
            selected: true,
            multiple: true,
            onTap: () {},
          ),
        ),
      );

      final decoration = _checkDecoration(tester);
      expect(decoration.shape, BoxShape.rectangle);
      expect(decoration.borderRadius, BorderRadius.circular(SsRadius.sm));
      expect(
        tester.getSize(
          find.descendant(
            of: find.byType(AnswerOption),
            matching: find.byType(AnimatedContainer),
          ),
        ),
        const Size(SsLayout.answerCheck, SsLayout.answerCheck),
      );
    });

    testWidgets('the default check stays a circle', (tester) async {
      await tester.pumpWidget(
        _host(AnswerOption(label: 'Taxi', selected: true, onTap: () {})),
      );

      final decoration = _checkDecoration(tester);
      expect(decoration.shape, BoxShape.circle);
      expect(decoration.borderRadius, isNull);
    });
  });
}

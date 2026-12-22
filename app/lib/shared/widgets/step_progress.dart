import 'package:flutter/material.dart';
import '../../core/theme/otd_tokens.dart';

class StepProgress extends StatelessWidget {
  final int currentStep; // 1-based (e.g. 1, 2, 3...)
  final int totalSteps;
  final String? stepLabel;
  final VoidCallback? onBack;

  const StepProgress({
    super.key,
    required this.currentStep,
    required this.totalSteps,
    this.stepLabel,
    this.onBack,
  });

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);

    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (stepLabel != null || onBack != null) ...[
          Row(children: [
            if (onBack != null) IconButton(tooltip: 'Back', onPressed: onBack,
              icon: Icon(Icons.arrow_back_rounded, color: colors.textPrimary)),
            Expanded(child: Text(stepLabel ?? 'Step $currentStep of $totalSteps', textAlign: TextAlign.center,
              style: OtdTokens.label(color: colors.textSecondary, letterSpacing: .5))),
            if (onBack != null) const SizedBox(width: 48),
          ]),
          const SizedBox(height: 12),
        ],
        // Segmented capsules
        Row(
          children: List.generate(totalSteps, (index) {
            final isCompleted = index < currentStep;
            return Expanded(
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 160),
                curve: Curves.easeInOut,
                height: 3,
                margin: EdgeInsets.only(
                  right: index == totalSteps - 1 ? 0 : 6,
                ),
                decoration: BoxDecoration(
                  color: isCompleted ? colors.accent : colors.border,
                  borderRadius: BorderRadius.circular(3),
                  boxShadow: isCompleted
                      ? [
                          BoxShadow(
                            color: colors.accent.withValues(alpha: 0.04),
                            blurRadius: 4,
                            offset: const Offset(0, 1),
                          ),
                        ]
                      : null,
                ),
              ),
            );
          }),
        ),
      ],
    );
  }
}

import 'package:flutter/material.dart';
import '../../core/theme/otd_tokens.dart';

class OtdChip extends StatelessWidget {
  final String label;
  final bool isSelected;
  final VoidCallback? onTap;
  final Widget? icon;
  final Widget? badge;
  final double height;
  final EdgeInsetsGeometry padding;

  const OtdChip({
    super.key,
    required this.label,
    this.isSelected = false,
    this.onTap,
    this.icon,
    this.badge,
    this.height = 38.0,
    this.padding = const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
  });

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);

    final bg = isSelected ? colors.accentTint : colors.card;
    final borderColor = isSelected ? colors.accent : colors.border;
    final textColor = isSelected ? (colors.isDark ? colors.accent : OtdTokens.goldDeep) : colors.textSecondary;

    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(OtdTokens.radiusChip),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 140),
          curve: Curves.easeInOut,
          constraints: BoxConstraints(minHeight: height ?? 36),
          padding: padding,
          decoration: BoxDecoration(
            color: bg,
            borderRadius: BorderRadius.circular(OtdTokens.radiusChip),
            border: Border.all(
              color: borderColor,
              width: 1,
            ),
            boxShadow: const [],
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              if (icon != null) ...[
                icon!,
                const SizedBox(width: 6),
              ],
              Flexible(child: Text(
                label,
                style: OtdTokens.label(
                  color: textColor,
                  weight: isSelected ? FontWeight.w600 : FontWeight.w500,
                ),
              )),
              if (badge != null) ...[
                const SizedBox(width: 6),
                badge!,
              ],
            ],
          ),
        ),
      ),
    );
  }
}

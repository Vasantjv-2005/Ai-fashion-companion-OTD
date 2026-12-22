import 'package:flutter/material.dart';
import 'package:iconsax/iconsax.dart';
import '../../core/theme/otd_tokens.dart';

class OtdBottomNav extends StatelessWidget {
  final int currentIndex;
  final ValueChanged<int> onTabSelected;
  final VoidCallback onCreatePressed;

  const OtdBottomNav({
    super.key,
    required this.currentIndex,
    required this.onTabSelected,
    required this.onCreatePressed,
  });

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);

    return Container(
      decoration: BoxDecoration(
        color: colors.card,
        border: Border(
          top: BorderSide(
            color: colors.border,
            width: 1.0,
          ),
        ),
        boxShadow: [
          BoxShadow(
            color: colors.isDark
                ? Colors.black.withValues(alpha: 0.4)
                : const Color(0xFF1C1612).withValues(alpha: 0.04),
            blurRadius: 16,
            offset: const Offset(0, -4),
          ),
        ],
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceAround,
                children: [
                  _NavTabItem(
                    icon: Iconsax.home,
                    label: 'Home',
                    isSelected: currentIndex == 0,
                    onTap: () => onTabSelected(0),
                  ),
                  _NavTabItem(
                    icon: Iconsax.bag_2,
                    label: 'Closet',
                    isSelected: currentIndex == 1,
                    onTap: () => onTabSelected(1),
                  ),
                  IconButton.filled(
                    tooltip: 'Plan an outfit',
                    style: IconButton.styleFrom(
                      backgroundColor: OtdTokens.gold,
                      foregroundColor: OtdTokens.espresso,
                      minimumSize: const Size.square(48),
                    ),
                    onPressed: onCreatePressed,
                    icon: const Icon(Iconsax.add, size: 26),
                  ),
                  _NavTabItem(
                    icon: Iconsax.magic_star,
                    label: 'Stylist',
                    isSelected: currentIndex == 2,
                    onTap: () => onTabSelected(2),
                  ),
                  _NavTabItem(
                    icon: Iconsax.user,
                    label: 'Profile',
                    isSelected: currentIndex == 3,
                    onTap: () => onTabSelected(3),
                  ),
                ],
          ),
        ),
      ),
    );
  }
}

class _NavTabItem extends StatelessWidget {
  final IconData icon;
  final String label;
  final bool isSelected;
  final VoidCallback onTap;

  const _NavTabItem({
    required this.icon,
    required this.label,
    required this.isSelected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);
    final color = isSelected ? colors.textPrimary : colors.textSecondary;
    final compact = MediaQuery.textScalerOf(context).scale(12) * 4.6 >
        (MediaQuery.sizeOf(context).width - 56) / 4;

    return Expanded(
      child: Semantics(
        selected: isSelected,
        button: true,
        label: compact ? label : null,
        child: Tooltip(
          message: compact ? label : '',
          excludeFromSemantics: true,
          child: InkWell(
            onTap: onTap,
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 48),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(icon, size: 22, color: color),
                  if (!compact) ...[
                    const SizedBox(height: 3),
                    Text(
                      label,
                      textAlign: TextAlign.center,
                      style: OtdTokens.label(
                        color: color,
                        weight: isSelected ? FontWeight.w700 : FontWeight.w500,
                        letterSpacing: 0.2,
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

import 'package:flutter/material.dart';
import '../../core/theme/otd_tokens.dart';

class SelectableTile extends StatelessWidget {
  final String title;
  final String? subtitle;
  final Widget? icon;
  final String? imageUrl;
  final bool isSelected;
  final VoidCallback onTap;
  final double? height;
  final EdgeInsetsGeometry padding;

  const SelectableTile({
    super.key,
    required this.title,
    this.subtitle,
    this.icon,
    this.imageUrl,
    required this.isSelected,
    required this.onTap,
    this.height,
    this.padding = const EdgeInsets.all(13),
  });

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);

    final ink = colors.textPrimary;
    final radius = BorderRadius.circular(16);
    return Semantics(
      selected: isSelected, button: true,
      child: Material(color: colors.card, borderRadius: radius,
        child: InkWell(borderRadius: radius, onTap: onTap,
          child: AnimatedContainer(
            duration: Duration(milliseconds: MediaQuery.disableAnimationsOf(context) ? 0 : 150),
            constraints: BoxConstraints(minHeight: height ?? 0),
            padding: padding,
            decoration: BoxDecoration(borderRadius: radius,
              color: isSelected ? colors.accentTint : Colors.transparent,
              border: Border.all(color: isSelected ? colors.accent : colors.border, width: 1.2)),
            child: Column(mainAxisSize: MainAxisSize.min, mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                if (imageUrl != null) ...[
                  ClipRRect(borderRadius: BorderRadius.circular(10), child: Image.network(imageUrl!,
                    height: 70, fit: BoxFit.cover, cacheWidth: 420,
                    errorBuilder: (_, error, stack) => SizedBox(height: 70,
                      child: Icon(Icons.checkroom, color: colors.textMuted)))),
                  const SizedBox(height: 10),
                ],
                Row(children: [
                  if (icon != null) ...[icon!, const SizedBox(width: 8)],
                  Expanded(child: Text(title, style: OtdTokens.bodyMedium(color: ink, weight: FontWeight.w600))),
                  if (isSelected) ...[const SizedBox(width: 4), Icon(Icons.check_circle, color: colors.accent, size: 18)],
                ]),
                if (subtitle != null) ...[
                  const SizedBox(height: 5),
                  Text(subtitle!, style: OtdTokens.bodySmall(color: colors.textMuted)),
                ],
              ]),
          ),
        ),
      ),
    );
  }
}

/// Selection grids share the available width but never impose a height on text.
class ChoiceLayout extends StatelessWidget {
  final int itemCount;
  final IndexedWidgetBuilder itemBuilder;
  const ChoiceLayout({super.key, required this.itemCount, required this.itemBuilder});

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(builder: (context, box) {
      final scaled = MediaQuery.textScalerOf(context).scale(14) / 14;
      final columns = ((box.maxWidth + 12) / (166 * scaled)).floor().clamp(1, 3);
      final width = (box.maxWidth - (columns - 1) * 12) / columns;
      return Wrap(spacing: 12, runSpacing: 12, children: [
        for (var i = 0; i < itemCount; i++)
          SizedBox(width: width, child: itemBuilder(context, i)),
      ]);
    });
  }
}

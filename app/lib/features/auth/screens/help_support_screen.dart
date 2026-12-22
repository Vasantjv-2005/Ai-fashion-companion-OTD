import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:iconsax/iconsax.dart';
import '../../../core/theme/otd_tokens.dart';

class HelpSupportScreen extends StatelessWidget {
  const HelpSupportScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);

    return Scaffold(
      backgroundColor: colors.canvas,
      appBar: AppBar(
        backgroundColor: colors.canvas,
        elevation: 0,
        leading: IconButton(
          icon: Icon(Icons.arrow_back_rounded, size: 20, color: colors.textPrimary),
          tooltip: 'Back',
          onPressed: () => context.pop(),
        ),
        title: Text('Help', maxLines: 1, overflow: TextOverflow.ellipsis,
          style: OtdTokens.headingSmall(color: colors.textPrimary, weight: FontWeight.w700)),
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.symmetric(
            horizontal: OtdTokens.screenPaddingH,
            vertical: 16,
          ),
          children: [
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: colors.card,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: colors.border),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(
                          color: colors.accent.withValues(alpha: 0.15),
                          shape: BoxShape.circle,
                        ),
                        child: Icon(Iconsax.magic_star, color: colors.accent, size: 24),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Using OTD',
                              style: OtdTokens.headingSmall(color: colors.textPrimary),
                            ),
                            Text(
                              'How OTD curates your daily look',
                              style: OtdTokens.caption(color: colors.textSecondary),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Common questions about your closet.',
                    style: OtdTokens.bodyMedium(color: colors.textSecondary),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            _buildFaq(
              question: 'How does OTD match outfits to weather and venues?',
              answer:
                  'The planner matches pieces in your closet to the occasion and temperature. Weather is sample data in this build.',
              colors: colors,
            ),
            const SizedBox(height: 12),

            _buildFaq(
              question: 'How do I add pieces to my Digital Closet?',
              answer:
                  'Open Closet and tap +, then choose Camera or Gallery. Review the details before saving.',
              colors: colors,
            ),
            const SizedBox(height: 12),

            _buildFaq(
              question: 'What is Cost-Per-Wear (CPW) and how is it calculated?',
              answer:
                  'CPW measures wardrobe investment efficiency. It is calculated by dividing an item\'s estimated retail purchase price by the total number of logged wears. Over time, frequently styled signature pieces achieve an ultra-low CPW.',
              colors: colors,
            ),
            const SizedBox(height: 12),

            _buildFaq(
              question: 'Can I use OTD completely offline?',
              answer:
                  'The demo works with local wardrobe data. Online images, recognition and connected account transfers require a connection.',
              colors: colors,
            ),
            const SizedBox(height: 24),

            Text('Testing OTD 1.1.0', style: OtdTokens.headingSmall(color: colors.textPrimary)),
              const SizedBox(height: 8),
              Text('If something looks wrong, note your phone model, text size and theme. Include a screenshot with personal details covered.',
                style: OtdTokens.bodyMedium(color: colors.textSecondary)),
              const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  Widget _buildFaq({
    required String question,
    required String answer,
    required OtdColors colors,
  }) {
    return Material(
                    color: colors.card, clipBehavior: Clip.antiAlias,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16),
                      side: BorderSide(color: colors.border)),
                    child: ExpansionTile(
        tilePadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
        childrenPadding: const EdgeInsets.only(left: 16, right: 16, bottom: 16),
        title: Text(
          question,
          style: OtdTokens.bodyMedium(color: colors.textPrimary, weight: FontWeight.w600),
        ),
        iconColor: colors.accent,
        collapsedIconColor: colors.textSecondary,
        children: [
          Text(
            answer,
            style: OtdTokens.bodySmall(color: colors.textSecondary),
          ),
        ],
      ),
    );
  }
}

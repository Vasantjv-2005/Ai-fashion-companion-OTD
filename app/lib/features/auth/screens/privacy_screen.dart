import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:iconsax/iconsax.dart';
import '../../../core/theme/otd_tokens.dart';

class PrivacyScreen extends StatelessWidget {
  const PrivacyScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);

    return Scaffold(
      backgroundColor: colors.canvas,
      appBar: AppBar(
        backgroundColor: colors.canvas,
        elevation: 0,
        leading: IconButton(
          icon: Icon(Icons.arrow_back_ios_new, size: 20, color: colors.textPrimary),
          tooltip: 'Back',
          onPressed: () => context.pop(),
        ),
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'TRANSPARENCY & DATA',
              style: OtdTokens.caption(
                color: colors.accent,
                weight: FontWeight.w700,
              ).copyWith(letterSpacing: 2.0),
            ),
            Text(
              'Privacy & Local Storage',
              style: OtdTokens.headingSmall(color: colors.textPrimary, weight: FontWeight.w700),
            ),
          ],
        ),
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
                borderRadius: BorderRadius.circular(20),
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
                        child: Icon(Iconsax.shield_security, color: colors.accent, size: 24),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Demo and connected modes',
                              style: OtdTokens.headingSmall(color: colors.textPrimary),
                            ),
                            Text(
                              'Where your information goes',
                              style: OtdTokens.caption(color: colors.textSecondary),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 18),
                  Text(
                    'OTD is engineered with privacy as a foundational principle. Here is exactly how your information is handled:',
                    style: OtdTokens.bodyMedium(color: colors.textSecondary),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            _buildCard(
              icon: Iconsax.document_upload,
              title: 'Wardrobe Photos & Garment Media',
              content:
                  'Demo wardrobe entries stay on this device. Connected wardrobe changes go to the account service. Using online recognition or photo upload sends the selected image to the service.',
              colors: colors,
            ),
            const SizedBox(height: 14),

            _buildCard(
              icon: Iconsax.profile_circle,
              title: 'Biometric & Style Preferences',
              content:
                  'Profile preferences are stored locally. Upload profile shares your display name and color palette. This action excludes measurements and photos.',
              colors: colors,
            ),
            const SizedBox(height: 14),

            _buildCard(
              icon: Iconsax.cloud_cross,
              title: 'Network access',
              content:
                  'Connected mode uses the account service for sign-in, wardrobe and selected transfers. Merging looks sends titles, occasions and account garment references. Fonts and external images can also use the network.',
              colors: colors,
            ),
            const SizedBox(height: 14),

            _buildCard(
              icon: Iconsax.trash,
              title: 'Resetting the demo',
              content:
                  'Reset demo restores sample wardrobe entries and clears demo saved and recent looks. It leaves local photos, profile settings and account data in place. Removing a saved look locally does not delete the account copy.',
              colors: colors,
            ),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  Widget _buildCard({
    required IconData icon,
    required String title,
    required String content,
    required OtdColors colors,
  }) {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: colors.card,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 20, color: colors.accent),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  title,
                  style: OtdTokens.bodyLarge(color: colors.textPrimary, weight: FontWeight.w700),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            content,
            style: OtdTokens.bodySmall(color: colors.textSecondary),
          ),
        ],
      ),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:iconsax/iconsax.dart';
import '../../../core/theme/otd_tokens.dart';
import '../../../core/theme/theme_provider.dart';
import '../../../shared/widgets/otd_button.dart';
import '../../outfits/outfits_repository.dart';
import '../../wardrobe/wardrobe_repository.dart';

import '../auth_repository.dart';
import '../auth_state_provider.dart';
import '../../outfits/account_sync.dart';

class SettingsScreen extends ConsumerStatefulWidget {
  const SettingsScreen({super.key});

  @override
  ConsumerState<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends ConsumerState<SettingsScreen> {
  bool _busy = false;
  String _message = '';

  Future<void> _transfer(String action) async {
    if (_busy) return;
    final auth = ref.read(authRepositoryProvider);
    final user = ref.read(authNotifierProvider).state.user;
    if (auth is! AccountRepository || user == null) return;
    final sync = AccountSync(auth, user.id);
    setState(() { _busy = true; _message = 'Working…'; });
    var result = 'Transfer failed. Please retry.';
    try {
      final profile = ref.read(userProfileProvider);
      if (action == 'upload') {
        await sync.upload(profile.name, profile.palettePreferences);
        result = 'Account profile updated.';
      } else if (action == 'load') {
        final updated = await sync.download(profile);
        if (!mounted || auth.epoch != sync.epoch) return;
        if (!identical(profile, ref.read(userProfileProvider))) {
          throw const AccountError('Profile changed. Please retry.');
        }
        final saved = await ref.read(userProfileProvider.notifier).saveProfile(updated);
        result = saved ? 'Profile loaded.' : 'Loaded for this session only.';
      } else {
        final wardrobe = ref.read(wardrobeProvider).asData?.value;
        if (wardrobe == null) throw const AccountError('Open your wardrobe and retry.');
        final local = ref.read(savedLooksProvider);
        final batch = await sync.merge(wardrobe, local);
        if (!mounted || auth.epoch != sync.epoch) return;
        if (!identical(local, ref.read(savedLooksProvider))) {
          throw const AccountError('Looks changed. Please retry.');
        }
        final saved = ref.read(savedLooksProvider.notifier);
        for (final look in batch.incoming) {
          if (!saved.isSaved(look.id)) saved.toggleSave(look);
        }
        result = '${batch.sent} uploaded · ${batch.incoming.length} loaded · ${batch.skipped} skipped';
      }
    } on AccountError catch (e) {
      result = e.statusCode == 404 && action == 'load' ? 'Upload a profile first.' : e.message;
    } catch (_) {
      result = 'Transfer incomplete. Refresh your wardrobe and retry.';
    } finally {
      if (mounted) setState(() { _busy = false; _message = auth.epoch == sync.epoch ? result : ''; });
    }
  }

  Future<void> _confirmClearData(OtdColors colors) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: colors.card,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        title: Text(
          'Reset demo wardrobe and looks?',
          style: OtdTokens.headingSmall(color: colors.textPrimary),
        ),
        content: Text(
          'Restore sample garments and clear saved and recent demo looks. Photos, profiles and account data are kept.',
          style: OtdTokens.bodyMedium(color: colors.textSecondary),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: Text('Cancel', style: TextStyle(color: colors.textMuted)),
          ),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Reset demo', style: TextStyle(color: Colors.redAccent, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );

    if (confirmed == true && mounted && ref.read(authRepositoryProvider) is! AccountRepository) {
      await ref.read(wardrobeProvider.notifier).resetToDefaults();
      if (!mounted) return;
      ref.read(savedLooksProvider.notifier).clearAll();
      ref.read(recentLooksProvider.notifier).clearAll();
      final messenger = ScaffoldMessenger.of(context);
      messenger.showSnackBar(
        const SnackBar(
          content: Text('Demo wardrobe and looks reset.'),
          backgroundColor: Color(0xFF1C1612),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);
    final connected = ref.watch(authRepositoryProvider) is AccountRepository;
    if (connected) {
      ref.watch(wardrobeProvider);
      ref.watch(savedLooksProvider);
      ref.watch(userProfileProvider);
    }
    final themeMode = ref.watch(themeModeProvider);
    final isDark = themeMode == ThemeMode.dark;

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
              'APPLICATION PREFERENCES',
              style: OtdTokens.caption(
                color: colors.accent,
                weight: FontWeight.w700,
              ).copyWith(letterSpacing: 2.0),
            ),
            Text(
              'Settings',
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
            // Appearance Section
            _buildSectionHeader('Appearance & Aesthetics', colors),
            Material(
              color: colors.card,
              borderRadius: BorderRadius.circular(18),
              clipBehavior: Clip.antiAlias,
              child: Container(
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(18),
                  border: Border.all(color: colors.border),
                ),
                child: SwitchListTile(
                contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
                title: Text(
                  'Dark Atelier Theme',
                  style: OtdTokens.bodyMedium(color: colors.textPrimary, weight: FontWeight.w600),
                ),
                subtitle: Text(
                  'Switch between warm Ivory Silk and Noir Obsidian palette',
                  style: OtdTokens.caption(color: colors.textSecondary),
                ),
                secondary: Icon(
                  isDark ? Iconsax.moon : Iconsax.sun_1,
                  color: colors.accent,
                ),
                value: isDark,
                onChanged: (_) {
                  ref.read(themeModeProvider.notifier).toggleTheme();
                },
              ),
            ),
          ),
            const SizedBox(height: 24),

            if (connected) ...[
              _buildSectionHeader('Account transfers', colors),
              const Text('Upload replaces the account name and palette. Load replaces those fields here. Photos and measurements stay out of this transfer.'),
              Wrap(spacing: 8, children: [
                OutlinedButton(onPressed: _busy ? null : () => _transfer('upload'), child: const Text('Upload profile')),
                OutlinedButton(onPressed: _busy ? null : () => _transfer('load'), child: const Text('Load profile')),
              ]),
              const Text('Merge adds saved looks both ways. Only looks with available account pieces and valid titles transfer. Local removals can return.'),
              OutlinedButton(onPressed: _busy ? null : () => _transfer('merge'), child: const Text('Merge saved looks')),
              Semantics(liveRegion: true, child: Text(_message)),
              const SizedBox(height: 24),
            ],
            // Links to Legal & Privacy
            _buildSectionHeader('Data & Governance', colors),
            Material(
              color: colors.card,
              borderRadius: BorderRadius.circular(18),
              clipBehavior: Clip.antiAlias,
              child: Container(
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(18),
                  border: Border.all(color: colors.border),
                ),
                child: Column(
                  children: [
                    ListTile(
                    leading: Icon(Iconsax.shield_tick, color: colors.accent),
                    title: Text('Privacy Policy & Storage Architecture', style: OtdTokens.bodyMedium(color: colors.textPrimary, weight: FontWeight.w600)),
                    subtitle: Text('Review storage, photos and account transfers', style: OtdTokens.caption(color: colors.textSecondary)),
                    trailing: Icon(Icons.arrow_forward_ios, size: 14, color: colors.textMuted),
                    onTap: () => context.push('/privacy'),
                  ),
                  Divider(height: 1, color: colors.border),
                  ListTile(
                    leading: Icon(Iconsax.message_question, color: colors.accent),
                    title: Text('Help & Concierge Support', style: OtdTokens.bodyMedium(color: colors.textPrimary, weight: FontWeight.w600)),
                    subtitle: Text('Guides, FAQs, and styling support contact', style: OtdTokens.caption(color: colors.textSecondary)),
                    trailing: Icon(Icons.arrow_forward_ios, size: 14, color: colors.textMuted),
                    onTap: () => context.push('/help'),
                  ),
                ],
              ),
            ),
          ),
            const SizedBox(height: 28),

            if (!connected)
            OtdButton(
              text: 'RESET DEMO WARDROBE & LOOKS',
              variant: OtdButtonVariant.outline,
              icon: const Icon(Iconsax.trash, size: 18, color: Colors.redAccent),
              onPressed: () => _confirmClearData(colors),
            ),
            const SizedBox(height: 24),

            // App Version Badge
            Center(
              child: Text(
                'OTD Atelier Edition · v1.0.0 (Build 1)',
                style: OtdTokens.caption(color: colors.textMuted),
              ),
            ),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  Widget _buildSectionHeader(String title, OtdColors colors) {
    return Padding(
      padding: const EdgeInsets.only(left: 4, bottom: 8),
      child: Text(
        title.toUpperCase(),
        style: OtdTokens.caption(
          color: colors.accent,
          weight: FontWeight.w700,
        ).copyWith(letterSpacing: 1.2),
      ),
    );
  }
}

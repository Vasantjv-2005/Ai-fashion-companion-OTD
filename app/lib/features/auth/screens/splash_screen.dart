import 'package:flutter/material.dart';
import '../../../shared/widgets/otd_button.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/theme/otd_tokens.dart';
import '../auth_state_provider.dart';

class SplashScreen extends ConsumerStatefulWidget {
  const SplashScreen({super.key});

  @override
  ConsumerState<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends ConsumerState<SplashScreen> {
  void _handleContinue() {
    final authState = ref.read(authNotifierProvider).state;
    if (authState.status == AuthStatus.authenticated) {
      context.go('/home');
    } else if (authState.status == AuthStatus.onboardingIncomplete) {
      context.go('/onboarding/about');
    } else {
      context.go('/intro');
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);
    return Scaffold(
      backgroundColor: colors.canvas,
      body: SafeArea(child: LayoutBuilder(builder: (context, bounds) {
        return SingleChildScrollView(child: ConstrainedBox(
          constraints: BoxConstraints(minHeight: bounds.maxHeight),
          child: Padding(padding: const EdgeInsets.all(24), child: Column(
            mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text('OUTFIT OF THE DAY', textAlign: TextAlign.center,
                style: OtdTokens.label(color: colors.accent, letterSpacing: 2.5)),
              const SizedBox(height: 40),
              Center(child: Container(
                width: 174, height: 212, alignment: Alignment.center,
                decoration: BoxDecoration(color: colors.cardElevated,
                  borderRadius: const BorderRadius.vertical(top: Radius.circular(100), bottom: Radius.circular(12))),
                child: Image.asset('assets/images/otd_logo.png', width: 116, fit: BoxFit.contain,
                  errorBuilder: (_, error, stack) => Text('OTD', style: OtdTokens.headingLarge(color: colors.textPrimary))),
              )),
              const SizedBox(height: 32),
              Text('Your closet,\nreimagined.', textAlign: TextAlign.center,
                style: OtdTokens.headingLarge(color: colors.textPrimary).copyWith(fontSize: 42, height: 1.04)),
              const SizedBox(height: 14),
              Text('Find a new way to wear what you own.', textAlign: TextAlign.center,
                style: OtdTokens.bodyMedium(color: colors.textSecondary)),
              const SizedBox(height: 36),
              OtdButton(text: 'Continue', onPressed: _handleContinue),
              const SizedBox(height: 16),
              Text('OTD   /   1.1.0', textAlign: TextAlign.center, style: OtdTokens.caption(color: colors.textMuted)),
            ],
          )),
        ));
      })),
    );
  }
}

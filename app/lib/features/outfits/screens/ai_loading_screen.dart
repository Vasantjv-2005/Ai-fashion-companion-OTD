import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/theme/otd_tokens.dart';
import '../../../shared/widgets/otd_button.dart';
import '../outfits_repository.dart';

class AiLoadingScreen extends ConsumerStatefulWidget {
  const AiLoadingScreen({super.key});

  @override
  ConsumerState<AiLoadingScreen> createState() => _AiLoadingScreenState();
}

class _AiLoadingScreenState extends ConsumerState<AiLoadingScreen> {
  bool _scheduled = false;

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);
    final result = ref.watch(curatedOutfitProvider);
    if (!_scheduled && result.asData?.value != null) {
      _scheduled = true;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted && ModalRoute.of(context)?.isCurrent == true) {
          context.go('/plan/result');
        }
      });
    }
    return Scaffold(backgroundColor: colors.canvas,
      body: SafeArea(child: Center(child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          if (result.hasError) ...[
            Icon(Icons.checkroom, size: 40, color: colors.accent),
            const SizedBox(height: 18),
            Text('Let’s adjust your look', textAlign: TextAlign.center,
              style: OtdTokens.headingMedium(color: colors.textPrimary)),
            const SizedBox(height: 10),
            Text(result.error.toString().replaceFirst('Exception: ', ''),
              textAlign: TextAlign.center, style: OtdTokens.bodyMedium(color: colors.textSecondary)),
            const SizedBox(height: 24),
            OtdButton(text: 'Open closet', onPressed: () => context.go('/closet')),
          ] else ...[
            CircularProgressIndicator(color: colors.accent, strokeWidth: 2),
            const SizedBox(height: 22),
            Semantics(liveRegion: true, child: Text('Putting your look together',
              textAlign: TextAlign.center, style: OtdTokens.headingMedium(color: colors.textPrimary))),
          ],
          const SizedBox(height: 12),
          TextButton(onPressed: () {
            if (context.canPop()) {
              context.pop();
            } else {
              context.go('/plan');
            }
          }, child: const Text('Back to planner')),
        ]),
      ))),
    );
  }
}

import 'package:flutter/material.dart';
import 'otd_tokens.dart';

class AppTheme {
  // Brand Palettes - Obsidian Dark Mode
  static const Color noir = OtdTokens.obsidianCanvas;
  static const Color surfaceNoir = OtdTokens.obsidianCard;
  static const Color elevatedNoir = OtdTokens.obsidianCardElevated;
  static const Color borderNoir = OtdTokens.obsidianBorder;

  // Brand Palettes - Ivory Silk Light Mode (Pixel-matched to official reference)
  static const Color ivorySilk = OtdTokens.ivoryCanvas;
  static const Color surfaceIvory = OtdTokens.ivoryCard;
  static const Color elevatedIvory = OtdTokens.ivoryCardElevated;
  static const Color borderIvory = OtdTokens.ivoryBorder;
  static const Color textIvoryDark = OtdTokens.espresso;
  static const Color textIvoryBody = OtdTokens.espressoBody;
  static const Color textIvoryMuted = OtdTokens.espressoMuted;

  // Luxury Accents
  static const Color gold = OtdTokens.gold;
  static const Color goldLight = OtdTokens.goldLight;
  static const Color goldDark = OtdTokens.goldDeep;
  static const Color champagne = Color(0xFFE5D3B3);
  static const Color roseGold = Color(0xFFB76E79);
  static const Color emerald = OtdTokens.emerald;

  // Neutral tones
  static const Color silkWhite = OtdTokens.obsidianText;
  static const Color mutedSilver = OtdTokens.obsidianTextMuted;

  static final ThemeData luxuryLightTheme = _build(OtdColors.light);
  static final ThemeData luxuryDarkTheme = _build(OtdColors.dark);

  static ThemeData _build(OtdColors c) {
    final scheme = ColorScheme.fromSeed(
      seedColor: OtdTokens.goldDeep,
      brightness: c.isDark ? Brightness.dark : Brightness.light,
    ).copyWith(
      primary: c.accent, onPrimary: c.isDark ? OtdTokens.espresso : Colors.white,
      secondary: c.accentDeep, surface: c.card, onSurface: c.textPrimary,
      onSurfaceVariant: c.textSecondary, outline: c.border, outlineVariant: c.borderSubtle,
      surfaceContainerHighest: c.cardElevated,
    );
    OutlineInputBorder field(Color stroke, [double width = 1]) => OutlineInputBorder(
      borderRadius: BorderRadius.circular(OtdTokens.radiusInput),
      borderSide: BorderSide(color: stroke, width: width),
    );
    const shape = StadiumBorder();
    const size = Size(0, 48);
    final text = OtdTokens.buttonText();
    final base = ThemeData(useMaterial3: true, colorScheme: scheme, fontFamily: 'Inter');
    return base.copyWith(
      extensions: [c], scaffoldBackgroundColor: c.canvas, canvasColor: c.canvas,
      primaryColor: c.accent, dividerColor: c.border,
      dividerTheme: DividerThemeData(color: c.borderSubtle, thickness: 1, space: 1),
      iconTheme: IconThemeData(color: c.textPrimary, size: 22),
      appBarTheme: AppBarTheme(backgroundColor: c.canvas, foregroundColor: c.textPrimary,
        elevation: 0, scrolledUnderElevation: 0, centerTitle: false,
        titleTextStyle: OtdTokens.headingMedium(color: c.textPrimary, weight: FontWeight.w700)),
      textTheme: base.textTheme.copyWith(
        displayLarge: OtdTokens.headingLarge(color: c.textPrimary),
        displayMedium: OtdTokens.headingMedium(color: c.textPrimary),
        headlineSmall: OtdTokens.headingSmall(color: c.textPrimary),
        titleMedium: OtdTokens.bodyLarge(color: c.textPrimary, weight: FontWeight.w600),
        bodyLarge: OtdTokens.bodyLarge(color: c.textPrimary),
        bodyMedium: OtdTokens.bodyMedium(color: c.textSecondary),
        bodySmall: OtdTokens.bodySmall(color: c.textMuted),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(style: ElevatedButton.styleFrom(
        foregroundColor: c.primaryButtonText, backgroundColor: c.primaryButtonBg,
        minimumSize: size, shape: shape, elevation: 0, textStyle: text)),
      filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(
        foregroundColor: c.primaryButtonText, backgroundColor: c.primaryButtonBg,
        minimumSize: size, shape: shape, textStyle: text)),
      outlinedButtonTheme: OutlinedButtonThemeData(style: OutlinedButton.styleFrom(
        foregroundColor: c.textPrimary, side: BorderSide(color: c.border), minimumSize: size, shape: shape)),
      inputDecorationTheme: InputDecorationTheme(
        filled: true, fillColor: c.card, hintStyle: OtdTokens.bodyMedium(color: c.textMuted),
        enabledBorder: field(c.border), border: field(c.border), focusedBorder: field(c.accent, 1.5),
        errorBorder: field(scheme.error), focusedErrorBorder: field(scheme.error, 1.5),
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 15),
      ),
      bottomSheetTheme: BottomSheetThemeData(backgroundColor: c.canvas, surfaceTintColor: Colors.transparent,
        shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24)))),
      snackBarTheme: SnackBarThemeData(behavior: SnackBarBehavior.floating,
        backgroundColor: c.textPrimary, contentTextStyle: OtdTokens.bodyMedium(color: c.canvas),
        actionTextColor: c.canvas, shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14))),
      cardTheme: CardThemeData(color: c.card, elevation: 0,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(OtdTokens.radiusCard))),
    );
  }
}

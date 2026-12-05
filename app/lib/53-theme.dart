import 'package:flutter/material.dart';

/// Colour tokens from docs/DESIGN_SPEC.md (locked design: "Mission Control"
/// style with a copper accent). Dark only.
class AppColors {
  AppColors._();
  static const background = Color(0xFF0E0A12);
  static const surface = Color(0xFF171220);
  static const surfaceRaised = Color(0xFF1D1727);
  static const text = Color(0xFFF2ECE6);
  static const textSecondary = Color(0xFF9A8FA3);
  static const labelMuted = Color(0xFF8C8296);
  static const decorativeMuted = Color(0xFF6F6578);
  static const copper = Color(0xFFD98A5B);
  static const copperMid = Color(0xFFB8603F);
  static const gradientEnd = Color(0xFF8A3F6B);
  static const violet = Color(0xFF7B5CF0);
  static const blue = Color(0xFF4C8DF6);
  static const ok = Color(0xFF4CD07D);
  static const degraded = Color(0xFFE8B34A);
  static const failed = Color(0xFFE5546B);
  static const info = Color(0xFF3FC7B7);
  static const border = Color(0x17FFFFFF); // white at 9%
  static const onGradient = Color(0xFF1A0F14);

  static const buttonGradient = LinearGradient(
    colors: [copper, copperMid, gradientEnd],
    begin: AlignmentDirectional.centerStart,
    end: AlignmentDirectional.centerEnd,
  );
  static const criterionGradient = LinearGradient(
    colors: [violet, copper],
    begin: AlignmentDirectional.centerStart,
    end: AlignmentDirectional.centerEnd,
  );
}

/// Status colour always comes with a text label (design spec rule).
Color statusColor(String key) => switch (key) {
      'ok' => AppColors.ok,
      'degraded' => AppColors.degraded,
      'failed' => AppColors.failed,
      'idle' => AppColors.decorativeMuted,
      _ => AppColors.info,
    };

TextStyle mono(double size, {Color? color, FontWeight? weight}) => TextStyle(
      fontFamily: 'JetBrainsMono',
      fontFamilyFallback: const ['IBMPlexSansArabic'],
      fontSize: size,
      color: color,
      fontWeight: weight,
    );

class AppTheme {
  AppTheme._();
  static ThemeData dark() {
    final base = ThemeData(brightness: Brightness.dark);
    // Enlarged type scale (owner request): body 16, headline 36.
    final textTheme = base.textTheme
        .copyWith(
          headlineLarge: const TextStyle(fontSize: 36, fontWeight: FontWeight.w300, letterSpacing: -0.5),
          titleLarge: const TextStyle(fontSize: 22, fontWeight: FontWeight.w600),
          titleMedium: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600),
          bodyLarge: const TextStyle(fontSize: 17),
          bodyMedium: const TextStyle(fontSize: 16),
          bodySmall: const TextStyle(fontSize: 14),
        )
        .apply(
          fontFamily: 'Inter',
          fontFamilyFallback: const ['IBMPlexSansArabic'],
          bodyColor: AppColors.text,
          displayColor: AppColors.text,
        );
    return ThemeData(
      brightness: Brightness.dark,
      colorScheme: const ColorScheme.dark(
        primary: AppColors.copper,
        secondary: AppColors.violet,
        surface: AppColors.surface,
        onSurface: AppColors.text,
        error: AppColors.failed,
      ),
      scaffoldBackgroundColor: AppColors.background,
      textTheme: textTheme,
      dividerColor: AppColors.border,
      bottomNavigationBarTheme: const BottomNavigationBarThemeData(
        backgroundColor: AppColors.surface,
        selectedItemColor: AppColors.copper,
        unselectedItemColor: AppColors.textSecondary,
        type: BottomNavigationBarType.fixed,
      ),
      drawerTheme: const DrawerThemeData(backgroundColor: AppColors.surface),
      appBarTheme: const AppBarTheme(backgroundColor: AppColors.background, elevation: 0),
    );
  }
}

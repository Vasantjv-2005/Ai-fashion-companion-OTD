class Endpoints {
  static const String baseUrl = String.fromEnvironment(
    'OTD_API_BASE_URL',
    defaultValue: 'http://localhost:5000/api',
  );

  static const bool live = bool.hasEnvironment('OTD_API_BASE_URL');

  // Auth
  static const String logout = '/auth/logout';
  static const String register = '/auth/register';
  static const String login = '/auth/login';
  static const String refreshToken = '/auth/refresh';
  static const String profile = '/profile';

  // Wardrobe
  static const String wardrobe = '/wardrobe';
  static const String uploadWardrobeImage = '/wardrobe/upload';
  static const String wardrobeIntelligence = '/wardrobe-intelligence';

  // Outfits
  static const String outfitRecommendations = '/outfits/daily';
  static const String generateOutfit = '/outfits/generate';
  static const String outfitHistory = '/outfits/history';

  // Virtual Try-On
  static const String virtualTryOn = '/virtual-try-on';

  // Venues & Weather
  static const String venues = '/venues';
  static const String weather = '/weather';

  // Social
  static const String socialFeed = '/social/feed';
  static const String socialLike = '/social/like';

  // Shopping
  static const String shoppingRecommendations = '/shopping/recommendations';
}


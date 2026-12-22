import '../../core/api/endpoints.dart';
import '../auth/auth_state_provider.dart';
import 'dart:convert';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../../shared/models/fashion_models.dart';
import '../wardrobe/wardrobe_repository.dart';

// User Profile Provider
class UserProfileNotifier extends StateNotifier<UserProfile> {
  final String _keyProfile;
  bool _edited = false;
  static const String _defaultKey = 'otd_user_profile';

  UserProfileNotifier([String scope = '', String name = 'Alexa'])
      : _keyProfile = _defaultKey + scope,
        super(
          UserProfile(
            name: name,
            city: 'Mumbai',
            height: "5'10\" (178 cm)",
            bodyShape: 'Rectangle',
            stylePersonas: ['Minimal', 'Smart Casual'],
            preferredFit: 'Tailored',
            palettePreferences: ['Black & White', 'Beige & Earth', 'Charcoal & Navy'],
            gender: 'Female',
            weightKg: 62.0,
            goals: ['Everyday Looks', 'Work/Office', 'Parties'],
            avatarId: 'avatar_1',
            skinTone: '#E0AC69',
            hairStyle: 'Classic Taper',
          ),
        ) {
    _loadFromPrefs();
  }

  Future<void> _loadFromPrefs() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      if (!mounted || _edited) return;
      final str = prefs.getString(_keyProfile);
      if (str != null) {
        state = UserProfile.fromJson(jsonDecode(str) as Map<String, dynamic>);
      }
    } catch (_) {}
  }

  Future<void> updateProfile(UserProfile newProfile) async {
    await saveProfile(newProfile);
  }

  Future<bool> saveProfile(UserProfile newProfile) async {
    if (!mounted) return false;
    _edited = true;
    state = newProfile;
    try {
      final prefs = await SharedPreferences.getInstance();
      return await prefs.setString(_keyProfile, jsonEncode(newProfile.toJson()));
    } catch (_) {
      return false;
    }
  }
}

final userProfileProvider =
    StateNotifierProvider<UserProfileNotifier, UserProfile>((ref) {
  if (!Endpoints.live) return UserProfileNotifier();
  final user = ref.watch(authNotifierProvider.select((value) => value.state.user));
  return UserProfileNotifier(':${user?.id ?? 'guest'}', user?.name ?? '');
});

// Recent Looks Provider (Persists history across app restarts)
class RecentLooksNotifier extends StateNotifier<List<OutfitRecommendation>> {
  final String _keyRecentLooks;
  static const String _defaultKey = 'otd_recent_looks';

  RecentLooksNotifier([String scope = '']) : _keyRecentLooks = _defaultKey + scope, super([]) {
    _loadFromPrefs();
  }

  Future<void> _loadFromPrefs() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      if (!mounted) return;
      final data = prefs.getString(_keyRecentLooks);
      if (data != null) {
        final List<dynamic> list = jsonDecode(data);
        state = list.map((j) => OutfitRecommendation.fromJson(j as Map<String, dynamic>)).toList();
      }
    } catch (_) {}
  }

  Future<void> _saveToPrefs() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final str = jsonEncode(state.map((l) => l.toJson()).toList());
      await prefs.setString(_keyRecentLooks, str);
    } catch (_) {}
  }

  void addRecentLook(OutfitRecommendation outfit) {
    state = [outfit, ...state.where((l) => l.id != outfit.id)].take(10).toList();
    _saveToPrefs();
  }

  void clearRecent() {
    state = [];
    _saveToPrefs();
  }

  void clearAll() => clearRecent();
}

final recentLooksProvider =
    StateNotifierProvider<RecentLooksNotifier, List<OutfitRecommendation>>((ref) {
  if (!Endpoints.live) return RecentLooksNotifier();
  final user = ref.watch(authNotifierProvider.select((value) => value.state.user));
  return RecentLooksNotifier(':${user?.id ?? 'guest'}');
});

// Saved Looks Provider
class SavedLooksNotifier extends StateNotifier<List<OutfitRecommendation>> {
  final String _keySavedLooks;
  static const String _defaultKey = 'otd_saved_looks';

  SavedLooksNotifier([String scope = '']) : _keySavedLooks = _defaultKey + scope, super([]) {
    _loadFromPrefs();
  }

  Future<void> _loadFromPrefs() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      if (!mounted) return;
      final data = prefs.getString(_keySavedLooks);
      if (data != null) {
        final List<dynamic> list = jsonDecode(data);
        state = list.map((j) => OutfitRecommendation.fromJson(j as Map<String, dynamic>)).toList();
      }
    } catch (_) {}
  }

  Future<void> _saveToPrefs() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final str = jsonEncode(state.map((l) => l.toJson()).toList());
      await prefs.setString(_keySavedLooks, str);
    } catch (_) {}
  }

  void toggleSave(OutfitRecommendation outfit) {
    final exists = state.any((l) => l.id == outfit.id);
    if (exists) {
      state = state.where((l) => l.id != outfit.id).toList();
    } else {
      state = [outfit.copyWith(isBookmarked: true), ...state];
    }
    _saveToPrefs();
  }

  void clearAll() {
    state = [];
    _saveToPrefs();
  }

  bool isSaved(String outfitId) {
    return state.any((l) => l.id == outfitId);
  }
}

final savedLooksProvider =
    StateNotifierProvider<SavedLooksNotifier, List<OutfitRecommendation>>((ref) {
  if (!Endpoints.live) return SavedLooksNotifier();
  final user = ref.watch(authNotifierProvider.select((value) => value.state.user));
  return SavedLooksNotifier(':${user?.id ?? 'guest'}');
});

// Outfit Curation & Modification State
class CuratedOutfitNotifier
    extends StateNotifier<AsyncValue<OutfitRecommendation?>> {
  final WardrobeRepository _wardrobeRepo;
  final UserProfile _userProfile;
  final Ref _ref;

  // Track previous combinations to ensure "Try Another Look" generates fresh variety
  int _variation = 0;

  CuratedOutfitNotifier(this._wardrobeRepo, this._userProfile, this._ref)
      : super(const AsyncValue.data(null));

  void setOutfit(OutfitRecommendation outfit) {
    state = AsyncValue.data(outfit);
  }

  Future<void> curateOutfit({
    required String venue,
    required String occasion,
    required String vibe,
    required String weather,
    bool tryAnother = false,
  }) async {
    state = const AsyncValue.loading();
    try {
      final wardrobe = await _wardrobeRepo.getWardrobeItems();

      if (wardrobe.length < 2 && !wardrobe.any((i) => i.category == GarmentCategory.onePiece)) {
        throw Exception(
          'Add a one-piece or at least 2 pieces (a top and bottom) to create a look.',
        );
      }

      // Extract target formality
      final targetFormality = _getTargetFormality(occasion);

      // Extract weather temperature
      final temp = _parseTemperature(weather);
      final isCool = temp < 22;
      final isHot = temp > 26;

      // Group wardrobe items
      final tops = wardrobe.where((i) => i.category == GarmentCategory.tops).toList();
      final bottoms = wardrobe.where((i) => i.category == GarmentCategory.bottoms).toList();
      final outerwears = wardrobe.where((i) => i.category == GarmentCategory.outerwear).toList();
      final footwear = wardrobe.where((i) => i.category == GarmentCategory.footwear).toList();
      final accessories = wardrobe.where((i) => i.category == GarmentCategory.accessories).toList();

      final dresses = wardrobe.where((i) => i.category == GarmentCategory.onePiece).toList();
      final separates = tops.isNotEmpty && bottoms.isNotEmpty;
      if (!separates && dresses.isEmpty) {
        throw Exception('Add a top and bottom or a one-piece to start a look.');
      }
      _variation = tryAnother ? _variation + 1 : 0;
      final useDress = dresses.isNotEmpty && (!separates || _variation.isOdd);
      // Walk through ranked combinations without constructing the entire product.
      var offset = dresses.isNotEmpty && separates ? _variation ~/ 2 : _variation;
      WardrobeItem choose(List<WardrobeItem> options) {
        final ranked = _rankItems(options, targetFormality, temp, _userProfile.palettePreferences);
        final item = ranked[offset % ranked.length];
        offset ~/= ranked.length;
        return item;
      }
      final selectedItems = [
        if (useDress) choose(dresses) else ...[choose(tops), choose(bottoms)],
        if ((isCool || targetFormality >= 4) && outerwears.isNotEmpty) choose(outerwears),
        if (footwear.isNotEmpty) choose(footwear),
        if (accessories.isNotEmpty) choose(accessories),
      ];

      // Map enums
      final fashionOccasion = _mapOccasionToEnum(occasion);
      final fashionVibe = _mapVibeToEnum(vibe);

      final aiMatchScore = _formalityMatch(selectedItems, targetFormality);
      final title = _generateEditorialTitle(vibe, occasion, venue);

      final curated = OutfitRecommendation(
        id: 'otd_${DateTime.now().millisecondsSinceEpoch}',
        title: title,
        description: 'A $vibe look for $occasion at $venue.',
        venue: venue,
        items: selectedItems,
        occasion: fashionOccasion,
        vibe: fashionVibe,
        aiMatchScore: aiMatchScore,
        weatherFitReason: 'Planned for $weather.',
        venueRationale: 'For $venue, start with ${selectedItems.first.name}.',
        weatherRationale: isCool
            ? (outerwears.isEmpty ? 'Consider an extra layer for cooler weather.' : 'Includes a layer for cooler weather.')
            : isHot ? 'Choose breathable fabrics for the heat.' : 'Adjust layers as the temperature changes.',
        paletteRationale: 'Colors in this look include ${selectedItems.map((i) => i.color).toSet().join(', ')}.',
        isWornToday: false,
        isBookmarked: false,
      );

      state = AsyncValue.data(curated);
    } catch (e, st) {
      state = AsyncValue.error(e, st);
    }
  }

  Future<void> wearCuratedOutfit() async {
    final current = state.value;
    if (current == null) return;

    for (final item in current.items) {
      await _wardrobeRepo.incrementWearCount(item.id);
    }

    final wornOutfit = current.copyWith(isWornToday: true);
    state = AsyncValue.data(wornOutfit);
    _ref.read(recentLooksProvider.notifier).addRecentLook(wornOutfit);
  }

  void toggleBookmark() {
    final current = state.value;
    if (current == null) return;
    final nextState = !current.isBookmarked;
    final updated = current.copyWith(isBookmarked: nextState);
    state = AsyncValue.data(updated);
    _ref.read(savedLooksProvider.notifier).toggleSave(updated);
  }

  void toggleWornToday() {
    final current = state.value;
    if (current == null) return;
    state = AsyncValue.data(current.copyWith(isWornToday: !current.isWornToday));
  }

  Future<void> modifyCuratedOutfit(String instruction) async {
    final current = state.value;
    if (current == null) return;

    state = const AsyncValue.loading();
    try {
      final wardrobe = await _wardrobeRepo.getWardrobeItems();
      final lower = instruction.toLowerCase();
      final updatedItems = List<WardrobeItem>.of(current.items);
      String newVenueRationale = current.venueRationale;

      if (lower.contains('casual') || lower.contains('relax') || lower.contains('sneaker')) {
        final sneakers = wardrobe.where((i) => i.category == GarmentCategory.footwear &&
            (i.subType.toLowerCase().contains('sneaker') || i.formality <= 2)).firstOrNull;
        if (sneakers == null) {
          state = AsyncValue.data(current.copyWith(venueRationale: 'No casual shoes found. Your look is unchanged.'));
          return;
        }
        updatedItems.removeWhere((p) => p.category == GarmentCategory.footwear);
        updatedItems.add(sneakers);
        newVenueRationale = 'Try ${sneakers.name} for a more casual look.';
      } else if (lower.contains('formal') || lower.contains('sharp') || lower.contains('blazer')) {
        final blazer = wardrobe.where((i) => i.category == GarmentCategory.outerwear && i.formality >= 3).firstOrNull;
        if (blazer == null) {
          state = AsyncValue.data(current.copyWith(venueRationale: 'No smart jacket found. Your look is unchanged.'));
          return;
        }
        updatedItems.removeWhere((i) => i.category == GarmentCategory.outerwear);
        updatedItems.add(blazer);
        newVenueRationale = 'Layer with ${blazer.name}.';
      } else {
        newVenueRationale = 'Customized based on instruction: "$instruction". Balanced with your digital closet synergy.';
      }

      final modified = current.copyWith(
        items: updatedItems,
        venueRationale: newVenueRationale,
        aiMatchScore: _formalityMatch(updatedItems, _getTargetFormality(current.occasion.name)),
      );

      state = AsyncValue.data(modified);
    } catch (e, st) {
      state = AsyncValue.error(e, st);
    }
  }

  double _formalityMatch(List<WardrobeItem> items, int target) {
    if (items.isEmpty) return 0;
    final distance = items.fold<int>(0, (sum, item) => sum + (target - item.formality).abs());
    return (1 - distance / (4 * items.length)).clamp(0.0, 1.0).toDouble();
  }

  int _getTargetFormality(String occasion) {
    final o = occasion.toLowerCase();
    if (o.contains('wedding') || o.contains('gala') || o.contains('black tie')) return 5;
    if (o.contains('date') || o.contains('work') || o.contains('office') || o.contains('party')) return 4;
    if (o.contains('travel') || o.contains('college') || o.contains('casual')) return 2;
    return 3;
  }

  int _parseTemperature(String weather) {
    final match = RegExp(r'(\d+)\s*°?C?').firstMatch(weather);
    if (match != null) {
      return int.tryParse(match.group(1)!) ?? 24;
    }
    return 24;
  }

  List<WardrobeItem> _rankItems(
    List<WardrobeItem> items,
    int targetFormality,
    int temp,
    List<String> preferredPalettes,
  ) {
    if (items.isEmpty) return [];

    final scored = items.map((item) {
      double score = 10.0;

      // Formality delta penalty
      final formalityDiff = (item.formality - targetFormality).abs();
      score -= formalityDiff * 2.0;

      // Palette preference match bonus
      for (final pal in preferredPalettes) {
        if (pal.toLowerCase().contains(item.color.toLowerCase())) {
          score += 3.0;
        }
      }

      return MapEntry(item, score);
    }).toList();

    scored.sort((a, b) => b.value.compareTo(a.value));
    return scored.map((e) => e.key).toList();
  }

  FashionOccasion _mapOccasionToEnum(String occasion) {
    final o = occasion.toLowerCase();
    if (o.contains('work') || o.contains('office')) return FashionOccasion.business;
    if (o.contains('wedding')) return FashionOccasion.evening;
    if (o.contains('travel')) return FashionOccasion.vacation;
    if (o.contains('party')) return FashionOccasion.cocktail;
    if (o.contains('date')) return FashionOccasion.evening;
    return FashionOccasion.casual;
  }

  FashionVibe _mapVibeToEnum(String vibe) {
    final v = vibe.toLowerCase();
    if (v.contains('elegant') || v.contains('confident')) return FashionVibe.oldMoney;
    if (v.contains('attractive') || v.contains('romantic')) return FashionVibe.avantGarde;
    if (v.contains('mysterious')) return FashionVibe.streetChic;
    return FashionVibe.minimalist;
  }

  String _generateEditorialTitle(String vibe, String occasion, String venue) {
    if (vibe.contains('Romantic') || occasion.contains('Date')) {
      return 'The Effortless Evening';
    }
    if (vibe.contains('Confident') || occasion.contains('Work')) {
      return 'Sartorial Modernist';
    }
    if (vibe.contains('Casual') || vibe.contains('Comfortable')) {
      return 'Refined Off-Duty';
    }
    return 'The $vibe Silhouette';
  }
}

final curatedOutfitProvider =
    StateNotifierProvider<CuratedOutfitNotifier, AsyncValue<OutfitRecommendation?>>((ref) {
  final wardrobeRepo = ref.watch(wardrobeRepositoryProvider);
  final profile = ref.watch(userProfileProvider);
  return CuratedOutfitNotifier(wardrobeRepo, profile, ref);
});

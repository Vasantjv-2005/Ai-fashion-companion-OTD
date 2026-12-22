import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../shared/models/fashion_models.dart';
import '../wardrobe/wardrobe_repository.dart';
import 'outfits_repository.dart';

class StylistMessage {
  final String id;
  final bool isUser;
  final String text;
  final OutfitRecommendation? outfit;
  final DateTime timestamp;
  final List<String> suggestions;

  const StylistMessage({
    required this.id,
    required this.isUser,
    required this.text,
    this.outfit,
    required this.timestamp,
    this.suggestions = const [],
  });
}

class StylistResponse {
  final String text;
  final OutfitRecommendation? updatedOutfit;
  final List<String> suggestions;

  const StylistResponse({
    required this.text,
    this.updatedOutfit,
    this.suggestions = const [],
  });
}

abstract class StylistRepository {
  Future<StylistResponse> processInstruction({
    required String userMessage,
    required OutfitRecommendation? currentOutfit,
    required List<WardrobeItem> wardrobe,
    required UserProfile profile,
  });
}

class MockStylistRepository implements StylistRepository {
  @override
  Future<StylistResponse> processInstruction({
    required String userMessage,
    required OutfitRecommendation? currentOutfit,
    required List<WardrobeItem> wardrobe,
    required UserProfile profile,
  }) async {
    // Simulated natural language processing delay
    await Future.delayed(const Duration(milliseconds: 650));

    if (wardrobe.isEmpty) {
      return const StylistResponse(
        text: "Add a top and bottom or a one-piece to start a look.",
        suggestions: ["Add a piece to closet"],
      );
    }

    final lower = userMessage.toLowerCase();

    const add = ['Add a piece to closet'];
    final owned = {for (final piece in wardrobe) piece.id: piece};
    WardrobeItem? pick(GarmentCategory category) =>
        wardrobe.where((item) => item.category == category).firstOrNull;
    final top = pick(GarmentCategory.tops);
    final bottom = pick(GarmentCategory.bottoms);
    final dress = pick(GarmentCategory.onePiece);
    final shoes = pick(GarmentCategory.footwear);
    final base = <WardrobeItem>[
      if (top != null && bottom != null) ...[top, bottom] else if (dress != null) dress,
      if (shoes != null) shoes,
    ];
    final List<WardrobeItem> previous = currentOutfit?.items.map((item) => owned[item.id]).whereType<WardrobeItem>().toList() ?? [];
    final hasBase = previous.any((item) => item.category == GarmentCategory.onePiece) ||
        (previous.any((item) => item.category == GarmentCategory.tops) &&
         previous.any((item) => item.category == GarmentCategory.bottoms));
    if (!hasBase && dress == null && (top == null || bottom == null)) {
      return const StylistResponse(text: 'Add a top and bottom or a one-piece to start a look.', suggestions: add);
    }
    final active = currentOutfit ?? OutfitRecommendation(
      id: 'stylist_look_${DateTime.now().millisecondsSinceEpoch}',
      title: 'Your closet edit', description: 'A starting look from your wardrobe.',
      venue: 'Studio Styling', items: base, occasion: FashionOccasion.casual,
      vibe: FashionVibe.minimalist, aiMatchScore: 0,
      weatherFitReason: 'Check the weather before heading out.',
    );
    final updatedItems = {for (final item in (hasBase ? previous : base)) item.id: item}.values.toList();
    final defaultSuggestions = ['Make it more formal', 'Show with sneakers', 'Swap the shoes', 'No jeans'];
    String responseText;
    if (lower.contains('formal') || lower.contains('sharp') || lower.contains('blazer')) {
      final layer = wardrobe.where((i) => i.category == GarmentCategory.outerwear && i.formality >= 3).firstOrNull;
      final smartShoes = wardrobe.where((i) => i.category == GarmentCategory.footwear && i.formality >= 3).firstOrNull;
      final changes = [if (layer != null) layer, if (smartShoes != null) smartShoes]
          .where((i) => !updatedItems.any((old) => old.id == i.id)).toList();
      if (changes.isEmpty) {
        return const StylistResponse(text: 'I could not find a different smart jacket or dress shoe. Try adding one.', suggestions: add);
      }
      for (final piece in changes) {
        updatedItems.removeWhere((i) => i.category == piece.category);
        updatedItems.add(piece);
      }
      responseText = 'For a sharper look, try ${changes.map((i) => i.name).join(' and ')}.';
    } else if (lower.contains('no jeans') || lower.contains('trousers') || lower.contains('chinos')) {
      bool denim(WardrobeItem i) => RegExp('jean|denim', caseSensitive: false).hasMatch([i.name, i.fabric, i.subType].join(' '));
      final index = updatedItems.indexWhere((i) => i.category == GarmentCategory.bottoms);
      if (index < 0 || !denim(updatedItems[index])) {
        responseText = 'This look already works without jeans.';
      } else {
        final trousers = wardrobe.where((i) => i.category == GarmentCategory.bottoms && !denim(i)).firstOrNull;
        if (trousers == null) {
          return const StylistResponse(text: 'Add a pair of non-denim bottoms to replace the jeans.', suggestions: add);
        }
        updatedItems[index] = trousers;
        responseText = 'Try ${trousers.name} instead of jeans.';
      }
    } else if (RegExp('shoe|footwear|sneaker|casual|relax').hasMatch(lower)) {
      final casual = RegExp('sneaker|casual|relax').hasMatch(lower);
      final alternative = wardrobe.where((i) => i.category == GarmentCategory.footwear &&
          !updatedItems.any((old) => old.id == i.id) &&
          (!casual || i.formality <= 2 || '${i.name} ${i.subType}'.toLowerCase().contains('sneaker'))).firstOrNull;
      if (alternative == null) {
        return const StylistResponse(text: 'I could not find another matching pair of shoes in your closet.', suggestions: add);
      }
      updatedItems.removeWhere((i) => i.category == GarmentCategory.footwear);
      updatedItems.add(alternative);
      responseText = 'Try ${alternative.name} with this look.';
    } else {
      responseText = 'Start with ${updatedItems.map((item) => item.name).join(', ')}. Choose a suggestion to refine the look.';
    }

    final newOutfit = active.copyWith(
      id: 'look_refined_${DateTime.now().millisecondsSinceEpoch}',
      items: updatedItems,
      aiMatchScore: (1 - updatedItems.fold<int>(0, (sum, i) => sum + (i.formality - 2).abs()) /
          (4 * updatedItems.length)).clamp(0.0, 1.0).toDouble(),
      venueRationale: responseText,
    );

    return StylistResponse(
      text: responseText,
      updatedOutfit: newOutfit,
      suggestions: defaultSuggestions,
    );
  }
}

final stylistRepositoryProvider = Provider<StylistRepository>((ref) {
  return MockStylistRepository();
});

class StylistChatState {
  final List<StylistMessage> messages;
  final bool isThinking;

  const StylistChatState({
    required this.messages,
    this.isThinking = false,
  });

  StylistChatState copyWith({
    List<StylistMessage>? messages,
    bool? isThinking,
  }) {
    return StylistChatState(
      messages: messages ?? this.messages,
      isThinking: isThinking ?? this.isThinking,
    );
  }
}

class StylistChatNotifier extends StateNotifier<StylistChatState> {
  final StylistRepository _repository;
  final Ref _ref;

  StylistChatNotifier(this._repository, this._ref)
      : super(
          StylistChatState(
            messages: [
              StylistMessage(
                id: 'welcome_1',
                isUser: false,
                text: "Hello, I am your personal OTD Stylist. Tell me how you'd like to refine your look today, or tap any suggestion below.",
                timestamp: DateTime.now(),
                suggestions: const [
                  'Make it more formal',
                  'Show with sneakers',
                  'Swap the shoes',
                  'No jeans',
                ],
              ),
            ],
          ),
        );

  int _generation = 0;

  Future<void> sendMessage(String text) async {
    if (!mounted || state.isThinking || text.trim().isEmpty) return;
    final generation = ++_generation;
    final userMsg = StylistMessage(
      id: 'user_${DateTime.now().millisecondsSinceEpoch}',
      isUser: true,
      text: text,
      timestamp: DateTime.now(),
    );

    state = state.copyWith(
      messages: [...state.messages, userMsg],
      isThinking: true,
    );

    try {
      final currentOutfit = _ref.read(curatedOutfitProvider).asData?.value;
      final wardrobe = await _ref.read(wardrobeRepositoryProvider).getWardrobeItems();
      if (!mounted || generation != _generation) return;
      final profile = _ref.read(userProfileProvider);

      final response = await _repository.processInstruction(
        userMessage: text,
        currentOutfit: currentOutfit,
        wardrobe: wardrobe,
        profile: profile,
      );

      if (!mounted || generation != _generation) return;
      if (response.updatedOutfit != null) {
        _ref.read(curatedOutfitProvider.notifier).setOutfit(response.updatedOutfit!);
      }

      final assistantMsg = StylistMessage(
        id: 'assistant_${DateTime.now().millisecondsSinceEpoch}',
        isUser: false,
        text: response.text,
        outfit: response.updatedOutfit,
        timestamp: DateTime.now(),
        suggestions: response.suggestions,
      );

      state = state.copyWith(
        messages: [...state.messages, assistantMsg],
        isThinking: false,
      );
    } catch (_) {
      if (!mounted || generation != _generation) return;
      state = state.copyWith(isThinking: false, messages: [...state.messages,
        StylistMessage(id: 'retry_$generation', isUser: false, timestamp: DateTime.now(),
          text: 'I could not load your look. Check your connection and try again.',
          suggestions: [text]),
      ]);
    }
  }

  void clearChat() {
    _generation++;
    state = StylistChatState(
      messages: [
        StylistMessage(
          id: 'welcome_new',
          isUser: false,
          text: "Starting a fresh styling session. How can I assist your wardrobe curation today?",
          timestamp: DateTime.now(),
          suggestions: const [
            'Make it more formal',
            'Show with sneakers',
            'Swap the shoes',
            'No jeans',
          ],
        ),
      ],
      isThinking: false,
    );
  }
}

final stylistChatProvider =
    StateNotifierProvider<StylistChatNotifier, StylistChatState>((ref) {
  ref.watch(wardrobeRepositoryProvider);
  final repo = ref.watch(stylistRepositoryProvider);
  return StylistChatNotifier(repo, ref);
});

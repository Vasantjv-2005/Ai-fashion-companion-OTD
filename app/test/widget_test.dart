import 'package:fashion_companion_app/features/auth/screens/splash_screen.dart';
import 'package:fashion_companion_app/features/auth/screens/intro_screen.dart';
import 'package:fashion_companion_app/features/auth/screens/login_screen.dart';
import 'package:fashion_companion_app/features/auth/screens/signup_screen.dart';
import 'package:fashion_companion_app/features/auth/screens/onboarding_style_screen.dart';
import 'package:fashion_companion_app/features/auth/screens/onboarding_goals_screen.dart';
import 'package:fashion_companion_app/features/auth/screens/profile_screen.dart';
import 'package:fashion_companion_app/features/outfits/screens/plan_your_look_screen.dart';
import 'package:fashion_companion_app/features/outfits/screens/ai_loading_screen.dart';
import 'package:fashion_companion_app/features/outfits/screens/outfit_result_screen.dart';
import 'package:fashion_companion_app/features/outfits/screens/why_this_look_screen.dart';
import 'package:fashion_companion_app/features/outfits/screens/saved_looks_screen.dart';
import 'package:fashion_companion_app/features/wardrobe/screens/add_piece_screen.dart';
import 'package:fashion_companion_app/features/wardrobe/screens/item_detected_screen.dart';
import 'package:fashion_companion_app/features/auth/screens/avatar_screen.dart';
import 'package:fashion_companion_app/features/try_on/screens/try_on_screen.dart';
import 'package:fashion_companion_app/features/analytics/screens/closet_intelligence_screen.dart';
import 'package:fashion_companion_app/features/outfits/screens/gap_intelligence_screen.dart';
import 'package:fashion_companion_app/features/outfits/screens/outfit_calendar_screen.dart';
import 'package:fashion_companion_app/features/outfits/screens/outfit_ideas_screen.dart';
import 'package:fashion_companion_app/features/outfits/screens/destinations_screen.dart';
import 'package:fashion_companion_app/features/social/screens/community_feed_screen.dart';
import 'package:fashion_companion_app/features/outfits/screens/notifications_screen.dart';
import 'package:fashion_companion_app/features/auth/screens/privacy_screen.dart';
import 'package:fashion_companion_app/features/auth/screens/help_support_screen.dart';
import 'package:fashion_companion_app/features/wardrobe/garment_detection_service.dart';
import 'package:fashion_companion_app/features/outfits/screens/daily_otd_screen.dart';
import 'package:fashion_companion_app/shared/widgets/otd_bottom_nav.dart';
import 'package:fashion_companion_app/features/outfits/stylist_repository.dart';
import 'package:fashion_companion_app/features/outfits/screens/interactive_stylist_screen.dart';
import 'package:fashion_companion_app/features/auth/screens/onboarding_about_screen.dart';
import 'package:fashion_companion_app/features/wardrobe/screens/wardrobe_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fashion_companion_app/features/auth/auth_repository.dart';
import 'package:fashion_companion_app/features/wardrobe/wardrobe_repository.dart';
import 'package:fashion_companion_app/features/outfits/outfits_repository.dart';
import 'package:fashion_companion_app/shared/models/fashion_models.dart';
import 'package:fashion_companion_app/features/auth/screens/settings_screen.dart';
import 'package:fashion_companion_app/core/theme/app_theme.dart';

class _ClosetFixture extends MockWardrobeRepository {
  final String dressName;
  _ClosetFixture({this.dressName = 'Silk dress'});

  @override
  Future<List<WardrobeItem>> getWardrobeItems() async => [
    WardrobeItem(
      id: 'dress', name: dressName, category: GarmentCategory.onePiece,
      brand: 'Atelier', color: 'Ivory', imageUrl: '', purchasePrice: 0,
      addedDate: DateTime(2026),
    ),
    WardrobeItem(
      id: 'shirt', name: 'Linen shirt', category: GarmentCategory.tops,
      brand: 'Atelier', color: 'Blue', formality: 5, imageUrl: '', purchasePrice: 0,
      addedDate: DateTime(2026),
    ),
  ];
}

class _UnavailableCloset extends MockWardrobeRepository {
  @override
  Future<List<WardrobeItem>> getWardrobeItems() async => throw StateError('offline');
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  const pages = <String, Widget>{
    'splash': SplashScreen(),
    'intro': IntroScreen(),
    'login': LoginScreen(),
    'signup': SignupScreen(),
    'onboarding_about': OnboardingAboutScreen(),
    'onboarding_style': OnboardingStyleScreen(),
    'onboarding_goals': OnboardingGoalsScreen(),
    'daily_otd': DailyOtdScreen(),
    'wardrobe': WardrobeScreen(),
    'interactive_stylist': InteractiveStylistStudioScreen(),
    'profile': ProfileScreen(),
    'plan_your_look': PlanYourLookScreen(),
    'ai_loading': AiLoadingScreen(),
    'outfit_result': OutfitResultScreen(),
    'why_this_look': WhyThisLookScreen(),
    'saved_looks': SavedLooksScreen(),
    'add_piece': AddPieceScreen(),
    'item_detected': ItemDetectedScreen(detected: DetectedGarment(
      category: GarmentCategory.tops, colour: 'Navy', type: 'Oxford shirt', sleeve: 'Long',
      material: 'Cotton', fit: 'Relaxed', formality: 3, confidence: .95, imagePath: '',
    )),
    'avatar': AvatarScreen(),
    'try_on': VirtualTryOnScreen(),
    'closet_intelligence': ClosetIntelligenceScreen(),
    'gap_intelligence': GapIntelligenceScreen(),
    'outfit_calendar': OutfitCalendarScreen(),
    'outfit_ideas': OutfitIdeasScreen(),
    'destinations': DestinationsScreen(),
    'community_feed': CommunityFeedScreen(),
    'notifications': NotificationsScreen(),
    'settings': SettingsScreen(),
    'privacy': PrivacyScreen(),
    'help_support': HelpSupportScreen(),
  };
  for (final entry in pages.entries) {
    for (final dark in [false, true]) {
      testWidgets('Layout ${entry.key} dark=$dark', (tester) async {
        final size = dark ? const Size(360, 800) : const Size(320, 640);
        tester.view.physicalSize = size * 2;
        tester.view.devicePixelRatio = 2;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);
        final fixture = _ClosetFixture();
        final container = ProviderContainer(overrides: [wardrobeRepositoryProvider.overrideWithValue(fixture)]);
        addTearDown(container.dispose);
        if (['outfit_result', 'saved_looks', 'why_this_look'].contains(entry.key)) {
          final look = OutfitRecommendation(
            id: 'test', title: 'A long evening by the water', description: 'An evening outfit',
            occasion: FashionOccasion.casual, vibe: FashionVibe.minimalist,
            items: await fixture.getWardrobeItems(), venue: 'The Rooftop Restaurant and Terrace',
            aiMatchScore: .92, weatherFitReason: 'Mild', venueRationale: 'Outdoor seating',
            paletteRationale: 'Blue and ivory', weatherRationale: 'Light layers',
          );
          container.read(curatedOutfitProvider.notifier).setOutfit(look);
          container.read(savedLooksProvider.notifier).toggleSave(look);
        }
        await tester.pumpWidget(UncontrolledProviderScope(container: container,
          child: MaterialApp(theme: dark ? AppTheme.luxuryDarkTheme : AppTheme.luxuryLightTheme,
            home: MediaQuery(data: MediaQueryData(size: size, textScaler: TextScaler.linear(dark ? 1.3 : 1)),
              child: entry.value))));
        await tester.pump(const Duration(milliseconds: 350));
        await tester.pump(const Duration(seconds: 2));
        await tester.pump();
        expect(find.byType(entry.value.runtimeType), findsOneWidget);
        expect(tester.takeException(), isNull);
        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pump(const Duration(seconds: 2));
      });
    }
  }

  for (final width in [320.0, 360.0, 411.0]) {
    for (final dark in [false, true]) {
      for (final scale in [1.0, 1.3, 1.6]) {
        testWidgets('Home and generated look at $width dp, dark=$dark, text=$scale', (tester) async {
          tester.view.physicalSize = Size(width * 2, 1600);
          tester.view.devicePixelRatio = 2;
          addTearDown(tester.view.resetPhysicalSize);
          addTearDown(tester.view.resetDevicePixelRatio);
          const piece = 'Sea Island Cotton Button-Down Shirt Dress with Pleated Skirt';
          var planned = false;
          await tester.pumpWidget(ProviderScope(
            overrides: [wardrobeRepositoryProvider.overrideWithValue(_ClosetFixture(dressName: piece))],
            child: MaterialApp(
              theme: dark ? AppTheme.luxuryDarkTheme : AppTheme.luxuryLightTheme,
              home: MediaQuery(
                data: MediaQueryData(size: Size(width, 800), textScaler: TextScaler.linear(scale)),
                child: Scaffold(
                  body: const DailyOtdScreen(),
                  bottomNavigationBar: OtdBottomNav(currentIndex: 0,
                    onTabSelected: (_) {}, onCreatePressed: () => planned = true),
                ),
              ),
            ),
          ));
          await tester.pumpAndSettle();
          expect(tester.takeException(), isNull);
          Future<void> press(String label) async {
            final target = find.text(label);
            await tester.ensureVisible(target);
            await tester.pumpAndSettle();
            await tester.tap(target);
            await tester.pumpAndSettle();
            expect(tester.takeException(), isNull);
          }
          final planner = find.byTooltip('Plan an outfit');
          final bounds = tester.getRect(find.byType(OtdBottomNav));
          expect(bounds.contains(tester.getTopLeft(planner)), isTrue);
          await tester.tap(planner);
          expect(planned, isTrue);
          await press('More shortcuts');
          expect(find.text('Closet gaps'), findsOneWidget);
          await press('Choose your own details');
          await press('Date night');
          expect(find.text('Today’s look'), findsOneWidget);
          expect(find.text(piece), findsOneWidget);
          expect(tester.widget<Text>(find.text(piece)).maxLines, isNull);
          await press('Why this works');
          await press('Save look');
          expect(find.text('Remove from saved'), findsOneWidget);
          for (final label in ['Today’s look', 'Smart casual', 'More casual', 'Remove from saved']) {
            final rect = tester.getRect(find.text(label));
            expect(rect.left, greaterThanOrEqualTo(0));
            expect(rect.right, lessThanOrEqualTo(width));
          }
        });
      }
    }
  }

  testWidgets('Stylist opens, handles a missing shoe and clears the conversation', (tester) async {
    tester.view.physicalSize = const Size(360, 740);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(ProviderScope(
      overrides: [wardrobeRepositoryProvider.overrideWithValue(_ClosetFixture())],
      child: MaterialApp(theme: AppTheme.luxuryLightTheme, home: const InteractiveStylistStudioScreen()),
    ));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'Swap my shoes');
    await tester.tap(find.byTooltip('Send message'));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    await tester.pumpAndSettle();
    expect(find.textContaining('another matching pair'), findsOneWidget);
    expect(find.text('Add a piece to closet'), findsOneWidget);
    await tester.tap(find.byTooltip('New chat'));
    await tester.pumpAndSettle();
    expect(find.text('Swap my shoes'), findsNothing);
    expect(tester.takeException(), isNull);
  });

  test('Starting a new chat invalidates outstanding requests and ignores duplicate sends', () async {
    final container = ProviderContainer(overrides: [
      wardrobeRepositoryProvider.overrideWithValue(_ClosetFixture()),
    ]);
    addTearDown(container.dispose);
    final chat = container.read(stylistChatProvider.notifier);
    final pending = chat.sendMessage('Style me');
    await chat.sendMessage('Second request');
    expect(container.read(stylistChatProvider).messages.length, 2);
    chat.clearChat();
    await pending;
    expect(container.read(stylistChatProvider).messages.length, 1);
    expect(container.read(stylistChatProvider).isThinking, isFalse);
    expect(container.read(curatedOutfitProvider).value, isNull);
  });

  test('Wardrobe failures leave the stylist ready for another request', () async {
    final container = ProviderContainer(overrides: [
      wardrobeRepositoryProvider.overrideWithValue(_UnavailableCloset()),
    ]);
    addTearDown(container.dispose);
    await container.read(stylistChatProvider.notifier).sendMessage('Try sneakers');
    final chat = container.read(stylistChatProvider);
    expect(chat.isThinking, isFalse);
    expect(chat.messages.last.suggestions, ['Try sneakers']);
  });

  testWidgets('Onboarding restores saved centimeters and bounds the weight slider', (tester) async {
    final container = ProviderContainer();
    addTearDown(container.dispose);
    tester.view.physicalSize = const Size(360, 740);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final original = container.read(userProfileProvider);
    final saved = await container.read(userProfileProvider.notifier).saveProfile(
      original.copyWith(height: '163 cm', weightKg: 155),
    );
    expect(saved, isTrue);
    await tester.pumpWidget(UncontrolledProviderScope(
      container: container,
      child: MaterialApp(theme: AppTheme.luxuryLightTheme, home: const OnboardingAboutScreen()),
    ));
    await tester.pumpAndSettle();
    final values = tester.widgetList<Slider>(find.byType(Slider)).map((slider) => slider.value);
    expect(values, containsAll([163.0, 140.0]));
    expect(tester.takeException(), isNull);
  });

  group('1. Auth Validation Tests', () {
    test('Name validation: rejected if < 2 chars, accepted if >= 2', () {
      final repo = MockAuthRepository();
      expect(repo.validateName(''), false);
      expect(repo.validateName('A'), false);
      expect(repo.validateName('Al'), true);
      expect(repo.validateName('Elena Rostova'), true);
    });

    test('Email validation: RFC compliant syntax validation', () {
      final repo = MockAuthRepository();
      expect(repo.validateEmail(''), false);
      expect(repo.validateEmail('invalid'), false);
      expect(repo.validateEmail('user@'), false);
      expect(repo.validateEmail('user@domain'), false);
      expect(repo.validateEmail('user@domain.com'), true);
      expect(repo.validateEmail('elena.rostova@otd-atelier.luxury'), true);
    });

    test('Password validation: minimum 8 characters required', () {
      final repo = MockAuthRepository();
      expect(repo.validatePassword(''), false);
      expect(repo.validatePassword('1234567'), false);
      expect(repo.validatePassword('12345678'), true);
      expect(repo.validatePassword('SecretPassword123!'), true);
    });

    test('Mock registration and login returns token session', () async {
      final repo = MockAuthRepository();
      final regResult = await repo.register(
        name: 'Elena Rostova',
        email: 'elena@example.com',
        password: 'password123',
      );
      expect(regResult.user.name, 'Elena Rostova');
      expect(regResult.tokens.accessToken.isNotEmpty, true);

      final loginResult = await repo.login(
        email: 'elena@example.com',
        password: 'password123',
      );
      expect(loginResult.user.email, 'elena@example.com');
      expect(loginResult.tokens.accessToken.isNotEmpty, true);
    });
  });

  group('2. Onboarding & Session Persistence', () {
    test('Onboarding completion flag is saved and read from SharedPreferences', () async {
      SharedPreferences.setMockInitialValues({'otd_onboarding_done': true});
      final prefs = await SharedPreferences.getInstance();
      expect(prefs.getBool('otd_onboarding_done'), true);

      await prefs.setBool('otd_onboarding_done', false);
      expect(prefs.getBool('otd_onboarding_done'), false);
    });

    test('User profile serialization and deserialization survives restarts', () {
      const profile = UserProfile(
        name: 'Elena Rostova',
        city: 'Milan',
        height: "5'10\"",
        bodyShape: 'Hourglass',
        stylePersonas: ['Old Money', 'Minimalist'],
        preferredFit: 'Tailored',
        palettePreferences: ['Ivory & Espresso', 'Navy & White'],
        gender: 'Female',
        avatarId: 'avatar_3',
        skinTone: 'olive',
        hairStyle: 'medium_waves',
      );

      final json = profile.toJson();
      final restored = UserProfile.fromJson(json);

      expect(restored.name, 'Elena Rostova');
      expect(restored.city, 'Milan');
      expect(restored.bodyShape, 'Hourglass');
      expect(restored.avatarId, 'avatar_3');
      expect(restored.skinTone, 'olive');
      expect(restored.hairStyle, 'medium_waves');
    });
  });

  group('3. Curate Outfit Scoring & Edge Cases', () {
    test('Throws informative exception when closet has fewer than 2 items', () async {
      final emptyRepo = MockWardrobeRepository();
      final all = await emptyRepo.getWardrobeItems();
      for (final item in all) {
        await emptyRepo.deleteWardrobeItem(item.id);
      }

      final container = ProviderContainer(
        overrides: [
          wardrobeRepositoryProvider.overrideWithValue(emptyRepo),
        ],
      );

      await container.read(curatedOutfitProvider.notifier).curateOutfit(
            venue: "L'Amore Bistro",
            occasion: 'Date Night',
            vibe: 'Romantic',
            weather: '22°C Breezy',
          );

      final state = container.read(curatedOutfitProvider);
      expect(state.hasError, true);
      expect(state.error.toString(), contains('at least 2 pieces'));
    });

    test('Different results generated on "Try Another Look"', () async {
      final container = ProviderContainer();

      await container.read(curatedOutfitProvider.notifier).curateOutfit(
            venue: 'Rooftop Lounge',
            occasion: 'Date Night',
            vibe: 'Romantic',
            weather: '22°C',
            tryAnother: false,
          );
      final firstLook = container.read(curatedOutfitProvider).value;
      expect(firstLook, isNotNull);

      await container.read(curatedOutfitProvider.notifier).curateOutfit(
            venue: 'Rooftop Lounge',
            occasion: 'Date Night',
            vibe: 'Romantic',
            weather: '22°C',
            tryAnother: true,
          );
      final secondLook = container.read(curatedOutfitProvider).value;
      expect(secondLook, isNotNull);

      final first = firstLook!;
      expect(secondLook!.items.map((i) => i.id).toList(), isNot(equals(first.items.map((i) => i.id).toList())));
      final totalDistance = first.items.fold<int>(0, (sum, i) => sum + (4 - i.formality).abs());
      expect(first.aiMatchScore, closeTo(1 - totalDistance / (4 * first.items.length), 0.0001));
    });

    test('A one-piece works without assigning a shirt to missing shoe and trouser slots', () async {
      final container = ProviderContainer(overrides: [
        wardrobeRepositoryProvider.overrideWithValue(_ClosetFixture()),
      ]);
      addTearDown(container.dispose);
      await container.read(curatedOutfitProvider.notifier).curateOutfit(
        venue: 'Cafe', occasion: 'Casual', vibe: 'Relaxed', weather: '25°C',
      );
      final look = container.read(curatedOutfitProvider).requireValue!;
      expect(look.items.map((item) => item.id), ['dress']);
      expect(look.aiMatchScore, 0.75);
    });
  });

  group('4. Wardrobe Add/Delete Persistence & Wear Count', () {
    test('Adding and deleting items updates catalog correctly', () async {
      final repo = MockWardrobeRepository();
      final initialCount = (await repo.getWardrobeItems()).length;

      final newItem = WardrobeItem(
        id: 'test_item_99',
        name: 'Cashmere Rollneck',
        category: GarmentCategory.tops,
        subType: 'Sweater',
        brand: 'Loro Piana',
        color: 'Camel',
        fabric: '100% Cashmere',
        fit: 'Regular',
        formality: 4,
        season: 'Fall/Winter',
        imageUrl: 'https://example.com/sweater.jpg',
        timesWorn: 0,
        purchasePrice: 950.0,
        addedDate: DateTime.now(),
      );

      await repo.addWardrobeItem(newItem);
      final countAfterAdd = (await repo.getWardrobeItems()).length;
      expect(countAfterAdd, initialCount + 1);

      await repo.incrementWearCount('test_item_99');
      final fetched = await repo.getWardrobeItemById('test_item_99');
      expect(fetched?.timesWorn, 1);

      await repo.deleteWardrobeItem('test_item_99');
      final countAfterDelete = (await repo.getWardrobeItems()).length;
      expect(countAfterDelete, initialCount);
    });
  });

  group('5. Saved Looks Toggle', () {
    test('Toggling bookmark saves and subsequently removes look', () async {
      final container = ProviderContainer();
      final notifier = container.read(savedLooksProvider.notifier);

      final testOutfit = OutfitRecommendation(
        id: 'look_test_01',
        title: 'Milanese Tailoring',
        description: 'Test description',
        venue: 'Brera Vernissage',
        items: const [],
        occasion: FashionOccasion.business,
        vibe: FashionVibe.oldMoney,
        aiMatchScore: 0.96,
        weatherFitReason: 'Optimized',
        isBookmarked: false,
      );

      // 1. Toggle ON
      notifier.toggleSave(testOutfit);
      expect(container.read(savedLooksProvider).any((l) => l.id == 'look_test_01'), true);

      // 2. Toggle OFF
      notifier.toggleSave(testOutfit);
      expect(container.read(savedLooksProvider).any((l) => l.id == 'look_test_01'), false);
    });
  });

  testWidgets('Closet combines terms and recovers from empty filters on a small phone', (tester) async {
    tester.view.physicalSize = const Size(360, 740);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(ProviderScope(
      overrides: [wardrobeRepositoryProvider.overrideWithValue(_ClosetFixture())],
      child: MaterialApp(
        theme: AppTheme.luxuryLightTheme,
        home: const MediaQuery(
          data: MediaQueryData(size: Size(360, 740), textScaler: TextScaler.linear(1.3)),
          child: WardrobeScreen(),
        ),
      ),
    ));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    await tester.tap(find.byTooltip('Search closet'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'IVORY  atelier');
    await tester.pumpAndSettle();
    expect(find.text('Silk dress'), findsOneWidget);
    await tester.tap(find.text('Formality'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Black-Tie Formal'));
    await tester.pumpAndSettle();
    expect(find.text('No matching pieces'), findsOneWidget);
    expect(find.text('0 pieces'), findsOneWidget);
    await tester.tap(find.text('Clear filters'));
    await tester.pumpAndSettle();
    expect(find.text('No matching pieces'), findsNothing);
    expect(tester.widget<TextField>(find.byType(TextField)).controller!.text, isEmpty);
    await tester.tap(find.byTooltip('Switch to Sectioned View'));
    await tester.pumpAndSettle();
    expect(find.text('See all'), findsNWidgets(2));
    expect(find.text('Silk dress'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Empty closet offers first item in dark mode and grouped view', (tester) async {
    SharedPreferences.setMockInitialValues({
      'otd_wardrobe_initialized': true,
      'otd_wardrobe_items': '[]',
    });
    await tester.pumpWidget(ProviderScope(
      overrides: [wardrobeRepositoryProvider.overrideWithValue(MockWardrobeRepository())],
      child: MaterialApp(theme: AppTheme.luxuryDarkTheme, home: const WardrobeScreen()),
    ));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Switch to Sectioned View'));
    await tester.pumpAndSettle();
    expect(find.text('Your closet is empty'), findsOneWidget);
    expect(find.byType(FloatingActionButton), findsOneWidget);
    expect(find.text('No matching pieces'), findsNothing);
    expect(tester.takeException(), isNull);
  });

  group('6. Responsive Layout & 360dp Overflow Validation', () {
    testWidgets('Settings screen renders cleanly at 360x640 with 1.3x font scale', (tester) async {
      tester.view.physicalSize = const Size(360 * 2, 640 * 2);
      tester.view.devicePixelRatio = 2.0;

      await tester.pumpWidget(
        ProviderScope(
          child: MaterialApp(
            theme: AppTheme.luxuryLightTheme,
            home: const MediaQuery(
              data: MediaQueryData(
                size: Size(360, 640),
                textScaler: TextScaler.linear(1.3),
              ),
              child: SettingsScreen(),
            ),
          ),
        ),
      );

      await tester.pumpAndSettle();
      expect(find.text('Settings'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });

    testWidgets('Settings screen renders cleanly in Dark Theme at 411x891', (tester) async {
      tester.view.physicalSize = const Size(411 * 2, 891 * 2);
      tester.view.devicePixelRatio = 2.0;

      await tester.pumpWidget(
        ProviderScope(
          child: MaterialApp(
            theme: AppTheme.luxuryDarkTheme,
            home: const MediaQuery(
              data: MediaQueryData(
                size: Size(411, 891),
                textScaler: TextScaler.linear(1.0),
              ),
              child: SettingsScreen(),
            ),
          ),
        ),
      );

      await tester.pumpAndSettle();
      expect(find.text('Settings'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  });
}

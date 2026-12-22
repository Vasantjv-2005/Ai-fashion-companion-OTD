import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../shared/models/fashion_models.dart';
import '../../wardrobe/wardrobe_repository.dart';
import '../../../core/theme/otd_tokens.dart';
import '../../../shared/widgets/luxury_image.dart';
import '../../weather/weather_repository.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/theme/theme_provider.dart';
import '../outfits_repository.dart';
import '../../auth/screens/profile_dna_sheet.dart';

class DailyOtdScreen extends ConsumerStatefulWidget {
  const DailyOtdScreen({super.key});

  @override
  ConsumerState<DailyOtdScreen> createState() => _DailyOtdScreenState();
}

class _DailyOtdScreenState extends ConsumerState<DailyOtdScreen> {
  String _getTimeGreeting() {
    final hour = DateTime.now().hour;
    if (hour < 5) return 'Hello';
    if (hour < 12) return 'Good morning';
    if (hour < 17) return 'Good afternoon';
    return 'Good evening';
  }
  String _selectedVenue = 'Rooftop Lounge';
  String _selectedOccasion = 'Date Night';
  String _selectedVibe = 'Romantic & Alluring';
  String _selectedWeather = 'Tonight · 22°C Breezy';

  final List<String> _venues = [
    'Rooftop Lounge',
    'Fine Dining Bistro',
    'Executive Boardroom',
    'Casual Cafe',
    'Art Gallery Vernissage',
    'Cocktails & Social',
  ];

  final List<String> _occasions = [
    'Date Night',
    'High-Stakes Business',
    'Casual Social',
    'Cocktail Celebration',
    'Off-Duty Weekend',
  ];

  final List<String> _vibes = [
    'Romantic & Alluring',
    'Effortless Minimalist',
    'Sharp & Commanding',
    'Relaxed & Approachable',
  ];

  final List<String> _weathers = [
    'Tonight · 22°C Breezy',
    'Evening · 16°C Cool',
    'Afternoon · 28°C Sunny',
    'Morning · 19°C Overcast',
  ];
  final _scroll = ScrollController();
  final _chat = TextEditingController();
  bool _more = false;

  @override
  void dispose() {
    _scroll.dispose();
    _chat.dispose();
    super.dispose();
  }

  void _create(String venue, String occasion, String vibe, String weather) {
    FocusScope.of(context).unfocus();
    ref.read(curatedOutfitProvider.notifier).curateOutfit(
      venue: venue, occasion: occasion, vibe: vibe, weather: weather,
    );
    if (_scroll.hasClients) {
      _scroll.animateTo(0, duration: const Duration(milliseconds: 350), curve: Curves.easeOut);
    }
  }

  void _modify(String value) {
    if (value.trim().isEmpty) return;
    FocusScope.of(context).unfocus();
    final request = value.toLowerCase();
    if (!['casual', 'relax', 'sneaker', 'formal', 'sharp', 'blazer'].any(request.contains)) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
        content: Text('Try a casual shoe or a smart jacket.')));
      return;
    }
    _chat.clear();
    ref.read(curatedOutfitProvider.notifier).modifyCuratedOutfit(value.trim());
    _scroll.animateTo(0, duration: const Duration(milliseconds: 350), curve: Curves.easeOut);
  }

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);
    final ink = colors.textPrimary;
    final muted = colors.textSecondary;
    final profile = ref.watch(userProfileProvider);
    final weather = ref.watch(currentWeatherProvider).asData?.value;
    final saved = ref.watch(savedLooksProvider);
    final recent = ref.watch(recentLooksProvider);
    final current = ref.watch(curatedOutfitProvider);
    final wardrobe = ref.watch(wardrobeProvider).asData?.value;
    final dark = colors.isDark;
    final name = profile.name.trim().split(' ').first;
    final title = TextStyle(fontFamily: 'Cormorant Garamond', fontSize: 26, height: 1.12,
        fontWeight: FontWeight.w700, color: ink);
    final body = TextStyle(fontFamily: 'Inter', fontSize: 14, height: 1.4, color: muted);
    final strong = body.copyWith(color: ink, fontWeight: FontWeight.w600);
    final button = FilledButton.styleFrom(backgroundColor: ink, foregroundColor: colors.canvas,
        minimumSize: const Size(0, 48), padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 13));

    Widget heading(String text) => Padding(
      padding: const EdgeInsets.only(top: 28, bottom: 14),
      child: Semantics(header: true, child: Text(text, style: title)),
    );

    Widget actions() {
      const links = [
        ('Add item', Icons.add_a_photo_outlined, '/closet/add'),
        ('Saved looks', Icons.bookmark_border, '/saved'),
        ('Calendar', Icons.calendar_today_outlined, '/calendar'),
        ('Places', Icons.place_outlined, '/destinations'),
        ('Outfit ideas', Icons.collections_outlined, '/ideas'),
        ('Stylist', Icons.auto_awesome_outlined, '/stylist'),
        ('Closet gaps', Icons.style_outlined, '/gap-intelligence'),
        ('Style quiz', Icons.tune, '/onboarding/about'),
      ];
      return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        _AdaptiveTiles(minWidth: 138, children: [
          for (final (label, icon, path) in links.take(_more ? links.length : 4))
            Material(color: colors.card, borderRadius: BorderRadius.circular(14),
              child: InkWell(borderRadius: BorderRadius.circular(14),
                onTap: () {
                  if (path == '/stylist') {
                    context.go(path);
                  } else {
                    context.push(path);
                  }
                },
                child: Padding(padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 16),
                  child: Row(children: [
                    Icon(icon, size: 20, color: dark ? AppTheme.gold : const Color(0xFF784635)),
                    const SizedBox(width: 9), Expanded(child: Text(label, style: strong)),
                  ]),
                ),
              ),
            ),
        ]),
        TextButton(onPressed: () => setState(() => _more = !_more),
          child: Text(_more ? 'Show fewer' : 'More shortcuts', style: strong)),
      ]);
    }

    return Scaffold(
      backgroundColor: colors.canvas,
      body: SafeArea(child: SingleChildScrollView(
        controller: _scroll,
        keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
        child: Center(child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 760),
          child: Padding(padding: const EdgeInsets.fromLTRB(18, 8, 18, 40),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Row(children: [
                Expanded(child: Text('OTD', style: title.copyWith(letterSpacing: 3))),
                IconButton(tooltip: 'Notifications', onPressed: () => context.push('/notifications'),
                  icon: const Icon(Icons.notifications_none_rounded)),
                IconButton(tooltip: 'Switch theme', onPressed: () => ref.read(themeModeProvider.notifier).toggleTheme(),
                  icon: Icon(dark ? Icons.light_mode_outlined : Icons.dark_mode_outlined)),
                IconButton(tooltip: 'Settings', onPressed: () => context.push('/settings'), icon: const Icon(Icons.tune)),
              ]),
              const SizedBox(height: 12),
              Text(name.isEmpty ? _getTimeGreeting() : '${_getTimeGreeting()}, $name', style: title),
              if (weather != null) Text('${weather.city}  ·  ${weather.temperature}°C  ·  Sample', style: body),
              const SizedBox(height: 18),
              current.when(
                loading: () => const Padding(padding: EdgeInsets.all(32), child: Center(child: CircularProgressIndicator())),
                error: (error, _) => Column(children: [
                  Text(error.toString().replaceFirst('Exception: ', ''), style: strong),
                  TextButton(onPressed: () => context.push('/closet/add'), child: Text('Add a piece', style: strong)),
                ]),
                data: (look) => look == null ? _cover(context) : _result(look, saved.any((s) => s.id == look.id)),
              ),
              heading('Dress for the occasion'),
              _AdaptiveTiles(minWidth: 136, children: [
                _Inspiration(label: 'Smart casual', photo: 'https://images.unsplash.com/photo-1617137984095-74e4e5e3613f?auto=format&fit=crop&w=400&q=80',
                  onTap: () => _create('Relaxed Dinner', 'Casual Evening', 'Smart Casual', 'Tonight · 28°C Partly Cloudy')),
                _Inspiration(label: 'Date night', photo: 'https://images.unsplash.com/photo-1552374196-1ab2a1c593e8?auto=format&fit=crop&w=400&q=80',
                  onTap: () => _create('L’amore Bistro', 'Date Night', 'Romantic & Classy', 'Tonight · 28°C Breezy')),
                _Inspiration(label: 'Office', photo: 'https://images.unsplash.com/photo-1507679799987-c73779587ccf?auto=format&fit=crop&w=400&q=80',
                  onTap: () => _create('Executive Office', 'Workplace', 'Sharp & Minimal', 'Daytime · 28°C')),
                _Inspiration(label: 'Travel', photo: 'https://images.unsplash.com/photo-1516826957135-700dedea698c?auto=format&fit=crop&w=400&q=80',
                  onTap: () => _create('Airport Transit', 'Travel', 'Relaxed & Breathable', 'Transit · 24°C')),
              ]),
              const SizedBox(height: 12),
              ExpansionTile(tilePadding: EdgeInsets.zero, title: Text('Choose your own details', style: strong),
                children: [
                  _SelectorField(label: 'Venue', value: _selectedVenue, items: _venues, isDark: dark,
                    onChanged: (v) => setState(() => _selectedVenue = v)),
                  _SelectorField(label: 'Occasion', value: _selectedOccasion, items: _occasions, isDark: dark,
                    onChanged: (v) => setState(() => _selectedOccasion = v)),
                  _SelectorField(label: 'Style', value: _selectedVibe, items: _vibes, isDark: dark,
                    onChanged: (v) => setState(() => _selectedVibe = v)),
                  _SelectorField(label: 'Weather', value: _selectedWeather, items: _weathers, isDark: dark,
                    onChanged: (v) => setState(() => _selectedWeather = v)),
                  const SizedBox(height: 14),
                  FilledButton(style: button, onPressed: () => _create(_selectedVenue, _selectedOccasion,
                    _selectedVibe, _selectedWeather), child: const Text('Create look')),
                ]),
              heading('Quick actions'),
              actions(),
              if (recent.isNotEmpty) ...[
                heading('Recently worn'),
                for (final look in recent.take(4))
                  ListTile(contentPadding: EdgeInsets.zero, title: Text(look.title, style: strong),
                    subtitle: Text(look.venue, style: body), trailing: const Icon(Icons.chevron_right),
                    onTap: () {
                      ref.read(curatedOutfitProvider.notifier).setOutfit(look);
                      context.push('/plan/result');
                    }),
              ],
              Divider(color: colors.border),
              ListTile(contentPadding: EdgeInsets.zero, title: Text('My closet', style: strong),
                subtitle: wardrobe == null ? null : Text('${wardrobe.length} pieces', style: body),
                trailing: const Icon(Icons.chevron_right), onTap: () => context.go('/closet')),
              ListTile(contentPadding: EdgeInsets.zero, title: Text('Style profile', style: strong),
                trailing: const Icon(Icons.chevron_right), onTap: () => ProfileDnaSheet.show(context)),
            ]),
          ),
        )),
      )),
    );
  }

  Widget _cover(BuildContext context) {
    return ClipRRect(borderRadius: BorderRadius.circular(22), child: Stack(children: [
      const Positioned.fill(child: ColoredBox(color: Color(0xFF382F28))),
      Positioned.fill(child: Image.network('https://images.unsplash.com/photo-1552374196-1ab2a1c593e8?auto=format&fit=crop&w=900&q=80',
        cacheWidth: 900, fit: BoxFit.cover, alignment: const Alignment(0, -.35), excludeFromSemantics: true,
        errorBuilder: (_, error, stack) => const Align(alignment: Alignment.topRight,
          child: Icon(Icons.checkroom, size: 132, color: Color(0x33FFFFFF))))),
      const Positioned.fill(child: DecoratedBox(decoration: BoxDecoration(
        gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter,
          colors: [Color(0x12000000), Color(0xED140F0C)])))),
      Padding(padding: const EdgeInsets.fromLTRB(20, 96, 20, 20), child: Column(
        crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('What’s the plan?', style: TextStyle(fontFamily: 'Cormorant Garamond', fontSize: 32,
            fontWeight: FontWeight.bold, color: Colors.white, height: 1.1)),
          const SizedBox(height: 8),
          const Text('Build an outfit from your closet.', style: TextStyle(color: Colors.white, fontSize: 15)),
          const SizedBox(height: 18),
          FilledButton(style: FilledButton.styleFrom(backgroundColor: AppTheme.gold, foregroundColor: AppTheme.noir,
            minimumSize: const Size(0, 48)), onPressed: () => context.push('/plan'), child: const Text('Plan a look')),
        ],
      )),
    ]));
  }

  Widget _result(OutfitRecommendation look, bool saved) {
    final colors = OtdColors.of(context);
    final ink = colors.textPrimary;
    final label = TextStyle(fontFamily: 'Inter', fontSize: 15, fontWeight: FontWeight.w600, color: ink);
    final small = TextStyle(fontFamily: 'Inter', fontSize: 14, height: 1.4, color: colors.textSecondary);
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Divider(color: colors.border),
      const SizedBox(height: 12),
      Wrap(alignment: WrapAlignment.spaceBetween, crossAxisAlignment: WrapCrossAlignment.center,
        spacing: 12, runSpacing: 6, children: [
          Text('Today’s look', style: label),
          if (look.aiMatchScore > 0)
            Text('${(look.aiMatchScore * 100).round()}% formality fit', style: small),
        ]),
      const SizedBox(height: 8),
      Semantics(header: true, liveRegion: true, child: Text(look.title,
        style: TextStyle(fontFamily: 'Cormorant Garamond', fontSize: 30, height: 1.12, color: ink, fontWeight: FontWeight.bold))),
      const SizedBox(height: 6),
      Text(look.description, style: small),
      const SizedBox(height: 12),
      for (final item in look.items)
        Padding(padding: const EdgeInsets.symmetric(vertical: 7), child: Row(children: [
          LuxuryImage(imageUrl: item.imageUrl, width: 68, height: 78, borderRadius: 12),
          const SizedBox(width: 14),
          Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(item.name, style: label),
            const SizedBox(height: 4),
            Text([item.color, item.brand].where((s) => s.isNotEmpty).join(' · '), style: small),
          ])),
        ])),
      const SizedBox(height: 12),
      FilledButton(style: FilledButton.styleFrom(backgroundColor: ink, foregroundColor: colors.canvas,
        minimumSize: const Size(0, 48)), onPressed: () => ref.read(curatedOutfitProvider.notifier).toggleBookmark(),
        child: Text(saved ? 'Remove from saved' : 'Save look')),
      Wrap(alignment: WrapAlignment.spaceBetween, children: [
        TextButton(onPressed: () => context.push('/plan/result'), child: Text('View details', style: label)),
        TextButton(onPressed: () => context.push('/plan'), child: Text('Plan a look', style: label)),
      ]),
      ExpansionTile(tilePadding: EdgeInsets.zero, title: Text('Why this works', style: label),
        expandedCrossAxisAlignment: CrossAxisAlignment.start,
        children: [for (final note in [look.venueRationale, look.weatherRationale, look.paletteRationale])
          if (note.isNotEmpty) Padding(padding: const EdgeInsets.only(bottom: 10), child: Text(note, style: small))]),
      const SizedBox(height: 12),
      Text('Adjust this look', style: label),
      const SizedBox(height: 6),
      Wrap(spacing: 8, runSpacing: 6, children: [
        for (final choice in ['More casual', 'Add a blazer'])
          OutlinedButton(onPressed: () => _modify(choice), child: Text(choice, style: small.copyWith(color: ink))),
      ]),
      const SizedBox(height: 8),
      TextField(controller: _chat, minLines: 1, maxLines: 3, textInputAction: TextInputAction.send,
        onSubmitted: _modify, decoration: InputDecoration(hintText: 'Try sneakers',
          suffixIcon: IconButton(tooltip: 'Apply change', icon: const Icon(Icons.arrow_upward),
            onPressed: () => _modify(_chat.text)))),
    ]);
  }
}

// Allocate columns from available space. Text and tap targets determine row height.
class _AdaptiveTiles extends StatelessWidget {
  final List<Widget> children;
  final double minWidth;
  const _AdaptiveTiles({required this.children, required this.minWidth});

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(builder: (context, box) {
      const gap = 12.0;
      final scale = MediaQuery.textScalerOf(context).scale(14) / 14;
      final width = box.maxWidth;
      final columns = width >= minWidth * 4 * scale + 3 * gap ? 4 :
          width >= minWidth * 2 * scale + gap ? 2 : 1;
      return Wrap(spacing: gap, runSpacing: gap, children: [
        for (final child in children)
          SizedBox(width: (width - (columns - 1) * gap) / columns, child: child),
      ]);
    });
  }
}

class _Inspiration extends StatelessWidget {
  final String photo;
  final String label;
  final VoidCallback onTap;
  const _Inspiration({required this.photo, required this.label, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final colors = OtdColors.of(context);
    return Semantics(button: true, child: Material(color: colors.card,
      clipBehavior: Clip.antiAlias, borderRadius: BorderRadius.circular(16),
      child: InkWell(onTap: onTap, child: Column(children: [
        AspectRatio(aspectRatio: 1.12, child: Image.network(photo, cacheWidth: 520, fit: BoxFit.cover,
          alignment: const Alignment(0, -.3), excludeFromSemantics: true,
          errorBuilder: (_, error, stack) => ColoredBox(color: colors.cardElevated,
            child: Icon(Icons.checkroom, color: colors.textSecondary, size: 36)))),
        Padding(padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
          child: Row(children: [
            Expanded(child: Text(label, style: TextStyle(fontFamily: 'Inter', fontSize: 15, fontWeight: FontWeight.w600,
              color: colors.textPrimary))),
            const SizedBox(width: 4), Icon(Icons.north_east, size: 17, color: colors.textPrimary),
          ])),
      ])),
    ));
  }
}

class _SelectorField extends StatelessWidget {
  final String label;
  final String value;
  final List<String> items;
  final bool isDark;
  final ValueChanged<String> onChanged;

  const _SelectorField({
    required this.label,
    required this.value,
    required this.items,
    required this.isDark,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    final textColor = isDark ? AppTheme.silkWhite : AppTheme.textIvoryDark;
    final mutedColor = isDark ? AppTheme.mutedSilver : AppTheme.textIvoryMuted;
    final elevatedColor = isDark ? AppTheme.elevatedNoir : AppTheme.elevatedIvory;
    final borderColor = isDark ? AppTheme.borderNoir : AppTheme.borderIvory;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: TextStyle(fontFamily: 'Inter', fontSize: 13, fontWeight: FontWeight.w700, color: mutedColor),
        ),
        const SizedBox(height: 4),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10),
          decoration: BoxDecoration(
            color: elevatedColor,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: borderColor),
          ),
          child: DropdownButtonHideUnderline(
            child: DropdownButton<String>(
              value: items.contains(value) ? value : items.first,
              isExpanded: true,
          itemHeight: null,
              dropdownColor: isDark ? AppTheme.surfaceNoir : AppTheme.surfaceIvory,
              items: items
                  .map((e) => DropdownMenuItem(
                        value: e,
                        child: Text(
                          e,
                          maxLines: 3,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(color: textColor, fontSize: 14, fontWeight: FontWeight.w500),
                        ),
                      ))
                  .toList(),
              onChanged: (v) {
                if (v != null) onChanged(v);
              },
            ),
          ),
        ),
      ],
    );
  }
}

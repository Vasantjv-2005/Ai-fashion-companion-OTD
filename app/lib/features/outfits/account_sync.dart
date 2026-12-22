import '../auth/auth_repository.dart';
import '../../shared/models/fashion_models.dart';

class AccountSync {
  final AccountRepository auth;
  final String userId;
  final int epoch;
  AccountSync(this.auth, this.userId) : epoch = auth.epoch;

  void check(dynamic row) {
    if (auth.epoch != epoch || row is! Map || row['userId'] != userId) {
      throw const AccountError('Account changed. Sign in again.');
    }
  }

  Future<void> upload(String name, List<String> colors) async {
    if (name.trim().length < 2 || name.trim().length > 100) {
      throw const AccountError('Set a display name of 2 to 100 characters first.');
    }
    final data = {'displayName': name.trim(), 'preferredColors': colors};
    dynamic result;
    try {
      result = await auth.request(epoch, 'PATCH', '/profile', data: data);
    } on AccountError catch (e) {
      if (e.statusCode != 404) rethrow;
      result = await auth.request(epoch, 'POST', '/profile', data: data);
    }
    check(result['data']);
  }

  Future<UserProfile> download(UserProfile current) async {
    final result = await auth.request(epoch, 'GET', '/profile');
    final row = result['data'];
    check(row);
    return current.copyWith(name: row['displayName'] as String?,
        palettePreferences: (row['preferredColors'] as List?)?.cast<String>());
  }

  Future<({List<OutfitRecommendation> incoming, int sent, int skipped})> merge(
      List<WardrobeItem> wardrobe, List<OutfitRecommendation> local) async {
    final items = {for (final item in wardrobe) item.id: item};
    final validId = RegExp(r'^[a-fA-F0-9]{24}$');
    String key(String name, List<String> ids) =>
        (ids.toList()..sort()).join(',') + ':' + name.trim().toLowerCase();
    final known = <String>{};
    final pending = <String, Map<String, dynamic>>{};
    final incoming = <OutfitRecommendation>[];
    var skipped = 0;
    const occasions = {'business': 'work', 'evening': 'formal', 'cocktail': 'party',
      'casual': 'casual', 'gym': 'gym', 'vacation': 'travel'};
    for (final look in local) {
      final ids = look.items.map((item) => item.id).toSet().toList();
      final title = look.title.trim();
      if (ids.isEmpty || ids.any((id) => !validId.hasMatch(id) || !items.containsKey(id)) ||
          title.length < 2 || title.length > 100) {
        skipped++;
        continue;
      }
      final signature = key(title, ids);
      known.add(signature);
      pending[signature] = {'name': title, 'clothingItemIds': ids,
        'occasion': occasions[look.occasion.name] ?? 'other', 'style': 'other', 'status': 'saved'};
    }
    for (var page = 1; ; page++) {
      final result = await auth.request(epoch, 'GET', '/outfits',
          query: {'page': page, 'limit': 100, 'status': 'saved'});
      final pagination = result['pagination'];
      if (pagination['page'] != page || pagination['totalPages'] is! int) {
        throw const AccountError('Invalid saved looks page.');
      }
      for (final row in result['data'] as List) {
        check(row);
        if (row['status'] != 'saved') continue;
        final name = row['name'] as String;
        final ids = (row['clothingItemIds'] as List).cast<String>();
        final signature = key(name, ids);
        pending.remove(signature);
        if (!known.add(signature)) continue;
        if (ids.isEmpty || !ids.every(items.containsKey)) {
          skipped++;
          continue;
        }
        final id = 'account_' + (row['_id'] as String);
        if (local.any((look) => look.id == id)) continue;
        incoming.add(OutfitRecommendation(id: id, title: name,
          description: 'Saved to your account', items: ids.map((id) => items[id]!).toList(),
          occasion: FashionOccasion.values.firstWhere((o) => occasions[o.name] == row['occasion'],
              orElse: () => FashionOccasion.casual),
          vibe: FashionVibe.minimalist, aiMatchScore: 0, weatherFitReason: '', isBookmarked: true));
      }
      if (page >= (pagination['totalPages'] as int)) break;
    }
    for (final data in pending.values) {
      final result = await auth.request(epoch, 'POST', '/outfits', data: data);
      check(result['data']);
      if (result['data']['status'] != 'saved') {
        throw const AccountError('Server needs the saved looks update.');
      }
    }
    return (incoming: incoming, sent: pending.length, skipped: skipped);
  }
}

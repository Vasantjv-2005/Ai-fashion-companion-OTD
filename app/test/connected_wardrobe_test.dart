import 'package:fashion_companion_app/features/outfits/account_sync.dart';
import 'dart:io';
import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fashion_companion_app/features/auth/auth_repository.dart';
import 'package:fashion_companion_app/features/wardrobe/wardrobe_repository.dart';
import 'package:fashion_companion_app/shared/models/fashion_models.dart';

void main() {
  test('Express, MongoDB, FashionCLIP and two clients share one wardrobe', () async {
    SharedPreferences.setMockInitialValues({});
    const api = 'http://127.0.0.1:5000/api';
    final native = Dio(BaseOptions(baseUrl: api));
    final second = Dio(BaseOptions(baseUrl: api));
    addTearDown(() {
      native.close(force: true);
      second.close(force: true);
    });
    final auth = AccountRepository(native);
    final email = 'wardrobe-${DateTime.now().microsecondsSinceEpoch}@example.com';
    const password = 'SampleOnly-2026!';
    final session = await auth.register(name: 'CI Wardrobe', email: email, password: password);
    final wardrobe = AccountWardrobe(auth, session.user.id);
    final image = File('/tmp/otd-test.jpg');
    final bytes = await image.readAsBytes();
    final suggestion = await auth.recognize(auth.epoch, bytes);
    expect(suggestion['confidence'], inInclusiveRange(0, 1));
    expect(suggestion['category'], isA<String>());
    expect(await wardrobe.addWithPhoto(WardrobeItem(
      id: 'local', name: 'Sample boots', category: GarmentCategory.footwear,
      color: 'Brown', imageUrl: image.path, purchasePrice: 0, addedDate: DateTime.now(),
    )), isTrue);
    final login = await second.post('/auth/login', data: {'email': email, 'password': password});
    final headers = Options(headers: {'Authorization': 'Bearer ${login.data['accessToken']}'});
    final list = await second.get('/wardrobe', options: headers);
    final row = (list.data['data'] as List).single;
    expect(row['category'], 'shoes');
    expect(row['userId'], session.user.id);
    final downloaded = await second.get('/wardrobe/images/${row['imageFileId']}',
        options: Options(responseType: ResponseType.bytes));
    expect(downloaded.data, orderedEquals(bytes));
    await second.post('/wardrobe', options: headers, data: {
      'name': 'New shirt', 'style': 'casual', 'season': ['summer'],
      'category': 'tops', 'color': 'Blue',
    });
    final all = await wardrobe.getWardrobeItems();
    expect(all.map((i) => i.name), unorderedEquals(['New shirt', 'Sample boots']));
    final sync = AccountSync(auth, session.user.id);
    await sync.upload('First name', ['Blue']);
    await sync.upload('Updated name', ['Green']);
    final profile = await second.get('/profile', options: headers);
    expect(profile.data['data']['displayName'], 'Updated name');
    expect(profile.data['data']['preferredColors'], ['Green']);
    final look = OutfitRecommendation(id: 'sample', title: 'Weekend test',
      description: '', items: all, occasion: FashionOccasion.casual,
      vibe: FashionVibe.minimalist, aiMatchScore: 0, weatherFitReason: '');
    expect((await sync.merge(all, [look])).sent, 1);
    expect((await sync.merge(all, [look])).sent, 0);
    expect((await sync.merge([], [])).skipped, 1);
    final imported = (await sync.merge(all, [])).incoming.single;
    expect(imported.title, look.title);
    expect(imported.items.map((i) => i.id), unorderedEquals(all.map((i) => i.id)));
    await wardrobe.deleteWardrobeItem(row['id']);
    expect((await wardrobe.getWardrobeItems()).single.name, 'New shirt');
    await auth.logout();
  }, skip: !const bool.fromEnvironment('OTD_INTEGRATION'), timeout: const Timeout(Duration(minutes: 2)));
}

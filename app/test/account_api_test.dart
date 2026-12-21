import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:fashion_companion_app/core/api/endpoints.dart';
import 'dart:convert';
import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fashion_companion_app/features/auth/auth_repository.dart';
import 'package:fashion_companion_app/features/wardrobe/wardrobe_repository.dart';
import 'package:fashion_companion_app/shared/models/fashion_models.dart';

void main() {
  late HttpServer server;
  late AccountRepository auth;
  late List<String> calls;
  late List<Map<String, dynamic>> bodies;
  late Dio http;
  const id = '123456789012345678901234';
  final row = {
    'id': id, 'userId': 'owner', 'name': 'Boots', 'color': 'black',
    'category': 'shoes', 'style': 'casual', 'season': ['winter'],
    'createdAt': '2026-01-01T00:00:00Z',
  };
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    calls = [];
    bodies = [];
    server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    http = Dio(BaseOptions(baseUrl: 'http://127.0.0.1:${server.port}/api'));
    auth = AccountRepository(http);
    server.listen((request) async {
      final path = request.uri.path;
      calls.add('${request.method} $path');
      final raw = await utf8.decoder.bind(request).join();
      final body = raw.isEmpty ? <String, dynamic>{} : jsonDecode(raw) as Map<String, dynamic>;
      bodies.add(body);
      final res = request.response;
      res.headers.contentType = ContentType.json;
      if (body['email'] == 'bad@example.com') {
        res.statusCode = 401;
        res.write('{}');
      } else if (path.startsWith('/api/auth/')) {
        final rotated = path == '/api/auth/refresh';
        if (body['email'] != 'missing@example.com') {
          res.cookies.add(Cookie('refreshToken', rotated ? 'second' : 'first')..httpOnly = true);
        }
        res.write(jsonEncode({
          'success': true, 'user': {'id': 'owner', 'name': 'Test', 'email': 'test@example.com'},
          'accessToken': rotated ? 'current' : 'expired',
        }));
      } else if (request.headers.value('authorization') != 'Bearer current') {
        res.statusCode = 401;
        res.write('{}');
      } else if (request.method == 'GET' && path == '/api/wardrobe') {
        final page = int.parse(request.uri.queryParameters['page']!);
        res.write(jsonEncode({
          'success': true, 'data': page == 1 ? [row] : [],
          'pagination': {'page': page, 'totalPages': 2},
        }));
      } else {
        res.write(jsonEncode({'success': true, 'data': row}));
      }
      await res.close();
    });
  });
  tearDown(() async {
    http.close(force: true);
    await server.close(force: true);
  });

  test('build configuration selects a matching pair of repositories', () async {
    final container = ProviderContainer();
    final selected = container.read(authRepositoryProvider);
    expect(selected, Endpoints.live ? isA<AccountRepository>() : isA<MockAuthRepository>());
    final wardrobe = container.read(wardrobeRepositoryProvider);
    expect(wardrobe, Endpoints.live ? isA<AccountWardrobe>() : isA<MockWardrobeRepository>());
    await Future<void>.delayed(Duration.zero);
    container.dispose();
  });

  test('login rotates an expired session once, pages through items and signs out', () async {
    await auth.login(email: ' test@example.com ', password: ' passphrase ');
    expect(bodies.first, {'email': 'test@example.com', 'password': ' passphrase '});
    final wardrobe = AccountWardrobe(auth, 'owner');
    final lists = await Future.wait([wardrobe.getWardrobeItems(), wardrobe.getWardrobeItems()]);
    expect(calls.where((c) => c == 'POST /api/auth/refresh'), hasLength(1));
    expect(bodies[calls.indexOf('POST /api/auth/refresh')]['refreshToken'], 'first');
    expect(lists.first.single.category, GarmentCategory.footwear);
    expect(calls.where((c) => c == 'GET /api/wardrobe').length, greaterThanOrEqualTo(5));
    await auth.logout();
    expect(calls.last, 'POST /api/auth/logout');
    expect(bodies.last, {'refreshToken': 'second'});
    expect(await auth.currentUser(), isNull);
    await expectLater(wardrobe.getWardrobeItems(), throwsA(isA<AccountError>()));
  });

  test('registration and item writes use strict API fields without device paths', () async {
    await auth.register(name: 'Test', email: 'test@example.com', password: 'password');
    expect(calls.first, 'POST /api/auth/register');
    final wardrobe = AccountWardrobe(auth, 'owner');
    final item = (await wardrobe.getWardrobeItems()).single;
    await wardrobe.addWardrobeItem(item);
    expect(bodies.last, {'name': 'Boots', 'brand': '', 'category': 'shoes',
      'style': 'casual', 'color': 'black', 'season': ['winter']});
    await wardrobe.updateWardrobeItem(item);
    expect(calls.last, 'PATCH /api/wardrobe/$id');
    await wardrobe.deleteWardrobeItem(id);
    expect(calls.last, 'DELETE /api/wardrobe/$id');
    await expectLater(AccountWardrobe(auth, 'another').getWardrobeItems(), throwsA(isA<AccountError>()));
  });

  test('rejected credentials and missing cookies never create local sessions', () async {
    for (final email in ['bad@example.com', 'missing@example.com']) {
      await expectLater(auth.login(email: email, password: 'password'), throwsA(isA<AccountError>()));
      expect(await auth.currentUser(), isNull);
    }
  });
}

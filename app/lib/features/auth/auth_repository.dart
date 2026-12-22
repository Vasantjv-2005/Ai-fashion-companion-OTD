import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import '../../core/api/endpoints.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'auth_models.dart';

abstract class AuthRepository {
  bool validateName(String name) => name.trim().length >= 2;
  bool validateEmail(String email) => RegExp(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$').hasMatch(email.trim());
  bool validatePassword(String password) => password.length >= 8;

  Future<AuthResponse> login({
    required String email,
    required String password,
  });

  Future<AuthResponse> register({
    required String name,
    required String email,
    required String password,
  });

  Future<void> logout();

  Future<AuthUser?> currentUser();
}

class MockAuthRepository extends AuthRepository {
  AuthUser? _cachedUser;

  @override
  Future<AuthResponse> login({
    required String email,
    required String password,
  }) async {
    // Simulate backend network latency
    await Future.delayed(const Duration(milliseconds: 700));

    final user = AuthUser(
      id: 'usr_mock_001',
      name: email.split('@').first.capitalize(),
      email: email,
      role: 'user',
    );
    const tokens = AuthTokens(
      accessToken: 'jwt_mock_access_token_12345',
      refreshToken: 'jwt_mock_refresh_token_67890',
    );

    _cachedUser = user;
    return AuthResponse(user: user, tokens: tokens);
  }

  @override
  Future<AuthResponse> register({
    required String name,
    required String email,
    required String password,
  }) async {
    await Future.delayed(const Duration(milliseconds: 800));

    final user = AuthUser(
      id: 'usr_${DateTime.now().millisecondsSinceEpoch}',
      name: name,
      email: email,
      role: 'user',
    );
    const tokens = AuthTokens(
      accessToken: 'jwt_mock_access_token_register_12345',
      refreshToken: 'jwt_mock_refresh_token_register_67890',
    );

    _cachedUser = user;
    return AuthResponse(user: user, tokens: tokens);
  }

  @override
  Future<void> logout() async {
    await Future.delayed(const Duration(milliseconds: 200));
    _cachedUser = null;
  }

  @override
  Future<AuthUser?> currentUser() async {
    return _cachedUser;
  }
}

extension StringExtension on String {
  String capitalize() {
    if (isEmpty) return this;
    return '${this[0].toUpperCase()}${substring(1)}';
  }
}

class AccountError implements Exception {
  final String message;
  final int? statusCode;
  const AccountError(this.message, [this.statusCode]);
  @override
  String toString() => message;
}

// Native sessions stay in memory. Never persist live credentials in preferences.
class AccountRepository extends AuthRepository {
  final Dio _http;
  AuthResponse? _session;
  Future<void>? _refreshing;
  int _epoch = 0;
  int get epoch => _epoch;
  void Function()? onExpired;

  AccountRepository(this._http);

  static AccountRepository configured() {
    final uri = Uri.tryParse(Endpoints.baseUrl);
    final local = uri != null && const ['localhost', '127.0.0.1', '10.0.2.2'].contains(uri.host);
    if (uri == null || uri.host.isEmpty || uri.userInfo.isNotEmpty ||
        uri.hasQuery || uri.hasFragment ||
        !(uri.scheme == 'https' || (kDebugMode && local && uri.scheme == 'http'))) {
      throw const AccountError('Configure a valid HTTPS API address.');
    }
    return AccountRepository(Dio(BaseOptions(
      baseUrl: uri.toString().replaceFirst(RegExp(r'/+$'), ''),
      followRedirects: false,
      connectTimeout: const Duration(seconds: 12),
      receiveTimeout: const Duration(seconds: 20),
    )));
  }

  Future<AuthResponse> _authenticate(String path, Map<String, String> data) async {
    final attempt = ++_epoch;
    _session = null;
    try {
      final response = await _http.post<dynamic>(path, data: data);
      final result = _parse(response);
      if (attempt != _epoch) throw const AccountError('Sign-in cancelled.');
      return _session = result;
    } on DioException catch (e) {
      throw AccountError(switch (e.response?.statusCode) {
        400 => 'Check your name, email and password.',
        401 => 'Incorrect email or password.',
        409 => 'An account already exists for this email.',
        429 => 'Too many attempts. Please wait and retry.',
        _ => 'Cannot reach the OTD service. Please try again.',
      });
    }
  }

  AuthResponse _parse(Response<dynamic> response) {
    const invalid = AccountError('Incomplete OTD session response.');
    final body = response.data;
    if (body is! Map || body['success'] != true || body['user'] is! Map<String, dynamic>) {
      throw invalid;
    }
    final user = AuthUser.fromJson(body['user'] as Map<String, dynamic>);
    final access = body['accessToken'];
    final refresh = response.headers['set-cookie']
        ?.map((line) => RegExp(r'^refreshToken=([^;]+)').firstMatch(line)?.group(1))
        .whereType<String>().firstOrNull;
    if (user.id.isEmpty || user.email.isEmpty || access is! String ||
        access.trim().isEmpty || refresh == null) {
      throw invalid;
    }
    return AuthResponse(user: user, tokens: AuthTokens(accessToken: access, refreshToken: refresh));
  }

  @override
  Future<AuthResponse> login({required String email, required String password}) =>
      _authenticate(Endpoints.login, {'email': email.trim(), 'password': password});

  @override
  Future<AuthResponse> register({required String name, required String email, required String password}) =>
      _authenticate(Endpoints.register, {'name': name.trim(), 'email': email.trim(), 'password': password});

  @override
  Future<AuthUser?> currentUser() async => _session?.user;

  Future<void> _rotate(AuthResponse old) async {
    try {
      final response = await _http.post<dynamic>(Endpoints.refreshToken,
          data: {'refreshToken': old.tokens.refreshToken});
      final next = _parse(response);
      if (next.user.id != old.user.id) throw const AccountError('Session changed.');
      if (identical(_session, old)) _session = next;
    } on DioException catch (e) {
      if ([400, 401, 403].contains(e.response?.statusCode)) _expire(old);
      throw const AccountError('Unable to refresh session. Please retry or sign in.');
    } on AccountError {
      _expire(old);
      rethrow;
    }
  }

  void _expire(AuthResponse old) {
    if (!identical(_session, old)) return;
    _session = null;
    _epoch++;
    onExpired?.call();
  }

  FormData _imageForm(List<int> bytes, {bool recognition = false}) {
    if (bytes.isEmpty || bytes.length > 5 * 1024 * 1024) {
      throw const AccountError('Choose an image up to 5 MB.');
    }
    bool matches(List<int> prefix, [int offset = 0]) =>
        bytes.length >= prefix.length + offset &&
        listEquals(bytes.sublist(offset, offset + prefix.length), prefix);
    final type = matches([255, 216, 255]) ? 'jpeg'
        : matches([137, 80, 78, 71, 13, 10, 26, 10]) ? 'png'
        : matches('RIFF'.codeUnits) && matches('WEBP'.codeUnits, 8) ? 'webp' : null;
    if (type == null) throw const AccountError('Use a JPEG, PNG or WebP photo.');
    return FormData.fromMap({
      if (recognition) 'minimumConfidence': '0',
      'image': MultipartFile.fromBytes(bytes, filename: 'garment.$type',
          contentType: DioMediaType('image', type)),
    });
  }

  Future<Map<String, dynamic>> recognize(int owner, List<int> bytes) async {
    final result = await request(owner, 'POST', '/wardrobe/recognize',
        multipart: () => _imageForm(bytes, recognition: true));
    final predictions = result['data']['predictions'] as List;
    if (predictions.isEmpty) throw const AccountError('No garment detected.');
    return predictions.first as Map<String, dynamic>;
  }

  Future<String> uploadPhoto(int owner, String itemId, List<int> bytes) async {
    final result = await request(owner, 'POST', '/wardrobe/$itemId/image',
        multipart: () => _imageForm(bytes));
    if (result['success'] != true || result['data']['itemId'] != itemId) {
      throw const AccountError('Photo upload was not confirmed.');
    }
    return result['data']['image']['fileId'] as String;
  }

  Future<dynamic> request(int owner, String method, String path,
      {Map<String, dynamic>? data, FormData Function()? multipart, Map<String, dynamic>? query}) async {
    for (var attempt = 0; attempt < 2; attempt++) {
      final current = _session;
      if (current == null || owner != _epoch) break;
      try {
        final response = await _http.request<dynamic>(path, data: multipart?.call() ?? data, queryParameters: query,
            options: Options(method: method, headers: {'Authorization': 'Bearer ${current.tokens.accessToken}'}));
        if (owner != _epoch) break;
        return response.data;
      } on DioException catch (e) {
        if (e.response?.statusCode != 401) {
          throw AccountError('Account request failed. Please try again.', e.response?.statusCode);
        }
        if (attempt == 1) {
          _expire(current);
          break;
        }
        if (identical(_session, current)) {
          final pending = _refreshing ??= _rotate(current);
          try {
            await pending;
          } finally {
            if (identical(_refreshing, pending)) _refreshing = null;
          }
        }
      }
    }
    throw const AccountError('Please sign in again.');
  }

  @override
  Future<void> logout() async {
    final old = _session;
    _epoch++;
    _session = null;
    _refreshing = null;
    if (old == null) return;
    try {
      await _http.post<dynamic>(Endpoints.logout, data: {'refreshToken': old.tokens.refreshToken});
    } on DioException {
      // Local sign-out must still succeed when the server is offline.
    }
  }
}

final authRepositoryProvider = Provider<AuthRepository>((ref) {
  if (Endpoints.live) {
    final account = AccountRepository.configured();
    ref.onDispose(() => account._http.close(force: true));
    return account;
  }
  return MockAuthRepository();
});

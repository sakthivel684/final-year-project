// lib/services/auth_service.dart
// Handles driver login / logout and stores credentials securely

import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../models/driver_model.dart';

class AuthService extends ChangeNotifier {
  // Backend base URL — change to your Flask server address
  static const String _baseUrl = 'http://192.168.1.100:5000';

  final _storage = const FlutterSecureStorage();

  Driver? _currentDriver;
  bool _isLoading = false;

  // ── Getters ──────────────────────────────────────────────────────────
  Driver? get currentDriver => _currentDriver;
  bool get isLoading => _isLoading;
  bool get isLoggedIn => _currentDriver != null;

  // ── Login ─────────────────────────────────────────────────────────────
  /// Authenticates the driver with employee ID and password.
  /// Returns null on success, or an error message string.
  Future<String?> login(String employeeId, String password) async {
    _isLoading = true;
    notifyListeners();

    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/login'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'employee_id': employeeId,
          'password': password,
        }),
      ).timeout(const Duration(seconds: 10));

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _currentDriver = Driver.fromJson(data['driver']);

        // Persist credentials for auto-login
        await _storage.write(key: 'employee_id', value: employeeId);
        await _storage.write(key: 'bus_id', value: data['driver']['bus_id'].toString());

        _isLoading = false;
        notifyListeners();
        return null; // Success
      } else {
        _isLoading = false;
        notifyListeners();
        return jsonDecode(response.body)['error'] ?? 'Login failed';
      }
    } catch (e) {
      _isLoading = false;
      notifyListeners();
      return 'Cannot connect to server. Check your network.';
    }
  }

  // ── Logout ────────────────────────────────────────────────────────────
  Future<void> logout() async {
    await _storage.deleteAll();
    _currentDriver = null;
    notifyListeners();
  }
}

// lib/services/location_service.dart
// Sends driver GPS coordinates to the backend every 5 seconds

import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:geolocator/geolocator.dart';
import 'package:http/http.dart' as http;

class LocationService extends ChangeNotifier {
  static const String _baseUrl = 'http://192.168.1.100:5000';

  Timer? _timer;
  Position? _currentPosition;
  bool _isTracking = false;
  String _statusMessage = 'Location tracking stopped';

  // ── Getters ──────────────────────────────────────────────────────────
  Position? get currentPosition => _currentPosition;
  bool get isTracking => _isTracking;
  String get statusMessage => _statusMessage;

  // ── Start tracking ────────────────────────────────────────────────────
  /// Begin sending GPS coordinates every 5 seconds.
  Future<void> startTracking(int busId) async {
    final hasPermission = await _checkPermission();
    if (!hasPermission) {
      _statusMessage = 'Location permission denied.';
      notifyListeners();
      return;
    }

    _isTracking = true;
    _statusMessage = 'Tracking active…';
    notifyListeners();

    // Send location immediately, then every 5 seconds
    await _sendLocation(busId);
    _timer = Timer.periodic(const Duration(seconds: 5), (_) async {
      await _sendLocation(busId);
    });
  }

  // ── Stop tracking ─────────────────────────────────────────────────────
  void stopTracking() {
    _timer?.cancel();
    _timer = null;
    _isTracking = false;
    _statusMessage = 'Location tracking stopped';
    notifyListeners();
  }

  // ── Private helpers ───────────────────────────────────────────────────
  Future<bool> _checkPermission() async {
    // Check if location services are enabled on the device
    final serviceEnabled = await Geolocator.isLocationServiceEnabled();
    if (!serviceEnabled) return false;

    // Check and request location permission
    LocationPermission permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) {
      permission = await Geolocator.requestPermission();
    }
    return permission == LocationPermission.whileInUse ||
        permission == LocationPermission.always;
  }

  Future<void> _sendLocation(int busId) async {
    try {
      // Get current position with high accuracy
      _currentPosition = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
        timeLimit: const Duration(seconds: 4),
      );

      final position = _currentPosition!;

      // POST coordinates to backend
      final response = await http.post(
        Uri.parse('$_baseUrl/update_location'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'bus_id':    busId,
          'latitude':  position.latitude,
          'longitude': position.longitude,
          'speed':     (position.speed * 3.6).toStringAsFixed(1), // m/s → km/h
          'heading':   position.heading,
          'accuracy':  position.accuracy,
        }),
      ).timeout(const Duration(seconds: 4));

      if (response.statusCode == 200) {
        _statusMessage =
            'Last update: ${DateTime.now().hour}:${DateTime.now().minute.toString().padLeft(2, '0')}';
      } else {
        _statusMessage = 'Server error: ${response.statusCode}';
      }
    } catch (e) {
      _statusMessage = 'Location update failed: ${e.runtimeType}';
    }
    notifyListeners();
  }

  @override
  void dispose() {
    stopTracking();
    super.dispose();
  }
}

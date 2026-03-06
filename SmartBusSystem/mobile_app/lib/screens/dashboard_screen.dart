// lib/screens/dashboard_screen.dart
// Driver's main dashboard — shows tracking status and navigation tabs

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../services/auth_service.dart';
import '../services/location_service.dart';
import 'attendance_screen.dart';
import 'map_screen.dart';
import '../screens/login_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  int _currentTab = 0;

  @override
  void initState() {
    super.initState();
    // Auto-start location tracking when dashboard loads
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final driver = context.read<AuthService>().currentDriver;
      if (driver != null) {
        context.read<LocationService>().startTracking(driver.busId);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final driver = context.watch<AuthService>().currentDriver;
    final locService = context.watch<LocationService>();

    final tabs = [
      _buildDashboardTab(driver, locService),
      const AttendanceScreen(),
      const MapScreen(),
    ];

    return Scaffold(
      appBar: AppBar(
        title: const Text('Smart Bus System'),
        backgroundColor: const Color(0xFF0D47A1),
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () async {
              context.read<LocationService>().stopTracking();
              await context.read<AuthService>().logout();
              if (!mounted) return;
              Navigator.pushReplacement(
                context,
                MaterialPageRoute(builder: (_) => const LoginScreen()),
              );
            },
            tooltip: 'Logout',
          ),
        ],
      ),
      body: tabs[_currentTab],
      bottomNavigationBar: NavigationBar(
        selectedIndex: _currentTab,
        onDestinationSelected: (i) => setState(() => _currentTab = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home), label: 'Home'),
          NavigationDestination(icon: Icon(Icons.list_alt), label: 'Attendance'),
          NavigationDestination(icon: Icon(Icons.map), label: 'Map'),
        ],
      ),
    );
  }

  Widget _buildDashboardTab(driver, LocationService locService) {
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // ── Welcome Card ────────────────────────────────────────────
          Card(
            color: const Color(0xFF0D47A1),
            child: ListTile(
              leading: const CircleAvatar(
                backgroundColor: Colors.white,
                child: Icon(Icons.person, color: Color(0xFF0D47A1)),
              ),
              title: Text(
                'Welcome, ${driver?.name ?? 'Driver'}',
                style: const TextStyle(
                  color: Colors.white, fontWeight: FontWeight.bold, fontSize: 18,
                ),
              ),
              subtitle: Text(
                'Bus: ${driver?.busNumber ?? '–'}  |  Route: ${driver?.route ?? '–'}',
                style: const TextStyle(color: Colors.white70),
              ),
            ),
          ),
          const SizedBox(height: 16),

          // ── Location Tracking Status Card ───────────────────────────
          Card(
            elevation: 3,
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(
                        Icons.location_on,
                        color: locService.isTracking ? Colors.green : Colors.grey,
                        size: 28,
                      ),
                      const SizedBox(width: 8),
                      const Text(
                        'GPS Tracking',
                        style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(locService.statusMessage),
                  if (locService.currentPosition != null) ...[
                    const SizedBox(height: 4),
                    Text(
                      'Lat: ${locService.currentPosition!.latitude.toStringAsFixed(6)}'
                      '  Lng: ${locService.currentPosition!.longitude.toStringAsFixed(6)}',
                      style: const TextStyle(fontFamily: 'monospace', fontSize: 12),
                    ),
                  ],
                  const SizedBox(height: 12),

                  // Start / Stop button
                  SizedBox(
                    width: double.infinity,
                    child: ElevatedButton.icon(
                      icon: Icon(locService.isTracking ? Icons.stop : Icons.play_arrow),
                      label: Text(locService.isTracking ? 'Stop Tracking' : 'Start Tracking'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor:
                            locService.isTracking ? Colors.red : Colors.green,
                        foregroundColor: Colors.white,
                      ),
                      onPressed: () {
                        if (locService.isTracking) {
                          locService.stopTracking();
                        } else {
                          final d = context.read<AuthService>().currentDriver;
                          if (d != null) locService.startTracking(d.busId);
                        }
                      },
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

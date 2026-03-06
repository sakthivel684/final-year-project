// lib/screens/map_screen.dart
// Live bus tracking map using Google Maps Flutter

import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:http/http.dart' as http;

class MapScreen extends StatefulWidget {
  const MapScreen({super.key});

  @override
  State<MapScreen> createState() => _MapScreenState();
}

class _MapScreenState extends State<MapScreen> {
  static const String _baseUrl = 'http://192.168.1.100:5000';

  // Default camera position — Chennai, India
  static const CameraPosition _initCamera = CameraPosition(
    target: LatLng(13.0827, 80.2707),
    zoom: 12,
  );

  GoogleMapController? _mapController;
  final Set<Marker> _markers = {};
  Timer? _refreshTimer;

  @override
  void initState() {
    super.initState();
    _fetchLocations();
    // Refresh bus positions every 6 seconds
    _refreshTimer = Timer.periodic(
      const Duration(seconds: 6), (_) => _fetchLocations(),
    );
  }

  @override
  void dispose() {
    _refreshTimer?.cancel();
    _mapController?.dispose();
    super.dispose();
  }

  Future<void> _fetchLocations() async {
    try {
      final response = await http
          .get(Uri.parse('$_baseUrl/location'))
          .timeout(const Duration(seconds: 5));

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        final locations = data['locations'] as List;

        final newMarkers = <Marker>{};
        for (final loc in locations) {
          final lat = double.parse(loc['latitude'].toString());
          final lng = double.parse(loc['longitude'].toString());
          final busNum = loc['bus_number'] as String;
          final speed = loc['speed']?.toString() ?? '0';

          newMarkers.add(
            Marker(
              markerId: MarkerId('bus_${loc['bus_id']}'),
              position: LatLng(lat, lng),
              icon: BitmapDescriptor.defaultMarkerWithHue(
                BitmapDescriptor.hueBlue,
              ),
              infoWindow: InfoWindow(
                title: 'Bus $busNum',
                snippet:
                    '${loc['route']} | ${loc['plate_number']} | ${speed} km/h',
              ),
            ),
          );
        }

        if (mounted) setState(() => _markers
          ..clear()
          ..addAll(newMarkers));
      }
    } catch (e) {
      // Silently fail — map remains with last known positions
    }
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        GoogleMap(
          initialCameraPosition: _initCamera,
          markers: _markers,
          myLocationEnabled: true,
          myLocationButtonEnabled: true,
          mapType: MapType.normal,
          onMapCreated: (controller) => _mapController = controller,
        ),

        // Refresh indicator overlay
        Positioned(
          top: 12, right: 12,
          child: FloatingActionButton.small(
            heroTag: 'refresh_map',
            onPressed: _fetchLocations,
            backgroundColor: Colors.white,
            child: const Icon(Icons.refresh, color: Color(0xFF0D47A1)),
          ),
        ),

        // Bus count badge
        Positioned(
          top: 12, left: 12,
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            decoration: BoxDecoration(
              color: const Color(0xFF0D47A1),
              borderRadius: BorderRadius.circular(20),
            ),
            child: Text(
              '${_markers.length} Bus${_markers.length != 1 ? 'es' : ''} Online',
              style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
            ),
          ),
        ),
      ],
    );
  }
}

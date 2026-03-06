// lib/screens/attendance_screen.dart
// Displays the attendance history for the logged-in driver's bus

import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

class AttendanceScreen extends StatefulWidget {
  const AttendanceScreen({super.key});

  @override
  State<AttendanceScreen> createState() => _AttendanceScreenState();
}

class _AttendanceScreenState extends State<AttendanceScreen> {
  static const String _baseUrl = 'http://192.168.1.100:5000';

  List<dynamic> _records = [];
  bool _isLoading = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _fetchAttendance();
  }

  Future<void> _fetchAttendance() async {
    setState(() { _isLoading = true; _error = null; });

    try {
      final response = await http
          .get(Uri.parse('$_baseUrl/attendance'))
          .timeout(const Duration(seconds: 10));

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        setState(() { _records = data['records']; });
      } else {
        setState(() { _error = 'Failed to load attendance'; });
      }
    } catch (e) {
      setState(() { _error = 'Cannot connect to server'; });
    } finally {
      setState(() { _isLoading = false; });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: RefreshIndicator(
        onRefresh: _fetchAttendance,
        child: _buildBody(),
      ),
    );
  }

  Widget _buildBody() {
    if (_isLoading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.error_outline, size: 48, color: Colors.red),
            const SizedBox(height: 8),
            Text(_error!, style: const TextStyle(fontSize: 16)),
            const SizedBox(height: 16),
            ElevatedButton.icon(
              icon: const Icon(Icons.refresh),
              label: const Text('Retry'),
              onPressed: _fetchAttendance,
            ),
          ],
        ),
      );
    }
    if (_records.isEmpty) {
      return const Center(child: Text('No attendance records for today.'));
    }

    return ListView.builder(
      padding: const EdgeInsets.all(12),
      itemCount: _records.length,
      itemBuilder: (_, i) {
        final r = _records[i];
        final isIn = r['status'] == 'IN';
        return Card(
          margin: const EdgeInsets.only(bottom: 10),
          child: ListTile(
            leading: CircleAvatar(
              backgroundColor: isIn ? Colors.green : Colors.orange,
              child: Icon(
                isIn ? Icons.login : Icons.logout,
                color: Colors.white,
              ),
            ),
            title: Text(
              'Bus ${r['bus_number']} — ${r['plate_number']}',
              style: const TextStyle(fontWeight: FontWeight.bold),
            ),
            subtitle: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Driver: ${r['driver_name'] ?? 'N/A'}'),
                Text('Conductor: ${r['conductor_name'] ?? 'N/A'}'),
                Text('Time: ${r['detected_at']}'),
              ],
            ),
            trailing: Chip(
              label: Text(r['status']),
              backgroundColor: isIn ? Colors.green.shade100 : Colors.orange.shade100,
              labelStyle: TextStyle(
                color: isIn ? Colors.green.shade800 : Colors.orange.shade800,
                fontWeight: FontWeight.bold,
              ),
            ),
            isThreeLine: true,
          ),
        );
      },
    );
  }
}

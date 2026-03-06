// lib/models/driver_model.dart
// Data model for the authenticated driver

class Driver {
  final int id;
  final String name;
  final String employeeId;
  final String phone;
  final int busId;
  final String busNumber;
  final String route;

  const Driver({
    required this.id,
    required this.name,
    required this.employeeId,
    required this.phone,
    required this.busId,
    required this.busNumber,
    required this.route,
  });

  factory Driver.fromJson(Map<String, dynamic> json) => Driver(
    id:         json['id'] as int,
    name:       json['name'] as String,
    employeeId: json['employee_id'] as String,
    phone:      json['phone'] as String? ?? '',
    busId:      json['bus_id'] as int,
    busNumber:  json['bus_number'] as String? ?? '',
    route:      json['route'] as String? ?? '',
  );
}

// lib/models/attendance_model.dart
class AttendanceRecord {
  final int id;
  final String busNumber;
  final String plateNumber;
  final String driverName;
  final String conductorName;
  final String status;       // 'IN' or 'OUT'
  final String detectedAt;

  const AttendanceRecord({
    required this.id,
    required this.busNumber,
    required this.plateNumber,
    required this.driverName,
    required this.conductorName,
    required this.status,
    required this.detectedAt,
  });

  factory AttendanceRecord.fromJson(Map<String, dynamic> json) => AttendanceRecord(
    id:            json['id'] as int,
    busNumber:     json['bus_number'] as String,
    plateNumber:   json['plate_number'] as String,
    driverName:    json['driver_name'] as String? ?? 'N/A',
    conductorName: json['conductor_name'] as String? ?? 'N/A',
    status:        json['status'] as String,
    detectedAt:    json['detected_at'] as String,
  );
}

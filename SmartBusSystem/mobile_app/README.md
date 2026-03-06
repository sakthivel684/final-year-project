# 🚌 Smart Bus Automated Attendance & Live Tracking System

> **Final Year Project** — Computer Science / IT  
> Combines Computer Vision (YOLOv8 + OCR), GPS Tracking, REST APIs, Flutter Mobile App, and a Web Dashboard.

---

## 📁 Project Structure

```
SmartBusSystem/
│
├── backend/                    # Flask REST API Server
│   ├── app.py                  # Main Flask entry point
│   ├── requirements.txt        # Python dependencies
│   ├── .env.example            # Environment configuration template
│   ├── anpr/
│   │   ├── detector.py         # YOLOv8 + Tesseract ANPR pipeline
│   │   └── camera_feed.py      # Live camera frame processor
│   ├── routes/
│   │   └── api_routes.py       # All REST API endpoints
│   ├── services/
│   │   ├── attendance_service.py  # IN/OUT business logic
│   │   └── location_service.py    # GPS data logic
│   └── database/
│       ├── db_config.py        # MySQL connection pool
│       └── schema.sql          # Database schema + sample data
│
├── training/
│   └── train.py                # YOLOv8 custom training script
│
├── dataset/
│   ├── data.yaml               # YOLO dataset config
│   └── images/                 # Place bus images here
│
├── mobile_app/                 # Flutter Driver App
│   ├── pubspec.yaml
│   └── lib/
│       ├── main.dart
│       ├── screens/
│       │   ├── login_screen.dart
│       │   ├── dashboard_screen.dart
│       │   ├── attendance_screen.dart
│       │   └── map_screen.dart
│       ├── services/
│       │   ├── auth_service.dart
│       │   └── location_service.dart
│       └── models/
│           └── driver_model.dart
│
├── web_dashboard/              # Browser Monitoring Dashboard
│   ├── index.html
│   ├── style.css
│   └── dashboard.js
│
└── docs/
    ├── api_examples.txt        # curl-ready API examples
    └── dataset_format.txt      # Dataset collection guide
```

---

## ⚙️ System Architecture

```
[Camera] ──► [YOLOv8 Detection] ──► [Tesseract OCR] ──► [Flask API]
                                                              │
                                                         [MySQL DB]
                                                              │
[Driver Phone] ──GPS──► [Flutter App] ──POST──► [Flask API]  │
                                                              │
                                          [Web Dashboard] ◄──┘
```

---

## 🛠️ Step-by-Step Setup

### STEP 1 — Install Prerequisites

**Python 3.11+**
```
https://www.python.org/downloads/
```

**MySQL Server**
```
https://dev.mysql.com/downloads/mysql/
```

**Tesseract OCR**
```
Windows: https://github.com/UB-Mannheim/tesseract/wiki
Linux:   sudo apt install tesseract-ocr
Mac:     brew install tesseract
```

**Flutter SDK**
```
https://docs.flutter.dev/get-started/install
```

---

### STEP 2 — Database Setup

1. Open MySQL Workbench or command line
2. Run the schema:
```sql
source SmartBusSystem/backend/database/schema.sql
```
Or manually:
```bash
mysql -u root -p < backend/database/schema.sql
```

---

### STEP 3 — Backend Setup

```bash
# Navigate to backend folder
cd SmartBusSystem/backend

# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env and set your MySQL password and Tesseract path
```

Edit `.env`:
```
DB_PASSWORD=your_mysql_password
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

---

### STEP 4 — Run the Flask Backend

```bash
cd SmartBusSystem/backend
python app.py
```

Expected output:
```
 * Running on http://0.0.0.0:5000
 * Debug mode: on
```

Test the server:
```bash
curl http://localhost:5000/health
# Expected: {"status": "ok", "service": "Smart Bus Backend API"}
```

---

### STEP 5 — Run the ANPR Camera Feed

Open a new terminal:
```bash
cd SmartBusSystem/backend
python anpr/camera_feed.py

# With a specific camera (e.g. external USB camera):
python anpr/camera_feed.py --source 1

# With an IP camera:
python anpr/camera_feed.py --source "rtsp://192.168.1.10/live"
```

A window will open showing the live camera feed with detected plate annotations.

---

### STEP 6 — Train Custom YOLOv8 Model (Optional)

If you have your own labelled dataset:
```bash
cd SmartBusSystem/training
python train.py --epochs 50 --batch 8
```

Copy the trained model:
```bash
copy training\runs\license_plate\weights\best.pt backend\models\best.pt
```

If skipping training, the system uses YOLOv8 pretrained weights (may be less accurate for plates).

---

### STEP 7 — Open the Web Dashboard

Simply open in a browser:
```
SmartBusSystem/web_dashboard/index.html
```

> ⚠️ **Google Maps**: Replace `YOUR_GOOGLE_MAPS_API_KEY` in `index.html` with a real key from  
> https://console.cloud.google.com — The dashboard works with demo data even without a Maps key.

---

### STEP 8 — Run the Flutter Mobile App

```bash
cd SmartBusSystem/mobile_app

# Install Flutter packages
flutter pub get

# Update backend URL in:
#   lib/services/auth_service.dart    → _baseUrl
#   lib/services/location_service.dart → _baseUrl
# Change to your machine's local IP e.g. http://192.168.1.100:5000

# Run on Android device / emulator
flutter run

# Build APK for installation
flutter build apk --release
```

**Android Permissions** — Add to `android/app/src/main/AndroidManifest.xml`:
```xml
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION"/>
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION"/>
<uses-permission android:name="android.permission.INTERNET"/>
```

---

## 🧪 How to Test the System

### Manual Attendance Test
```bash
# Mark a bus as IN
curl -X POST http://localhost:5000/mark_attendance \
  -H "Content-Type: application/json" \
  -d '{"plate_number": "TN01AB1234", "confidence": 0.95}'

# Check attendance
curl http://localhost:5000/attendance

# Mark same bus as OUT (second detection)
curl -X POST http://localhost:5000/mark_attendance \
  -H "Content-Type: application/json" \
  -d '{"plate_number": "TN01AB1234", "confidence": 0.88}'
```

### Manual Location Test
```bash
# Send GPS coordinates
curl -X POST http://localhost:5000/update_location \
  -H "Content-Type: application/json" \
  -d '{"bus_id": 1, "latitude": 13.0827, "longitude": 80.2707, "speed": 45.2}'

# Check location
curl http://localhost:5000/location
```

---

## 📦 Complete Package Summary

| File | Purpose |
|------|---------|
| `backend/app.py` | Flask server entry point |
| `backend/anpr/detector.py` | YOLOv8 + OCR detection |
| `backend/anpr/camera_feed.py` | Live camera processor |
| `backend/routes/api_routes.py` | REST API endpoints |
| `backend/services/attendance_service.py` | IN/OUT business logic |
| `backend/services/location_service.py` | GPS data handling |
| `backend/database/schema.sql` | MySQL schema |
| `backend/database/db_config.py` | DB connection pool |
| `backend/requirements.txt` | Python dependencies |
| `training/train.py` | Model training script |
| `dataset/data.yaml` | YOLO dataset config |
| `mobile_app/` | Complete Flutter app |
| `web_dashboard/` | Browser monitoring UI |
| `docs/api_examples.txt` | curl API examples |
| `docs/dataset_format.txt` | Dataset guide |

---

## 📊 Technologies Used

| Layer | Technology |
|-------|-----------|
| Detection | YOLOv8 (Ultralytics) |
| OCR | Tesseract via pytesseract |
| Image Processing | OpenCV |
| Backend API | Flask (Python) |
| Database | MySQL |
| Mobile App | Flutter (Dart) |
| GPS | Geolocator plugin |
| Maps (Mobile) | google_maps_flutter |
| Maps (Web) | Google Maps JavaScript API |
| Web Dashboard | HTML5 + CSS3 + Vanilla JS |

---

*Built for Final Year Project Demonstration — Smart Bus Automated Attendance & Live Tracking System*

# Postman Companion App Backend

A production-ready FastAPI backend for **India Post's last-mile delivery operations**. This system replaces paper delivery slips and enables efficient delivery tracking, route optimization, and proof of delivery.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Server](#running-the-server)
- [API Endpoints](#api-endpoints)
- [Testing with Bruno/Postman](#testing-with-brunopostman)
- [Project Structure](#project-structure)

---

## Features

- ✅ **JWT Authentication** - Secure login for postmen
- ✅ **Delivery Management** - Daily delivery lists with status tracking
- ✅ **Real-time Location Tracking** - GPS updates with WebSocket broadcast
- ✅ **Route Optimization** - Nearest Neighbor algorithm for efficient delivery
- ✅ **Proof of Delivery** - OTP verification, photo, and signature support
- ✅ **Offline Sync Support** - Idempotent APIs for poor connectivity
- ✅ **Customer Location Pins** - Preferred over geocoded addresses

---

## Tech Stack

| Component      | Technology             |
| -------------- | ---------------------- |
| Framework      | FastAPI (Python 3.10+) |
| Database       | PostgreSQL             |
| ORM            | SQLAlchemy             |
| Validation     | Pydantic               |
| Authentication | JWT (OAuth2)           |
| Real-time      | WebSockets             |
| Migrations     | Alembic                |

---

## Installation

### Prerequisites

- Python 3.10 or higher
- PostgreSQL 14+
- pip (Python package manager)

### Step 1: Clone and Setup Virtual Environment

```bash
# Navigate to project directory
cd postman_backend

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On macOS/Linux:
source .venv/bin/activate

# On Windows:
.venv\Scripts\activate
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Setup PostgreSQL Database

```bash
# Start PostgreSQL (macOS with Homebrew)
brew services start postgresql@14

# Create database
createdb postman_db

# Or using psql:
psql -U postgres -c "CREATE DATABASE postman_db;"
```

### Step 4: Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env
```

Edit `.env` file with your settings:

```env
# Application
APP_NAME="Postman Companion API"
DEBUG=true

# Database
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/postman_db

# JWT Secret (generate with: openssl rand -hex 32)
JWT_SECRET_KEY=your-super-secret-key-here
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=480
```

### Step 5: Run Database Migrations

```bash
alembic upgrade head
```

### Step 6: Seed Sample Data

```bash
python -m scripts.seed_data
```

This creates test data with credentials:

- **Employee ID:** `IP001234`
- **Password:** `password123`

---

## Running the Server

### Development Mode (with auto-reload)

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production Mode

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Access Points

| URL                          | Description                       |
| ---------------------------- | --------------------------------- |
| http://localhost:8000        | API Root                          |
| http://localhost:8000/docs   | Swagger UI (Interactive API Docs) |
| http://localhost:8000/redoc  | ReDoc (API Documentation)         |
| http://localhost:8000/health | Health Check                      |

---

## API Endpoints

### Authentication

#### `POST /api/v1/auth/login`

Authenticate and get JWT token (OAuth2 form).

**Request (Form URL Encoded):**

```
username=IP001234
password=password123
```

**Response:**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 28800
}
```

---

#### `POST /api/v1/auth/login/json`

Authenticate using JSON body.

**Request:**

```json
{
  "employee_id": "IP001234",
  "password": "password123"
}
```

**Response:** Same as above

---

#### `GET /api/v1/auth/me`

Get current authenticated user profile.

**Headers:**

```
Authorization: Bearer <access_token>
```

**Response:**

```json
{
  "id": "uuid-string",
  "employee_id": "IP001234",
  "name": "Rajesh Kumar",
  "phone": "9876543210",
  "post_office_code": "110001",
  "beat_area": "Connaught Place",
  "is_on_duty": false
}
```

---

### Deliveries

#### `GET /api/v1/postman/{postman_id}/deliveries`

Get daily delivery list for a postman.

**Headers:**

```
Authorization: Bearer <access_token>
```

**Query Parameters:**

- `delivery_date` (optional): Date in YYYY-MM-DD format (default: today)

**Response:**

```json
{
  "date": "2025-12-19T00:00:00",
  "postman_id": "uuid-string",
  "total_parcels": 5,
  "pending_count": 5,
  "delivered_count": 0,
  "failed_count": 0,
  "parcels": [
    {
      "id": "parcel-uuid",
      "tracking_number": "EE123456789IN",
      "recipient_name": "Priya Sharma",
      "recipient_phone": "9876500001",
      "recipient_address": "A-101, ABC Apartments, Janpath Road",
      "recipient_pincode": "110001",
      "status": "PENDING",
      "delivery_sequence": 1,
      "parcel_type": "Speed Post",
      "is_cod": false,
      "cod_amount": 0,
      "has_customer_pin": true,
      "delivery_lat": 28.632,
      "delivery_lng": 77.217
    }
  ]
}
```

---

#### `POST /api/v1/parcel/{parcel_id}/status`

Update delivery status of a parcel.

**Headers:**

```
Authorization: Bearer <access_token>
```

**Request:**

```json
{
  "new_status": "OUT_FOR_DELIVERY",
  "lat": 28.6315,
  "lng": 77.2167,
  "client_timestamp": "2025-12-19T10:00:00Z",
  "client_update_id": "unique-uuid-for-idempotency"
}
```

**Valid Status Values:**

- `PENDING`
- `OUT_FOR_DELIVERY`
- `DELIVERED`
- `FAILED`
- `RESCHEDULED`

**Valid Status Transitions:**

| From             | To                             |
| ---------------- | ------------------------------ |
| PENDING          | OUT_FOR_DELIVERY               |
| OUT_FOR_DELIVERY | DELIVERED, FAILED, RESCHEDULED |
| FAILED           | OUT_FOR_DELIVERY, RESCHEDULED  |
| RESCHEDULED      | OUT_FOR_DELIVERY               |

**For FAILED status, include failure reason:**

```json
{
  "new_status": "FAILED",
  "failure_reason": "CUSTOMER_NOT_AVAILABLE",
  "failure_notes": "Tried 3 times, no response"
}
```

**Failure Reasons:**

- `CUSTOMER_NOT_AVAILABLE`
- `WRONG_ADDRESS`
- `ADDRESS_NOT_FOUND`
- `CUSTOMER_REFUSED`
- `COD_NOT_READY`
- `ACCESS_RESTRICTED`
- `WEATHER_ISSUE`
- `OTHER`

**Response:**

```json
{
  "parcel_id": "uuid",
  "tracking_number": "EE123456789IN",
  "previous_status": "PENDING",
  "new_status": "OUT_FOR_DELIVERY",
  "updated_at": "2025-12-19T10:00:00Z",
  "is_duplicate": false
}
```

---

#### `GET /api/v1/parcel/{parcel_id}/location-pin`

Get location pin for navigation.

**Headers:**

```
Authorization: Bearer <access_token>
```

**Response:**

```json
{
  "parcel_id": "uuid",
  "has_customer_pin": true,
  "customer_pin": {
    "lat": 28.632,
    "lng": 77.217,
    "accuracy": 10.5
  },
  "address_location": {
    "lat": 28.6315,
    "lng": 77.2167
  },
  "preferred_location": {
    "lat": 28.632,
    "lng": 77.217,
    "accuracy": 10.5
  }
}
```

---

### Location Tracking

#### `POST /api/v1/location/update`

Submit GPS location update.

**Headers:**

```
Authorization: Bearer <access_token>
```

**Request:**

```json
{
  "lat": 28.6315,
  "lng": 77.2167,
  "accuracy": 10.5,
  "altitude": 220.0,
  "speed": 5.5,
  "heading": 180.0,
  "battery_level": 75,
  "is_charging": false,
  "client_timestamp": "2025-12-19T10:30:00Z",
  "active_parcel_id": "parcel-uuid"
}
```

**Response:**

```json
{
  "received": true,
  "server_timestamp": "2025-12-19T10:30:01Z",
  "next_update_interval": 30
}
```

> **Note:** Location is only recorded when postman has active deliveries (OUT_FOR_DELIVERY status). This protects privacy.

---

#### `GET /api/v1/location/current`

Get current postman's last known location.

**Headers:**

```
Authorization: Bearer <access_token>
```

**Response:**

```json
{
  "postman_id": "uuid",
  "lat": 28.6315,
  "lng": 77.2167,
  "accuracy": 10.5,
  "speed": 5.5,
  "heading": 180.0,
  "timestamp": "2025-12-19T10:30:00Z",
  "active_parcel_id": "parcel-uuid"
}
```

---

#### `WS /ws/location/{postman_id}?token={jwt_token}`

WebSocket for real-time location updates.

**Connection URL:**

```
ws://localhost:8000/ws/location/{postman_id}?token={access_token}
```

**Receives:** JSON location updates when postman's location changes.

---

### Route Optimization

#### `GET /api/v1/route/optimize/{postman_id}`

Get optimized delivery route.

**Headers:**

```
Authorization: Bearer <access_token>
```

**Response:**

```json
{
  "postman_id": "uuid",
  "generated_at": "2025-12-19T10:00:00Z",
  "total_parcels": 5,
  "algorithm_used": "nearest_neighbor",
  "start_lat": 28.6315,
  "start_lng": 77.2167,
  "route": [
    {
      "sequence": 1,
      "parcel_id": "uuid",
      "tracking_number": "EE123456789IN",
      "recipient_name": "Priya Sharma",
      "recipient_address": "A-101, ABC Apartments",
      "lat": 28.632,
      "lng": 77.217,
      "is_customer_pin": true,
      "estimated_distance_meters": 500,
      "estimated_time_seconds": 240
    }
  ],
  "total_distance_meters": 5000,
  "total_time_seconds": 3600
}
```

---

#### `POST /api/v1/route/optimize/{postman_id}`

Get optimized route with custom options.

**Headers:**

```
Authorization: Bearer <access_token>
```

**Request:**

```json
{
  "current_lat": 28.63,
  "current_lng": 77.215,
  "exclude_delivered": true,
  "exclude_failed": false
}
```

---

### Proof of Delivery

#### `POST /api/v1/parcel/{parcel_id}/generate-otp`

Generate OTP for delivery verification.

**Headers:**

```
Authorization: Bearer <access_token>
```

**Response:**

```json
{
  "parcel_id": "uuid",
  "otp_sent": true,
  "message": "OTP sent to customer's registered mobile number"
}
```

> **Note:** Parcel must be in `OUT_FOR_DELIVERY` status.

---

#### `POST /api/v1/parcel/{parcel_id}/verify-otp`

Verify OTP before completing delivery.

**Headers:**

```
Authorization: Bearer <access_token>
```

**Request:**

```json
{
  "otp_code": "123456"
}
```

**Response:**

```json
{
  "verified": true
}
```

---

#### `POST /api/v1/parcel/{parcel_id}/proof`

Submit complete proof of delivery.

**Headers:**

```
Authorization: Bearer <access_token>
```

**Request:**

```json
{
  "otp_code": "123456",
  "has_photo": true,
  "photo_path": "/uploads/pod/parcel-uuid.jpg",
  "photo_captured_at": "2025-12-19T11:00:00Z",
  "has_signature": false,
  "received_by_name": "Priya Sharma",
  "received_by_relation": "SELF",
  "delivery_notes": "Delivered at door"
}
```

**Receiver Relations:**

- `SELF`
- `FAMILY`
- `NEIGHBOR`
- `SECURITY`
- `OFFICE_STAFF`
- `OTHER`

**Response:**

```json
{
  "parcel_id": "uuid",
  "tracking_number": "EE123456789IN",
  "otp_verified": true,
  "has_photo": true,
  "has_signature": false,
  "received_by_name": "Priya Sharma",
  "received_by_relation": "SELF",
  "submitted_at": "2025-12-19T11:00:00Z"
}
```

> **Note:** Submitting proof automatically marks the parcel as `DELIVERED`.

---

### Health Check

#### `GET /health`

Check if the API is running.

**Response:**

```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

---

## Testing with Bruno/Postman

### Setup Environment Variables

Create an environment with:

| Variable     | Value                            |
| ------------ | -------------------------------- |
| `base_url`   | `http://localhost:8000/api/v1`   |
| `token`      | (paste after login)              |
| `postman_id` | (paste from /auth/me response)   |
| `parcel_id`  | (paste from deliveries response) |

### Test Flow

1. **Login** → Copy `access_token`
2. **Get Profile** (`/auth/me`) → Copy `id` as `postman_id`
3. **Get Deliveries** → Copy a `parcel_id`
4. **Optimize Route** → See delivery order
5. **Update Status** → Set to `OUT_FOR_DELIVERY`
6. **Submit Location** → GPS tracking starts
7. **Generate OTP** → Get OTP for delivery
8. **Submit Proof** → Complete delivery

### Sample Bruno Collection Structure

```
Postman Companion API/
├── Auth/
│   ├── Login (Form)
│   ├── Login (JSON)
│   └── Get Profile
├── Deliveries/
│   ├── Get Delivery List
│   ├── Update Status
│   └── Get Location Pin
├── Location/
│   ├── Submit Location
│   └── Get Current Location
├── Route/
│   └── Get Optimized Route
└── Proof of Delivery/
    ├── Generate OTP
    ├── Verify OTP
    └── Submit Proof
```

---

## Project Structure

```
postman_backend/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI application
│   ├── api/
│   │   ├── deps.py                # Dependencies (auth)
│   │   └── routers/
│   │       ├── auth.py            # Authentication endpoints
│   │       ├── delivery.py        # Delivery management
│   │       ├── location.py        # GPS tracking
│   │       ├── route.py           # Route optimization
│   │       ├── proof_of_delivery.py
│   │       └── websocket.py       # Real-time location
│   ├── core/
│   │   ├── config.py              # Settings
│   │   ├── database.py            # Database connection
│   │   └── security.py            # JWT & password
│   ├── models/                    # SQLAlchemy models
│   │   ├── postman.py
│   │   ├── parcel.py
│   │   ├── delivery_status_history.py
│   │   ├── location_update.py
│   │   └── proof_of_delivery.py
│   ├── schemas/                   # Pydantic schemas
│   │   ├── auth.py
│   │   ├── parcel.py
│   │   ├── location.py
│   │   ├── route.py
│   │   └── proof_of_delivery.py
│   └── services/                  # Business logic
│       ├── auth_service.py
│       ├── delivery_service.py
│       ├── location_service.py
│       ├── route_service.py
│       └── pod_service.py
├── alembic/                       # Database migrations
├── scripts/
│   └── seed_data.py               # Test data seeder
├── requirements.txt
├── .env.example
└── README.md
```

---

## Error Responses

All errors return:

```json
{
  "detail": "Error message here"
}
```

| Status Code | Meaning                                 |
| ----------- | --------------------------------------- |
| 400         | Bad Request (validation error)          |
| 401         | Unauthorized (invalid/missing token)    |
| 403         | Forbidden (not authorized for resource) |
| 404         | Not Found                               |
| 500         | Internal Server Error                   |

---

## Test Credentials

After seeding:

- **Employee ID:** `IP001234`
- **Password:** `password123`

---

## License

Proprietary - India Post

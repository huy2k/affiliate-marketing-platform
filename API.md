# API Endpoints Reference

Complete API reference for all services in the affiliate platform.

---

## Auth Service (Port 8001)

Base URL: `http://localhost:8001`

### Public Endpoints

#### Register User
```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "username": "publisher1",
  "email": "publisher@example.com",
  "password": "secure_password",
  "role": "publisher"  // admin, advertiser, publisher
}

Response: 201 Created
{
  "id": 1,
  "username": "publisher1",
  "email": "publisher@example.com",
  "role": "publisher",
  "created_at": "2026-06-17T10:00:00Z"
}
```

#### Login
```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "username": "publisher1",
  "password": "secure_password"
}

Response: 200 OK
{
  "access_token": "eyJhbGc...",
  "refresh_token": "eyJhbGc...",
  "token_type": "bearer"
}
```

#### Refresh Token
```http
POST /api/v1/auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGc..."
}

Response: 200 OK
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer"
}
```

### Protected Endpoints

#### Logout
```http
POST /api/v1/auth/logout
Authorization: Bearer {access_token}

Response: 200 OK
{
  "message": "Logged out successfully"
}
```

#### Get Current User
```http
GET /api/v1/users/me
Authorization: Bearer {access_token}

Response: 200 OK
{
  "id": 1,
  "username": "publisher1",
  "email": "publisher@example.com",
  "role": "publisher",
  "created_at": "2026-06-17T10:00:00Z"
}
```

---

## Campaign Service (Port 8002)

Base URL: `http://localhost:8002`

### Campaign Management

#### Create Campaign (Advertiser/Admin)
```http
POST /api/v1/campaigns
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "name": "Summer Sale Campaign",
  "description": "Promote summer products",
  "landing_url": "https://advertiser.com/summer-sale",
  "commission_rate": 0.15,
  "commission_type": "percentage",
  "status": "active",
  "is_public": true,
  "auto_approve": true
}

Response: 201 Created
{
  "id": 1,
  "name": "Summer Sale Campaign",
  "advertiser_id": 2,
  "status": "active",
  "is_public": true,
  "commission_rate": 0.15,
  ...
}
```

#### List Campaigns
```http
GET /api/v1/campaigns?status=active&is_public=true
Authorization: Bearer {access_token}

Response: 200 OK
[
  {
    "id": 1,
    "name": "Summer Sale Campaign",
    "status": "active",
    "commission_rate": 0.15,
    ...
  }
]
```

#### Get Campaign
```http
GET /api/v1/campaigns/1
Authorization: Bearer {access_token}

Response: 200 OK
{
  "id": 1,
  "name": "Summer Sale Campaign",
  "landing_url": "https://advertiser.com/summer-sale",
  ...
}
```

#### Update Campaign
```http
PATCH /api/v1/campaigns/1
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "status": "paused",
  "commission_rate": 0.20
}

Response: 200 OK
{
  "id": 1,
  "status": "paused",
  "commission_rate": 0.20,
  ...
}
```

### Publisher Applications

#### Apply to Campaign (Publisher)
```http
POST /api/v1/applications
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "campaign_id": 1,
  "note": "I have a tech blog with 10k monthly visitors"
}

Response: 201 Created
{
  "id": 1,
  "publisher_id": 3,
  "campaign_id": 1,
  "status": "approved",  // auto-approved if public campaign
  "tracking_token": "a1b2c3d4...",
  "created_at": "2026-06-17T10:00:00Z"
}
```

#### List Applications
```http
GET /api/v1/applications?status=approved
Authorization: Bearer {access_token}

Response: 200 OK
[
  {
    "id": 1,
    "campaign_id": 1,
    "status": "approved",
    "tracking_token": "a1b2c3d4...",
    ...
  }
]
```

#### Update Application Status (Admin)
```http
PATCH /api/v1/applications/1
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "status": "approved"
}

Response: 200 OK
{
  "message": "Application status updated",
  "application_id": 1,
  "status": "approved",
  "tracking_token": "a1b2c3d4..."
}
```

---

## Tracking Service (Port 8003)

Base URL: `http://localhost:8003`

### Public Endpoints

#### Click Redirect
```http
GET /click?pub_id=3&camp_id=1&tid=a1b2c3d4...

Response: 302 Found
Location: https://advertiser.com/summer-sale?aff_sub=uuid-click-id
```

This endpoint:
1. Validates the tracking token
2. Records the click event
3. Generates a unique `click_id`
4. Publishes event to Kafka
5. Redirects user to advertiser landing page

### Protected Endpoints

#### Generate Tracking Link
```http
POST /api/v1/tracking-links
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "campaign_id": 1,
  "publisher_id": 3,
  "custom_params": {}
}

Response: 200 OK
{
  "tracking_url": "http://localhost:8003/click?pub_id=3&camp_id=1&tid=a1b2c3d4...",
  "tracking_token": "a1b2c3d4...",
  "campaign_id": 1,
  "publisher_id": 3,
  "created_at": "2026-06-17T10:00:00Z"
}
```

#### Get Click Data
```http
GET /api/v1/clicks/{click_id}
Authorization: Bearer {access_token}

Response: 200 OK
{
  "click_id": "uuid-click-id",
  "publisher_id": 3,
  "campaign_id": 1,
  "ip": "192.168.1.1",
  "user_agent": "Mozilla/5.0...",
  "timestamp": "2026-06-17T10:00:00Z"
}
```

---

## Postback Service (Port 8004)

Base URL: `http://localhost:8004`

### Public Endpoints

#### Receive Postback (Advertiser)
```http
POST /api/v1/postback
Content-Type: application/json

{
  "click_id": "uuid-click-id",
  "order_id": "ORDER-12345",
  "amount": 99.99,
  "currency": "USD",
  "status": "success",
  "idempotency_key": "unique-key-123"  // optional
}

Response: 200 OK
{
  "id": 1,
  "click_id": "uuid-click-id",
  "order_id": "ORDER-12345",
  "publisher_id": 3,
  "campaign_id": 1,
  "status": "pending",
  "amount": 99.99,
  "currency": "USD",
  "payout": 14.99,  // calculated based on commission rate
  "created_at": "2026-06-17T10:00:00Z"
}
```

### Protected Endpoints

#### Get Conversion
```http
GET /api/v1/conversions/1
Authorization: Bearer {access_token}

Response: 200 OK
{
  "id": 1,
  "click_id": "uuid-click-id",
  "order_id": "ORDER-12345",
  "publisher_id": 3,
  "campaign_id": 1,
  "status": "pending",
  "amount": 99.99,
  "payout": 14.99,
  "created_at": "2026-06-17T10:00:00Z"
}
```

#### Update Conversion Status (Admin)
```http
PATCH /api/v1/conversions/1/status
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "status": "approved",
  "payout": 14.99
}

Response: 200 OK
{
  "message": "Status updated",
  "conversion_id": 1,
  "status": "approved"
}
```

#### Get Publisher Statistics
```http
GET /api/v1/publishers/3/stats
Authorization: Bearer {access_token}

Response: 200 OK
{
  "total_conversions": 150,
  "total_amount": 15000.00,
  "total_payout": 2250.00,
  "approved_conversions": 140,
  "pending_conversions": 8,
  "rejected_conversions": 2
}
```

---

## Health Check Endpoints

All services provide health check endpoints:

```http
GET /api/v1/health  # Auth, Campaign, Postback
GET /health         # Tracking

Response: 200 OK
{
  "status": "healthy",
  "service": "service-name"
}
```

---

## Error Responses

All services return consistent error responses:

```json
{
  "detail": "Error message"
}
```

Common HTTP status codes:
- `400 Bad Request` - Invalid input
- `401 Unauthorized` - Missing or invalid token
- `403 Forbidden` - Insufficient permissions
- `404 Not Found` - Resource not found
- `409 Conflict` - Resource already exists
- `422 Unprocessable Entity` - Validation error
- `500 Internal Server Error` - Server error

---

## Authentication

Most endpoints require authentication. Include the JWT token in the Authorization header:

```http
Authorization: Bearer {access_token}
```

To get a token:
1. Register or login via Auth Service
2. Use the returned `access_token` in subsequent requests
3. Refresh token when expired using `refresh_token`

---

## Complete Flow Example

### 1. User Registration & Login
```bash
# Register as publisher
curl -X POST http://localhost:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"pub1","email":"pub1@test.com","password":"pass123","role":"publisher"}'

# Login
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"pub1","password":"pass123"}'
# Save access_token
```

### 2. Browse and Apply to Campaign
```bash
# List campaigns
curl -X GET http://localhost:8002/api/v1/campaigns \
  -H "Authorization: Bearer {access_token}"

# Apply to campaign
curl -X POST http://localhost:8002/api/v1/applications \
  -H "Authorization: Bearer {access_token}" \
  -H "Content-Type: application/json" \
  -d '{"campaign_id":1,"note":"Great fit for my audience"}'
# Save tracking_token
```

### 3. Generate Tracking Link
```bash
curl -X POST http://localhost:8003/api/v1/tracking-links \
  -H "Authorization: Bearer {access_token}" \
  -H "Content-Type: application/json" \
  -d '{"campaign_id":1,"publisher_id":3}'
# Get tracking_url
```

### 4. User Clicks Link
```bash
# User clicks the tracking link (public endpoint)
curl -L http://localhost:8003/click?pub_id=3&camp_id=1&tid={tracking_token}
# User is redirected to advertiser site with click_id
```

### 5. Advertiser Sends Postback
```bash
# After user converts, advertiser calls postback
curl -X POST http://localhost:8004/api/v1/postback \
  -H "Content-Type: application/json" \
  -d '{
    "click_id":"{click_id}",
    "order_id":"ORD-123",
    "amount":99.99,
    "currency":"USD",
    "status":"success"
  }'
```

### 6. Check Statistics
```bash
# Publisher checks earnings
curl -X GET http://localhost:8004/api/v1/publishers/3/stats \
  -H "Authorization: Bearer {access_token}"
```

---

## Interactive API Documentation

Each service provides interactive Swagger UI documentation:

- Auth Service: http://localhost:8001/docs
- Campaign Service: http://localhost:8002/docs
- Tracking Service: http://localhost:8003/docs
- Postback Service: http://localhost:8004/docs

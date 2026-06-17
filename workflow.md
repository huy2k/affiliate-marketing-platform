# Kiến trúc Microservice cho Affiliate Platform (FastAPI)

Tài liệu này mô tả lại hệ thống bằng kiến trúc microservice, trong đó mỗi thành phần chạy độc lập, giao tiếp qua API và message broker, và được xây dựng bằng FastAPI để tận dụng hiệu năng async, validation mạnh mẽ và tài liệu API tự động.

---

## 1. Tổng quan kiến trúc

```mermaid
flowchart LR
    User[Publisher / Admin / Advertiser] --> Gateway[API Gateway / BFF]
    Gateway --> Auth[Auth Service]
    Gateway --> Campaign[Campaign Service]
    Gateway --> Tracking[Tracking Service]
    Gateway --> Postback[Postback Service]
    Gateway --> Report[Report Service]
    Gateway --> Notify[Notification Service]

    Tracking --> Redis[(Redis)]
    Tracking --> Kafka[(Kafka / RabbitMQ)]
    Postback --> Redis
    Report --> DB[(PostgreSQL)]
    Campaign --> DB
    Auth --> DB
    Notify --> DB

    Kafka --> Worker[Event Worker]
    Worker --> Mongo[(MongoDB)]
    Worker --> DB
```

### Các service chính
- **API Gateway / BFF**: điểm vào duy nhất cho frontend và các hệ thống bên ngoài.
- **Auth Service**: đăng nhập, phân quyền, JWT, quản lý session.
- **Campaign Service**: quản lý chiến dịch, trạng thái, điều kiện traffic, payout.
- **Tracking Service**: tạo affiliate link, sinh click_id, redirect người dùng.
- **Postback Service**: nhận dữ liệu conversion từ advertiser.
- **Report Service**: thống kê doanh thu, hoa hồng, hiệu suất publisher.
- **Notification Service**: gửi email, webhook, push notification.
- **Event Worker**: xử lý background job, cập nhật thống kê và ghi log.

---

## 2. Luồng Đăng ký & Kích hoạt Chiến dịch (Onboarding Flow)

### Mục tiêu
Publisher đăng ký tham gia chiến dịch, hệ thống kiểm tra điều kiện và cấp phát tracking resource một cách tự động.

### Bước 1: Publisher chọn chiến dịch
- Publisher gọi API:
  - `GET /api/v1/campaigns`
  - `GET /api/v1/campaigns/{campaign_id}`
- Frontend hiển thị thông tin:
  - hoa hồng
  - loại traffic được chấp nhận
  - điều kiện duyệt
  - thời hạn chiến dịch

### Bước 2: Publisher đăng ký tham gia
- Publisher gọi API:
  - `POST /api/v1/applications`
- Payload ví dụ:
  - `publisher_id`
  - `campaign_id`
  - `note`
  - `website_url`

### Bước 3: Hệ thống xử lý trạng thái
- Nếu chiến dịch là **Public**:
  - Campaign Service tự động cập nhật trạng thái thành `approved`
  - tạo bản ghi `publisher_campaign_mapping`
- Nếu chiến dịch là **Private**:
  - trạng thái chuyển thành `pending`
  - gửi event sang Notification Service để Admin duyệt thủ công

### Bước 4: Cấp phát tracking link
- Khi trạng thái là `approved`, Tracking Service tự động sinh:
  - `tracking_token`
  - `affiliate_link`
  - `publisher_campaign_id`
- Link có dạng:
  - `https://yourdomain.com/click?pub_id={publisher_id}&camp_id={campaign_id}&tid={tracking_token}`

### API liên quan
- `POST /api/v1/applications`
- `PATCH /api/v1/applications/{id}`
- `GET /api/v1/publisher/{id}/campaigns`
- `POST /api/v1/tracking-links/generate`

---

## 3. Luồng Tracking Click & Điều hướng (Traffic Flow)

### Mục tiêu
Ghi nhận hành vi click của người dùng và redirect họ đến landing page của advertiser với độ trễ thấp nhất.

### Bước 1: Người dùng click vào link affiliate
- Request đến `GET /click`
- Params ví dụ:
  - `pub_id`
  - `camp_id`
  - `tid`

### Bước 2: Tracking Service kiểm tra hợp lệ
- FastAPI service kiểm tra:
  - publisher có hợp lệ không
  - campaign đang active không
  - tracking token có đúng không
  - traffic policy có thỏa mãn không

### Bước 3: Tạo click record
- Service sinh `click_id` (UUID)
- Tạo payload:
  - `click_id`
  - `publisher_id`
  - `campaign_id`
  - `tracking_token`
  - `ip`
  - `user_agent`
  - `timestamp`
  - `referer`

### Bước 4: Xử lý bất đồng bộ
- Tracking Service không chờ ghi DB trực tiếp.
- Dữ liệu được đẩy vào:
  - Redis cache để kiểm tra nhanh
  - Kafka / RabbitMQ để worker xử lý nền

### Bước 5: Redirect người dùng
- Sau khi tạo dữ liệu, service trả về `302` hoặc `307` redirect đến advertiser URL.
- `click_id` có thể được truyền qua:
  - query param: `?aff_sub={click_id}`
  - cookie: `affiliate_click_id`

### Ví dụ redirect
- `https://advertiser.com/landing-page?aff_sub=UUID_123`

### API liên quan
- `GET /click`
- `POST /api/v1/tracking-events`

---

## 4. Luồng Ghi nhận Chuyển đổi (Conversion Flow) & Postback

### Mục tiêu
Khi advertiser xác nhận khách hàng hoàn tất giao dịch, hệ thống ghi nhận conversion và tính toán hoa hồng.

### Kịch bản A: Server-to-Server Postback
- Advertiser gọi API backend của hệ thống:
  - `POST /api/v1/postback`
- Payload ví dụ:
  - `click_id`
  - `order_id`
  - `status=success`
  - `amount`
  - `currency`
  - `payout`

### Kịch bản B: Tracking Script trên Thank-you page
- Advertiser nhúng script JS do hệ thống cung cấp.
- Script đọc `click_id` từ cookie hoặc URL.
- Script gửi request:
  - `POST /api/v1/conversions`

### Bước 1: Postback Service nhận request
- FastAPI service validate payload.
- Kiểm tra xem `click_id` đã tồn tại chưa.
- Nếu request bị lặp lại, dùng idempotency key hoặc unique constraint để tránh double payout.

### Bước 2: Tìm mapping gốc
- Postback Service gọi đến Event Worker hoặc lookup service để tìm:
  - publisher_id
  - campaign_id
  - commission rule
  - tracking token

### Bước 3: Xử lý conversion
- Worker cập nhật:
  - trạng thái conversion = `approved` / `pending` / `rejected`
  - payout
  - revenue
  - commission balance

### Bước 4: Cập nhật báo cáo
- Report Service đọc dữ liệu mới và cập nhật dashboard realtime.
- Notification Service có thể gửi thông báo cho publisher/admin.

### API liên quan
- `POST /api/v1/postback`
- `POST /api/v1/conversions`
- `GET /api/v1/conversions/{id}`

---

## 5. Luồng xử lý dữ liệu theo microservice

### Service responsibilities

| Service | Vai trò | Data store |
|---|---|---|
| Auth Service | xác thực, phân quyền | PostgreSQL |
| Campaign Service | CRUD chiến dịch, trạng thái | PostgreSQL |
| Tracking Service | tạo link, redirect, log click | Redis + MongoDB |
| Postback Service | nhận conversion | PostgreSQL + Redis |
| Report Service | tổng hợp dashboard | PostgreSQL / ClickHouse |
| Notification Service | email, webhook | PostgreSQL + SMTP |
| Event Worker | xử lý async job | Kafka + Redis |

### Giao tiếp giữa các service
- **Synchronous**: HTTP REST / gRPC
- **Asynchronous**: Kafka hoặc RabbitMQ
- **Caching**: Redis cho lookup nhanh và rate limiting

---

## 6. Các yêu cầu kỹ thuật quan trọng

### Đảm bảo tính toàn vẹn dữ liệu
- dùng `idempotency_key` cho postback
- unique constraint cho `click_id`, `order_id`
- xử lý retry policy với DLQ

### Hiệu năng
- Tracking Service phải tối ưu cho latency thấp
- redirect dùng response `302` nhanh
- ghi click event bất đồng bộ

### Bảo mật
- validate input bằng Pydantic
- JWT access token + refresh token
- bảo vệ API bằng rate limit và CORS policy

### Giám sát
- logging chuẩn với structured logs
- tracing qua OpenTelemetry
- metrics: latency, error rate, throughput

---

## 7. Mô hình xử lý end-to-end

### 1. Publisher đăng ký tham gia
`Frontend -> API Gateway -> Campaign Service -> Auth Service -> DB`

### 2. Người dùng click link
`User -> Tracking Service -> Redis/Kafka -> Event Worker -> MongoDB`

### 3. Advertiser gửi postback
`Advertiser -> Postback Service -> Validation -> Event Worker -> Report Service`

---

## 8. Kết luận

Với kiến trúc FastAPI microservice, hệ thống có thể:
- scale từng service riêng biệt
- tối ưu cho tracking real-time
- giảm coupling giữa campaign, postback và reporting
- dễ bảo trì, kiểm thử và deploy theo từng module

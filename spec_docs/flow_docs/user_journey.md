# FLOW DOC — Login & Token Lifecycle

> Xem thêm: `app_docs/app_context.md` · `api_docs/v1/auth_login.md`

---

## FLOW 1: Đăng nhập (Login)

### TRIGGER
- **User action:** Bấm nút "Đăng nhập" sau khi nhập email + password

### HAPPY PATH
1. User gửi `POST /api/v1/auth/login` với `{ email, password }`
2. System validate input — email đúng format, password không rỗng
3. System tra cứu user theo email trong DB
4. System verify password bằng bcrypt so với `hashed_password`
5. System kiểm tra `is_active = TRUE`
6. System tạo `access_token` (JWT, TTL 30 phút)
7. System tạo `refresh_token` (JWT, TTL 7 ngày) → lưu vào bảng `refresh_tokens`
8. Trả về `200` với `{ access_token, refresh_token, token_type, expires_in }`

### FAILURE CASES

| Tình huống | Hệ thống làm gì | HTTP code |
|------------|-----------------|-----------|
| Email không tồn tại | Trả `"Invalid email or password"` | 401 |
| Password sai | Trả `"Invalid email or password"` (cùng message) | 401 |
| `is_active = FALSE` | Trả `"Account is inactive"` | 403 |
| Thiếu field `email` hoặc `password` | FastAPI tự validate, trả validation error | 422 |
| Email sai format | FastAPI tự validate, trả validation error | 422 |
| DB timeout / lỗi server | Log lỗi nội bộ, trả `"Internal server error"` — không expose chi tiết DB | 500 |

### API NEEDED
- `POST /api/v1/auth/login`

### DATA CONTRACT
- **Input:** `{ email: string, password: string }`
- **Output:** `{ access_token, refresh_token, token_type: "bearer", expires_in: 1800 }`
- **Side effects:** Tạo record mới trong bảng `refresh_tokens`

---

## FLOW 2: Làm mới token (Refresh)

### TRIGGER
- **System event:** `access_token` hết hạn (client nhận `401` từ API bất kỳ)
- **User action:** Client tự động gọi refresh trước khi hết hạn (silent refresh)

### HAPPY PATH
1. Client gửi `POST /api/v1/auth/refresh` với `{ refresh_token }`
2. System decode và verify chữ ký JWT
3. System tra cứu token trong bảng `refresh_tokens`, kiểm tra `revoked = FALSE` và `expires_at` còn hiệu lực
4. System tra cứu user, kiểm tra `is_active = TRUE`
5. System tạo `access_token` mới (TTL 30 phút)
6. Trả về `200` với `{ access_token, token_type, expires_in }`

### FAILURE CASES

| Tình huống | Hệ thống làm gì | HTTP code |
|------------|-----------------|-----------|
| Token sai chữ ký / không hợp lệ | Trả `"Invalid token"` | 401 |
| Token hết hạn (`expires_at` quá khứ) | Trả `"Refresh token expired"` | 401 |
| Token đã bị revoke | Trả `"Refresh token revoked"` | 401 |
| User bị khoá sau khi login | Trả `"Account is inactive"` | 403 |

### API NEEDED
- `POST /api/v1/auth/refresh`

### DATA CONTRACT
- **Input:** `{ refresh_token: string }`
- **Output:** `{ access_token, token_type: "bearer", expires_in: 1800 }`
- **Side effects:** Không — refresh token giữ nguyên, không xoay vòng (v1)

---

## FLOW 3: Đăng xuất (Logout)

### TRIGGER
- **User action:** Bấm nút "Đăng xuất"

### HAPPY PATH
1. Client gửi `POST /api/v1/auth/logout` với `{ refresh_token }` và `Authorization: Bearer <access_token>`
2. System verify `access_token` trong header
3. System tìm `refresh_token` trong DB
4. System set `revoked = TRUE`
5. Trả về `200` với `{ message: "Logged out successfully" }`

### FAILURE CASES

| Tình huống | Hệ thống làm gì | HTTP code |
|------------|-----------------|-----------|
| `access_token` không hợp lệ / hết hạn | Trả `"Unauthorized"` | 401 |
| `refresh_token` không tồn tại trong DB | Trả `"Token not found"` | 404 |
| Token đã bị revoke trước đó | Trả `200` — idempotent, không báo lỗi | 200 |

### API NEEDED
- `POST /api/v1/auth/logout`

### DATA CONTRACT
- **Input:** Header `Authorization: Bearer <access_token>` + Body `{ refresh_token: string }`
- **Output:** `{ message: "Logged out successfully" }`
- **Side effects:** Set `revoked = TRUE` trong bảng `refresh_tokens`
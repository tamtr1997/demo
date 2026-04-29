# API SPEC — POST /api/v1/auth/login

## CONTEXT
- **Thuộc flow:** Login Flow — `flow_docs/user_journey.md` (Flow 1)
- **Business rule áp dụng:**
  - Rule #1: Không phân biệt "email không tồn tại" vs "sai password" trong response
  - Rule #2: Tài khoản `is_active = FALSE` → từ chối ngay

---

## REQUEST
- **Method:** `POST`
- **Path:** `/api/v1/auth/login`
- **Auth:** Không yêu cầu (public endpoint)
- **Body:**
```json
{
  "email":    "string, required, format: email",
  "password": "string, required, min_length: 1"
}
```

---

## RESPONSE

- **200 — Login thành công:**
```json
{
  "access_token":  "string (JWT)",
  "refresh_token": "string (JWT)",
  "token_type":    "bearer",
  "expires_in":    1800
}
```

- **401 — Sai thông tin đăng nhập:**
```json
{ "detail": "Invalid email or password" }
```

- **403 — Tài khoản bị khoá:**
```json
{ "detail": "Account is inactive" }
```

- **422 — Validation error (FastAPI tự xử lý):**
```json
{
  "detail": [
    { "loc": ["body", "email"], "msg": "value is not a valid email address", "type": "value_error.email" }
  ]
}
```

---

## BUSINESS LOGIC (Viết cho AI đọc)

```
// 1. FastAPI/Pydantic validate input: email format, password không rỗng
// 2. Query DB: SELECT * FROM users WHERE email = :email
// 3. Nếu user không tồn tại → raise 401 "Invalid email or password"
//    (KHÔNG trả 404 — tránh user enumeration)
// 4. Verify password: passlib.verify(plain_password, user.hashed_password)
// 5. Nếu verify thất bại → raise 401 "Invalid email or password"
//    (cùng message với bước 3)
// 6. Kiểm tra user.is_active == True → nếu False → raise 403 "Account is inactive"
// 7. Tạo access_token: JWT với payload { sub: user.id, exp: now + 30min }
// 8. Tạo refresh_token: JWT với payload { sub: user.id, exp: now + 7days }
// 9. Lưu refresh_token vào DB: INSERT INTO refresh_tokens (user_id, token, expires_at)
// 10. Return 200 với access_token + refresh_token

// KHÔNG xử lý rate-limiting ở đây (v1 — ghi chú làm sau)
// KHÔNG gửi notification hay email khi login
```

---

## DEPENDENCIES
- `UserRepository.get_by_email(email)` → trả `User | None`
- `security.verify_password(plain, hashed)` → `bool`
- `security.create_access_token(user_id)` → `str`
- `security.create_refresh_token(user_id)` → `str`
- `RefreshTokenRepository.save(user_id, token, expires_at)` → `None`

---

# API SPEC — POST /api/v1/auth/refresh

## CONTEXT
- **Thuộc flow:** Refresh Token Flow — `flow_docs/user_journey.md` (Flow 2)
- **Business rule áp dụng:**
  - Rule #3: `revoked = TRUE` → từ chối
  - Rule #2: Tài khoản bị khoá sau login → vẫn từ chối khi refresh

---

## REQUEST
- **Method:** `POST`
- **Path:** `/api/v1/auth/refresh`
- **Auth:** Không yêu cầu
- **Body:**
```json
{
  "refresh_token": "string, required"
}
```

---

## RESPONSE

- **200 — Token mới:**
```json
{
  "access_token": "string (JWT)",
  "token_type":   "bearer",
  "expires_in":   1800
}
```

- **401 — Token không hợp lệ / hết hạn / đã revoke:**
```json
{ "detail": "Invalid token" }
{ "detail": "Refresh token expired" }
{ "detail": "Refresh token revoked" }
```

- **403 — Tài khoản bị khoá:**
```json
{ "detail": "Account is inactive" }
```

---

## BUSINESS LOGIC (Viết cho AI đọc)

```
// 1. Decode JWT: jose.decode(token, SECRET_KEY, algorithms=["HS256"])
//    → nếu lỗi chữ ký hoặc malformed → raise 401 "Invalid token"
// 2. Kiểm tra exp trong payload → nếu hết hạn → raise 401 "Refresh token expired"
// 3. Query DB: SELECT * FROM refresh_tokens WHERE token = :token
//    → nếu không tìm thấy → raise 401 "Invalid token"
// 4. Kiểm tra revoked == False → nếu True → raise 401 "Refresh token revoked"
// 5. Query user: SELECT * FROM users WHERE id = :user_id
// 6. Kiểm tra user.is_active == True → nếu False → raise 403 "Account is inactive"
// 7. Tạo access_token mới: JWT với payload { sub: user.id, exp: now + 30min }
// 8. Return 200 với access_token mới

// KHÔNG xoay vòng refresh_token (stateless refresh — v1)
// KHÔNG cập nhật expires_at của refresh_token
```

---

## DEPENDENCIES
- `security.decode_token(token)` → `payload | raise JWTError`
- `RefreshTokenRepository.get_by_token(token)` → `RefreshToken | None`
- `UserRepository.get_by_id(user_id)` → `User | None`
- `security.create_access_token(user_id)` → `str`

---

# API SPEC — POST /api/v1/auth/logout

## CONTEXT
- **Thuộc flow:** Logout Flow — `flow_docs/user_journey.md` (Flow 3)
- **Business rule áp dụng:**
  - Rule #4: `access_token` không bị revoke — chỉ revoke `refresh_token`
  - Idempotent: logout nhiều lần vẫn trả `200`

---

## REQUEST
- **Method:** `POST`
- **Path:** `/api/v1/auth/logout`
- **Auth:** `Bearer <access_token>` required
- **Body:**
```json
{
  "refresh_token": "string, required"
}
```

---

## RESPONSE

- **200 — Logout thành công:**
```json
{ "message": "Logged out successfully" }
```

- **401 — access_token không hợp lệ:**
```json
{ "detail": "Unauthorized" }
```

- **404 — refresh_token không tồn tại:**
```json
{ "detail": "Token not found" }
```

---

## BUSINESS LOGIC (Viết cho AI đọc)

```
// 1. FastAPI dependency: verify access_token từ Authorization header
//    → nếu không hợp lệ / hết hạn → raise 401 "Unauthorized"
// 2. Query DB: SELECT * FROM refresh_tokens WHERE token = :refresh_token
//    → nếu không tìm thấy → raise 404 "Token not found"
// 3. Nếu revoked == True → return 200 ngay (idempotent — không báo lỗi)
// 4. UPDATE refresh_tokens SET revoked = TRUE WHERE token = :refresh_token
// 5. Return 200 { message: "Logged out successfully" }

// KHÔNG xoá record khỏi DB — giữ lại để audit log
// KHÔNG blacklist access_token — dựa vào TTL ngắn (30 phút)
```

---

## DEPENDENCIES
- `security.get_current_user(token)` → FastAPI dependency, trả `User | raise 401`
- `RefreshTokenRepository.get_by_token(token)` → `RefreshToken | None`
- `RefreshTokenRepository.revoke(token)` → `None`
# APP CONTEXT — Auth Service

## WHO (Ai dùng app này?)

- **Primary user:** Người dùng cuối đã đăng ký tài khoản, muốn truy cập hệ thống
- **Secondary user:** Dev / AI coding assistant đọc spec để implement
- **Pain point họ đang có:** Cần xác thực danh tính an toàn, không muốn đăng nhập lại liên tục sau khi token hết hạn

---

## WHAT (App làm gì cốt lõi?)

- **Core value:** Xác thực người dùng bằng Email + Password, duy trì session an toàn bằng JWT
- **Các domain chính:** Auth / User / Token
- **Domain KHÔNG thuộc scope:** Đăng ký tài khoản (register) · Quên mật khẩu (forgot password) · Google OAuth · Phân quyền RBAC

---

## HOW (App hoạt động thế nào — business flow)

> Viết dạng user journey, không phải tech flow

1. User nhập email + password → gửi `POST /auth/login`
2. System kiểm tra email tồn tại → verify password bằng bcrypt
3. Nếu hợp lệ → cấp `access_token` (30 phút) + `refresh_token` (7 ngày)
4. User dùng `access_token` trong header để gọi các API khác
5. Khi `access_token` hết hạn → dùng `refresh_token` gọi `/auth/refresh` → nhận token mới
6. User đăng xuất → gọi `/auth/logout` → `refresh_token` bị revoke ngay lập tức

---

## BUSINESS RULES (Luật không được phá vỡ)

- Sai email hay sai password đều trả cùng một message `"Invalid email or password"` — không tiết lộ email có tồn tại hay không
- Tài khoản `is_active = FALSE` bị từ chối ở bước login **và** bước refresh
- Một `refresh_token` chỉ dùng được một lần trạng thái — sau khi revoke không thể dùng lại
- `access_token` không bị revoke qua logout — dựa vào TTL ngắn (30 phút) để tự expire

---

## GLOSSARY (Ngôn ngữ của app này)

- **access_token:** JWT ngắn hạn (30 phút) dùng để xác thực từng request API
- **refresh_token:** JWT dài hạn (7 ngày) dùng để lấy `access_token` mới, lưu trong DB
- **Bearer:** Scheme truyền token qua HTTP header `Authorization: Bearer <token>`
- **revoke:** Đánh dấu `refresh_token` là `revoked = TRUE` trong DB, không thể dùng lại
- **is_active:** Cờ trạng thái tài khoản — `FALSE` nghĩa là bị khoá, không thể đăng nhập
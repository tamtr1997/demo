# Spec Docs — Auth Module

> Stack: FastAPI · SQLite · JWT (Access + Refresh Token)

## Cấu trúc thư mục

```
spec_docs/
├── app_docs/
│   └── app_context.md        ← WHO / WHAT / HOW / Business Rules / Glossary
├── flow_docs/
│   └── user_journey.md       ← Login Flow · Refresh Flow · Logout Flow
└── api_docs/
    └── v1/
        └── auth.md           ← POST /login · POST /refresh · POST /logout
```

## Thứ tự đọc

1. `app_docs/app_context.md` — hiểu toàn cảnh trước
2. `flow_docs/user_journey.md` — hiểu logic rẽ nhánh
3. `api_docs/v1/auth.md` — implement từng endpoint

## Prompt nhanh cho AI

```
Đọc spec tại:
- app_docs/app_context.md
- flow_docs/user_journey.md
- api_docs/v1/auth.md

Implement module Auth cho FastAPI + SQLite theo đúng spec.
Bắt đầu với: core/security.py → services/auth_service.py → api/v1/auth.py
```
# AI-Knowledge-Base

### Tên dự án đề xuất: DocuMind – Intelligent Knowledge Management System.
Trong 1 tổ chức, tài liệu thường nằm rải rác ở PDF, DOCX, Excel và các nguồn dữ liệu khác. Nhân viên phải tìm kiếm thủ công để lấy thông tin.

DocuMind cho phép người dùng tải tài liệu lên, hệ thống tự động xử lý, lập chỉ mục và sử dụng LLM để trả lời câu hỏi dựa trên nội dung tài liệu.


# Chạy dự án
1. Cấu hình DB trong .env (đảm bảo PostgreSQL đã có database và user khớp với DATABASE_URL).

2. Tạo và chạy migration để tạo bảng (users, documents)

```py
uv run alembic -c alembic/alembic.ini revision --autogenerate -m "init"
uv run alembic -c alembic/alembic.ini upgrade head
```

3. Khởi chạy API server

```py
uv run uvicorn app.main:app --reload
```

```
http://127.0.0.1:8000/health
http://127.0.0.1:8000/ready
http://127.0.0.1:8000/docs
```

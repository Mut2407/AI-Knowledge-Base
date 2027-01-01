# Execution Report — Module 1: Document Management (Live Local)

- **Thời điểm chạy (UTC):** `2027-01-01T11:29:37.217216+00:00`
- **Target server:** `http://127.0.0.1:8000`
- **Cấu hình áp dụng:** `MAX_FILE_SIZE_MB=20`, `MAX_FILES_PER_UPLOAD=5`, `STORAGE_LOCAL_DIR=C:\Users\KYVY\AI-Knowledge-Base\data\uploads`
- **Kết quả tổng:** **PASS (30/30 cases)**
- **Phạm vi:** Kiểm thử runtime trực tiếp trên FastAPI + PostgreSQL + ổ đĩa cục bộ (bổ sung cho `pytest` ở CI/Module 6).

| Nhóm Checklist | Kiểm thử | Mong đợi | Thực tế | Latency (ms) | Trạng thái |
| --- | --- | --- | --- | ---: | --- |
| Preflight | GET /health | 200 ok | 200 ok | 110.9 | PASS |
| Preflight | GET /ready | 200 ready | 200 ready | 277.2 | PASS |
| Auth/Isolation | GET /documents không token | 401 | 401 | 21.6 | PASS |
| Auth/Isolation | Register user 1 | 201 (không lộ hashed_password) | 201, has_pw=False | 131.7 | PASS |
| Auth/Isolation | Login user 1 | 200 có access_token | 200, has_token=True | 87.0 | PASS |
| Auth/Isolation | Register user 2 | 201 (không lộ hashed_password) | 201, has_pw=False | 109.7 | PASS |
| Auth/Isolation | Login user 2 | 200 có access_token | 200, has_token=True | 108.3 | PASS |
| Execute 1: Upload 4 định dạng | Upload PDF (sample_c7fee5f9.pdf) | 201, PDF, uploaded, hash khớp, ẩn storage_key | 201, type=PDF, status=uploaded | 35.3 | PASS |
| Execute 1: Upload 4 định dạng | Upload DOCX (sample_c7fee5f9.docx) | 201, DOCX, uploaded, hash khớp, ẩn storage_key | 201, type=DOCX, status=uploaded | 32.7 | PASS |
| Execute 1: Upload 4 định dạng | Upload TXT (sample_c7fee5f9.txt) | 201, TXT, uploaded, hash khớp, ẩn storage_key | 201, type=TXT, status=uploaded | 11.9 | PASS |
| Execute 1: Upload 4 định dạng | Upload MD (sample_c7fee5f9.md) | 201, MD, uploaded, hash khớp, ẩn storage_key | 201, type=MD, status=uploaded | 14.1 | PASS |
| Execute 2: File lỗi/giới hạn | Trùng nội dung PDF | 409 | 409 | 8.4 | PASS |
| Execute 2: File lỗi/giới hạn | Chặn .xlsx (ngoài phạm vi v1) | 415 | 415 | 6.8 | PASS |
| Execute 2: File lỗi/giới hạn | Giả PDF (sai magic bytes) | 415 | 415 | 7.7 | PASS |
| Execute 2: File lỗi/giới hạn | Giả DOCX (thiếu word/document.xml) | 415 | 415 | 7.9 | PASS |
| Execute 2: File lỗi/giới hạn | TXT sai UTF-8 / binary | 415 | 415 | 6.8 | PASS |
| Execute 2: File lỗi/giới hạn | TXT rỗng 0 byte | 400 | 400 | 7.4 | PASS |
| Execute 2: File lỗi/giới hạn | MD chỉ khoảng trắng | 400 | 400 | 31.8 | PASS |
| Execute 2: File lỗi/giới hạn | Vượt dung lượng (21 MB) | 413 | 413 | 109.8 | PASS |
| Execute 2: File lỗi/giới hạn | Batch 6 file (vượt ngưỡng 5) | 400 | 400 | 10.4 | PASS |
| Execute 2: File lỗi/giới hạn | Batch hỗn hợp (1 TXT + 1 XLSX) | 207 (succeeded=1, failed=1) | 207 (succeeded=1, failed=1) | 29.4 | PASS |
| Execute 4: Metadata | PATCH title/description/tags (khử trùng hoa-thường) | 200, tags=['Q1', 'Finance'] | 200, tags=['Q1', 'Finance'] | 15.6 | PASS |
| Execute 4: Metadata | PATCH xóa description=null (giữ nguyên title) | 200, desc=None, title=BaoCao_c7fee5f9 | 200, desc=None, title=BaoCao_c7fee5f9 | 9.3 | PASS |
| Execute 4: Metadata | GET danh sách lọc theo file_type, status, q | 200, total=1 khớp txt_id | 200, total=1 | 28.3 | PASS |
| Auth/Isolation | User 2 GET detail | 404 | 404 | 21.3 | PASS |
| Auth/Isolation | User 2 GET download | 404 | 404 | 32.8 | PASS |
| Auth/Isolation | User 2 PATCH metadata | 404 | 404 | 7.7 | PASS |
| Auth/Isolation | User 2 DELETE | 404 | 404 | 21.1 | PASS |
| Execute 3: Download & Delete | GET download PDF khớp nội dung & header an toàn | 200, attachment, nosniff, khớp bytes | 200, nosniff=True, bytes_match=True, cd_ok=True | 53.0 | PASS |
| Execute 3: Download & Delete | DELETE PDF + xác nhận 404 DB + xóa file ổ đĩa | 204, after=404, existed_before=True, exists_after=False | 204, after=404, existed_before=True, exists_after=False | 7.8 | PASS |

## Dọn user kiểm thử (nếu muốn giữ bảng `users` sạch)
Các bản ghi `documents` và tệp vật lý đã được script tự xóa trong khối `finally`.
Hai user smoke test chưa tự xóa do chưa có API `DELETE /api/v1/auth/me`:

```sql
DELETE FROM users WHERE email IN ('smoke_c7fee5f9_u1@example.com', 'smoke_c7fee5f9_u2@example.com');
```

# Hướng dẫn Thiết lập Môi trường & Công nghệ — DocuMind

**Tên dự án:** DocuMind – Hệ thống Cơ sở Tri thức AI (AI Knowledge Base)  
**Loại tài liệu:** Hướng dẫn kỹ thuật (Implementation / Setup Guide)  
**Trạng thái:** Đã chốt chuẩn môi trường  
**Phiên bản:** 1.0  

---

## 1. Mục đích
Tài liệu này khóa chuẩn **công nghệ**, **công cụ quản lý môi trường (`uv`)** và **quy trình thiết lập từng bước** cho dự án DocuMind, đảm bảo môi trường chạy đồng nhất giữa máy cá nhân (Windows/macOS/Linux), Docker và CI/CD (GitHub Actions).

---

## 2. Stack công nghệ & Quyết định kỹ thuật

| Tầng | Công nghệ chốt | Vai trò | Ghi chú |
| --- | --- | --- | --- |
| **Ngôn ngữ** | Python `>= 3.11` | Ngôn ngữ chính | Khai báo trong `pyproject.toml` |
| **Quản lý môi trường & gói** | **`uv`** + `pyproject.toml` + `uv.lock` | Tạo `.venv`, cài gói, khóa phiên bản | Thay thế `venv` + `pip` + `requirements.txt` |
| **Web Framework / API** | FastAPI + Uvicorn | REST API, ASGI Server, tự sinh `/docs` | `uv` quản lý gói; `uvicorn` chạy server |
| **Validation / Settings** | Pydantic v2 + `pydantic-settings` | Schema request/response, đọc `.env` | Validate chặt dữ liệu đầu vào |
| **Database & Vector DB** | PostgreSQL 16 + `pgvector` | Lưu metadata, users, chunks & embeddings | Chạy qua Docker Compose (`pgvector/pgvector:pg16`) |
| **ORM & Migration** | SQLAlchemy 2.0 (sync) + `psycopg` v3 + Alembic | Thao tác DB & quản lý thay đổi schema | Dùng sync để tránh bẫy async với PyMuPDF/`python-docx` |
| **Xác thực** | JWT (`pyjwt`) | Bearer token, cô lập dữ liệu theo `owner_id` | Đưa phần tối thiểu lên trước Module 1 |
| **Xử lý tài liệu (Module 2)** | PyMuPDF, `python-docx` | Đọc PDF, DOCX (cùng TXT, MD UTF-8) | Excel & OCR nâng cao đưa vào backlog v2 |
| **Chất lượng mã & Test** | Ruff + Pytest + HTTPX | Lint/format, Unit Test & Integration Test | Integration test có thể dùng SQLite tạm |
| **Đóng gói & Vận hành** | Docker, Docker Compose, GitHub Actions | Chạy cục bộ, CI/CD | Prometheus + Grafana ở giai đoạn hoàn thiện |

---

## 3. Quy ước vai trò các thư mục `docs/`
Để tránh lẫn lộn giữa **thiết kế**, **cách chạy** và **bằng chứng hoàn thành**:

```text
docs/
├── 01-proposal/        # Quyết định phạm vi, lý do chọn giải pháp (ví dụ: bỏ Excel v1)
├── 02-implementation/  # Tài liệu thiết kế kỹ thuật (DocuMind_Implementation.md, file này)
├── 03-execution/       # Nhật ký thực thi & bằng chứng chạy thật (log pytest, kết quả upload, eval)
├── 04-artifacts/       # Sản phẩm đầu ra bàn giao được (openapi.json, sơ đồ schema, báo cáo tổng hợp)
├── 05-checklists/      # AI_Knowledge_Base_Checklist.md (theo dõi tiến độ [ ] / [x])
└── architecture/       # Sơ đồ kiến trúc tổng quan & luồng dữ liệu
```

* Lưu ý: Không đánh dấu `[x]` các mục **Execute** hoặc **Artifact** trong Checklist nếu chưa có file minh chứng tương ứng trong `docs/03-execution/` hoặc `docs/04-artifacts/`.

---

## 4. Quy trình thiết lập môi trường với `uv`

### Bước 1: Cài đặt `uv`
* **Windows (PowerShell):**
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```
* **macOS / Linux:**
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
* Kiểm tra cài đặt thành công (mở lại terminal nếu cần):
  ```powershell
  uv --version
  ```

### Bước 2: Tạo file biến môi trường `.env`
Từ thư mục gốc `DocuMind/`:
```powershell
Copy-Item .env.example .env
```
Mở `.env` và cập nhật `JWT_SECRET_KEY` bằng chuỗi ngẫu nhiên tối thiểu 16 ký tự (khuyến nghị 32 byte hex). Tuyệt đối không commit file `.env` lên Git.

### Bước 3: Đồng bộ môi trường & sinh `uv.lock`
```powershell
uv sync --extra dev
```
Lệnh này sẽ tự động:
1. Tạo thư mục `.venv/` đúng phiên bản Python `>= 3.11`.
2. Cài toàn bộ dependencies và dev dependencies khai báo trong `pyproject.toml`.
3. Tạo/cập nhật file `uv.lock` để khóa chính xác phiên bản toàn bộ cây thư viện.

* **Cấu hình VS Code:** Nhấn `Ctrl + Shift + P` → `Python: Select Interpreter` → chọn `.venv\Scripts\python.exe` (Windows) hoặc `.venv/bin/python` (macOS/Linux).

### Bước 4: Các lệnh thao tác hằng ngày với `uv`
| Mục đích | Lệnh |
| --- | --- |
| Thêm thư viện chạy app mới | `uv add <ten-goi>` |
| Thêm thư viện dev/test mới | `uv add --dev <ten-goi>` |
| Gỡ thư viện | `uv remove <ten-goi>` |
| Chạy lint (Ruff) | `uv run ruff check app tests` |
| Chạy kiểm thử (Pytest) | `uv run pytest -v` |
| Chạy FastAPI dev server | `uv run uvicorn app.main:app --reload` |
| Chạy migration database | `uv run alembic upgrade head` |

### Bước 5: Quy ước `.gitignore`
Đảm bảo `.gitignore` ở gốc repo chứa tối thiểu:
```text
.venv/
.env
data/uploads/
__pycache__/
.pytest_cache/
.ruff_cache/
```
*(**Bắt buộc commit** `pyproject.toml` và `uv.lock` lên Git để CI/Docker tái lập đúng môi trường.)*

---

## 5. Checklist xác nhận hoàn tất Setup
- [ ] `uv --version` chạy được trên máy.
- [ ] Đã có file `.env` (không bị Git theo dõi).
- [ ] `uv sync --extra dev` hoàn tất, sinh thư mục `.venv/` và file `uv.lock`.
- [ ] VS Code đang trỏ đúng Interpreter trong `.venv/`.
- [ ] Đã commit `pyproject.toml`, `uv.lock` và tài liệu này.
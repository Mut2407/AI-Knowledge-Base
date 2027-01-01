"""Chạy kiểm chứng Execute cho Module 1 trực tiếp trên server local + PostgreSQL thật."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
BASE_URL = "http://127.0.0.1:8000"


@dataclass
class CheckResult:
    group: str
    name: str
    expected: str
    actual: str
    passed: bool
    latency_ms: float


def load_env(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not env_path.is_file():
        return values
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip().strip('"').strip("'")
    return values


def make_docx_bytes(text: str, include_word_xml: bool = True) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "<Types></Types>")
        if include_word_xml:
            zf.writestr("word/document.xml", f"<w:document>{text}</w:document>")
    return buf.getvalue()


def encode_multipart(files: list[tuple[str, str, bytes, str]]) -> tuple[bytes, str]:
    """files: danh sách (field_name, filename, content_bytes, content_type)."""
    boundary = f"----DocuMindBoundary{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for field_name, filename, data, content_type in files:
        safe_name = filename.replace('"', "_")
        header = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{field_name}"; filename="{safe_name}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode("utf-8")
        chunks.append(header)
        chunks.append(data)
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def http_call(
    method: str,
    path: str,
    *,
    base_url: str = BASE_URL,
    token: str | None = None,
    json_body: dict[str, Any] | None = None,
    multipart_files: list[tuple[str, str, bytes, str]] | None = None,
    timeout: float = 30.0,
) -> tuple[int, dict[str, str], bytes, float]:
    url = f"{base_url.rstrip('/')}{path}"
    headers: dict[str, str] = {}
    body: bytes | None = None

    if token:
        headers["Authorization"] = f"Bearer {token}"
    if json_body is not None:
        body = json.dumps(json_body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif multipart_files is not None:
        body, content_type = encode_multipart(multipart_files)
        headers["Content-Type"] = content_type

    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            status = resp.status
    except urllib.error.HTTPError as err:
        raw = err.read()
        resp_headers = {k.lower(): v for k, v in err.headers.items()}
        status = err.code
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return status, resp_headers, raw, elapsed_ms


def parse_json(raw: bytes) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {"_raw": data}
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"_raw_text": raw[:200].decode("utf-8", errors="replace")}


def write_report(
    results: list[CheckResult],
    report_path: Path,
    base_url: str,
    max_mb: int,
    max_files: int,
    smoke_emails: list[str],
    uploads_dir: Path,
) -> None:
    passed_count = sum(1 for r in results if r.passed)
    total_count = len(results)
    now_iso = datetime.now(timezone.utc).isoformat()
    overall = "PASS" if passed_count == total_count else "FAIL"

    lines = [
        "# Execution Report — Module 1: Document Management (Live Local)",
        "",
        f"- **Thời điểm chạy (UTC):** `{now_iso}`",
        f"- **Target server:** `{base_url}`",
        f"- **Cấu hình áp dụng:** `MAX_FILE_SIZE_MB={max_mb}`, `MAX_FILES_PER_UPLOAD={max_files}`, `STORAGE_LOCAL_DIR={uploads_dir}`",
        f"- **Kết quả tổng:** **{overall} ({passed_count}/{total_count} cases)**",
        "- **Phạm vi:** Kiểm thử runtime trực tiếp trên FastAPI + PostgreSQL + ổ đĩa cục bộ (bổ sung cho `pytest` ở CI/Module 6).",
        "",
        "| Nhóm Checklist | Kiểm thử | Mong đợi | Thực tế | Latency (ms) | Trạng thái |",
        "| --- | --- | --- | --- | ---: | --- |",
    ]
    for r in results:
        status_label = "PASS" if r.passed else "FAIL"
        lines.append(
            f"| {r.group} | {r.name} | {r.expected} | {r.actual} | {r.latency_ms:.1f} | {status_label} |"
        )

    email_list_sql = ", ".join(f"'{e}'" for e in smoke_emails)
    lines.extend(
        [
            "",
            "## Dọn user kiểm thử (nếu muốn giữ bảng `users` sạch)",
            "Các bản ghi `documents` và tệp vật lý đã được script tự xóa trong khối `finally`.",
            "Hai user smoke test chưa tự xóa do chưa có API `DELETE /api/v1/auth/me`:",
            "",
            "```sql",
            f"DELETE FROM users WHERE email IN ({email_list_sql});",
            "```",
            "",
        ]
    )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    env = load_env(ROOT_DIR / ".env")
    max_mb = int(env.get("MAX_FILE_SIZE_MB", "20"))
    max_files = int(env.get("MAX_FILES_PER_UPLOAD", "5"))
    raw_uploads = Path(env.get("STORAGE_LOCAL_DIR", "./data/uploads"))
    uploads_dir = raw_uploads if raw_uploads.is_absolute() else (ROOT_DIR / raw_uploads).resolve()
    report_path = ROOT_DIR / "docs" / "03-execution" / "module-1-execute-report.md"

    run_id = uuid.uuid4().hex[:8]
    email_1 = f"smoke_{run_id}_u1@example.com"
    email_2 = f"smoke_{run_id}_u2@example.com"
    password = "SmokeTestPassword123!"

    results: list[CheckResult] = []
    created_docs: list[tuple[str, str, str]] = []

    def record(group: str, name: str, expected: str, actual: str, passed: bool, ms: float) -> None:
        results.append(CheckResult(group, name, expected, actual, passed, ms))
        tag = "PASS" if passed else "FAIL"
        print(f"[{tag}] {group} :: {name} -> {actual} ({ms:.1f} ms)")

    # 0. Preflight /health & /ready
    try:
        st_h, _, raw_h, ms_h = http_call("GET", "/health")
        st_r, _, raw_r, ms_r = http_call("GET", "/ready")
    except urllib.error.URLError as exc:
        print(f"ERROR: Không kết nối được {BASE_URL}: {exc.reason}")
        print("Hãy chạy trước: uv run uvicorn app.main:app --reload")
        return 2

    record(
        "Preflight",
        "GET /health",
        "200 ok",
        f"{st_h} {parse_json(raw_h).get('status')}",
        st_h == 200 and parse_json(raw_h).get("status") == "ok",
        ms_h,
    )
    record(
        "Preflight",
        "GET /ready",
        "200 ready",
        f"{st_r} {parse_json(raw_r).get('status')}",
        st_r == 200 and parse_json(raw_r).get("status") == "ready",
        ms_r,
    )
    if not all(r.passed for r in results):
        write_report(results, report_path, BASE_URL, max_mb, max_files, [email_1, email_2], uploads_dir)
        print("ERROR: Server chưa ready, dừng Execute.")
        return 2

    # 0b. Auth guard (401) & tạo 2 user smoke
    st, _, _, ms = http_call("GET", "/api/v1/documents")
    record("Auth/Isolation", "GET /documents không token", "401", str(st), st == 401, ms)

    tokens: list[str] = []
    user_ids: list[str] = []
    for idx, email in enumerate((email_1, email_2), start=1):
        st_reg, _, raw_reg, ms_reg = http_call(
            "POST", "/api/v1/auth/register", json_body={"email": email, "password": password}
        )
        reg_json = parse_json(raw_reg)
        record(
            "Auth/Isolation",
            f"Register user {idx}",
            "201 (không lộ hashed_password)",
            f"{st_reg}, has_pw={'hashed_password' in reg_json}",
            st_reg == 201 and "hashed_password" not in reg_json and "id" in reg_json,
            ms_reg,
        )
        user_ids.append(str(reg_json.get("id", "")))

        st_log, _, raw_log, ms_log = http_call(
            "POST", "/api/v1/auth/login", json_body={"email": email, "password": password}
        )
        log_json = parse_json(raw_log)
        tok = str(log_json.get("access_token", ""))
        record(
            "Auth/Isolation",
            f"Login user {idx}",
            "200 có access_token",
            f"{st_log}, has_token={bool(tok)}",
            st_log == 200 and bool(tok),
            ms_log,
        )
        tokens.append(tok)

    tok1, tok2 = tokens[0], tokens[1]
    uid1 = user_ids[0]
    if not tok1 or not tok2:
        write_report(results, report_path, BASE_URL, max_mb, max_files, [email_1, email_2], uploads_dir)
        return 1

    try:
        # 1. Execute: Upload đủ 4 định dạng hợp lệ
        pdf_bytes = f"%PDF-1.7\nDocuMind smoke {run_id}\n".encode("utf-8")
        docx_bytes = make_docx_bytes(f"Xin chao DocuMind {run_id}")
        txt_bytes = f"Nội dung tiếng Việt DocuMind {run_id}".encode("utf-8")
        md_bytes = f"# Tài liệu mẫu {run_id}\nChi tiết kiểm thử.".encode("utf-8")

        valid_samples = [
            (f"sample_{run_id}.pdf", pdf_bytes, "application/pdf", "PDF"),
            (
                f"sample_{run_id}.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "DOCX",
            ),
            (f"sample_{run_id}.txt", txt_bytes, "text/plain", "TXT"),
            (f"sample_{run_id}.md", md_bytes, "text/markdown", "MD"),
        ]

        uploaded_ids: dict[str, str] = {}
        for fname, content, mime, expected_type in valid_samples:
            st, _, raw, ms = http_call(
                "POST",
                "/api/v1/documents",
                token=tok1,
                multipart_files=[("file", fname, content, mime)],
            )
            data = parse_json(raw)
            ok = (
                st == 201
                and data.get("file_type") == expected_type
                and data.get("status") == "uploaded"
                and data.get("file_size") == len(content)
                and data.get("content_hash") == hashlib.sha256(content).hexdigest()
                and "storage_key" not in data
            )
            if st == 201 and "id" in data:
                uploaded_ids[expected_type] = str(data["id"])
                created_docs.append((tok1, uid1, str(data["id"])))
            record(
                "Execute 1: Upload 4 định dạng",
                f"Upload {expected_type} ({fname})",
                f"201, {expected_type}, uploaded, hash khớp, ẩn storage_key",
                f"{st}, type={data.get('file_type')}, status={data.get('status')}",
                ok,
                ms,
            )

        # 2. Execute: Kiểm tra file không hợp lệ, trùng, vượt giới hạn & batch
        invalid_cases = [
            ("Trùng nội dung PDF", f"dup_{run_id}.pdf", pdf_bytes, "application/pdf", 409),
            ("Chặn .xlsx (ngoài phạm vi v1)", "sheet.xlsx", b"PK\x03\x04", "application/octet-stream", 415),
            ("Giả PDF (sai magic bytes)", "fake.pdf", b"not-a-pdf", "application/pdf", 415),
            (
                "Giả DOCX (thiếu word/document.xml)",
                "fake.docx",
                make_docx_bytes("x", include_word_xml=False),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                415,
            ),
            ("TXT sai UTF-8 / binary", "bad_utf8.txt", b"\xff\xfe\x00", "text/plain", 415),
            ("TXT rỗng 0 byte", "empty.txt", b"", "text/plain", 400),
            ("MD chỉ khoảng trắng", "blank.md", b"   \n\t  ", "text/markdown", 400),
            (
                f"Vượt dung lượng ({max_mb + 1} MB)",
                "oversized.txt",
                b"a" * (max_mb * 1024 * 1024 + 1),
                "text/plain",
                413,
            ),
        ]
        for label, fname, content, mime, expected_st in invalid_cases:
            st, _, _, ms = http_call(
                "POST",
                "/api/v1/documents",
                token=tok1,
                multipart_files=[("file", fname, content, mime)],
                timeout=60.0,
            )
            record(
                "Execute 2: File lỗi/giới hạn",
                label,
                str(expected_st),
                str(st),
                st == expected_st,
                ms,
            )

        too_many = [
            ("files", f"f{i}_{run_id}.txt", f"data {i} {run_id}".encode("utf-8"), "text/plain")
            for i in range(max_files + 1)
        ]
        st, _, _, ms = http_call("POST", "/api/v1/documents/batch", token=tok1, multipart_files=too_many)
        record(
            "Execute 2: File lỗi/giới hạn",
            f"Batch {max_files + 1} file (vượt ngưỡng {max_files})",
            "400",
            str(st),
            st == 400,
            ms,
        )

        mixed = [
            ("files", f"batch_ok_{run_id}.txt", f"Batch valid {run_id}".encode("utf-8"), "text/plain"),
            ("files", "batch_bad.xlsx", b"PK\x03\x04", "application/octet-stream"),
        ]
        st, _, raw, ms = http_call("POST", "/api/v1/documents/batch", token=tok1, multipart_files=mixed)
        bdata = parse_json(raw)
        for item in bdata.get("results", []):
            doc_obj = item.get("document") if isinstance(item, dict) else None
            if isinstance(doc_obj, dict) and doc_obj.get("id"):
                created_docs.append((tok1, uid1, str(doc_obj["id"])))
        record(
            "Execute 2: File lỗi/giới hạn",
            "Batch hỗn hợp (1 TXT + 1 XLSX)",
            "207 (succeeded=1, failed=1)",
            f"{st} (succeeded={bdata.get('succeeded')}, failed={bdata.get('failed')})",
            st == 207 and bdata.get("succeeded") == 1 and bdata.get("failed") == 1,
            ms,
        )

        # 3. Execute: Metadata (PATCH, GET detail, filter)
        txt_id = uploaded_ids.get("TXT", "")
        unique_title = f"BaoCao_{run_id}"
        if txt_id:
            st, _, raw, ms = http_call(
                "PATCH",
                f"/api/v1/documents/{txt_id}",
                token=tok1,
                json_body={
                    "title": unique_title,
                    "description": "Bản nháp",
                    "tags": ["Q1", "q1", "Finance"],
                },
            )
            pdata = parse_json(raw)
            record(
                "Execute 4: Metadata",
                "PATCH title/description/tags (khử trùng hoa-thường)",
                "200, tags=['Q1', 'Finance']",
                f"{st}, tags={pdata.get('tags')}",
                st == 200 and pdata.get("title") == unique_title and pdata.get("tags") == ["Q1", "Finance"],
                ms,
            )

            st, _, raw, ms = http_call(
                "PATCH",
                f"/api/v1/documents/{txt_id}",
                token=tok1,
                json_body={"description": None},
            )
            cdata = parse_json(raw)
            record(
                "Execute 4: Metadata",
                "PATCH xóa description=null (giữ nguyên title)",
                f"200, desc=None, title={unique_title}",
                f"{st}, desc={cdata.get('description')}, title={cdata.get('title')}",
                st == 200 and cdata.get("description") is None and cdata.get("title") == unique_title,
                ms,
            )

            query = urllib.parse.urlencode({"file_type": "TXT", "status": "uploaded", "q": unique_title})
            st, _, raw, ms = http_call("GET", f"/api/v1/documents?{query}", token=tok1)
            ldata = parse_json(raw)
            items = ldata.get("items", [])
            record(
                "Execute 4: Metadata",
                "GET danh sách lọc theo file_type, status, q",
                "200, total=1 khớp txt_id",
                f"{st}, total={ldata.get('total')}",
                st == 200 and ldata.get("total") == 1 and len(items) == 1 and items[0].get("id") == txt_id,
                ms,
            )

        # 4. Cô lập quyền truy cập chéo user (404)
        pdf_id = uploaded_ids.get("PDF", "")
        if pdf_id:
            for label, method, path, body in [
                ("User 2 GET detail", "GET", f"/api/v1/documents/{pdf_id}", None),
                ("User 2 GET download", "GET", f"/api/v1/documents/{pdf_id}/download", None),
                ("User 2 PATCH metadata", "PATCH", f"/api/v1/documents/{pdf_id}", {"title": "Hack"}),
                ("User 2 DELETE", "DELETE", f"/api/v1/documents/{pdf_id}", None),
            ]:
                st, _, _, ms = http_call(method, path, token=tok2, json_body=body)
                record("Auth/Isolation", label, "404", str(st), st == 404, ms)

            # 5. Execute: Download & Delete (kiểm tra byte-for-byte + header + file vật lý)
            st, hdrs, raw, ms = http_call("GET", f"/api/v1/documents/{pdf_id}/download", token=tok1)
            cd = hdrs.get("content-disposition", "")
            nosniff = hdrs.get("x-content-type-options", "").lower() == "nosniff"
            record(
                "Execute 3: Download & Delete",
                "GET download PDF khớp nội dung & header an toàn",
                "200, attachment, nosniff, khớp bytes",
                f"{st}, nosniff={nosniff}, bytes_match={raw == pdf_bytes}, cd_ok={cd.startswith('attachment;')}",
                st == 200 and nosniff and cd.startswith("attachment;") and raw == pdf_bytes,
                ms,
            )

            expected_disk_file = uploads_dir / uid1 / f"{pdf_id}.pdf"
            existed_before = expected_disk_file.is_file()
            st, _, _, ms = http_call("DELETE", f"/api/v1/documents/{pdf_id}", token=tok1)
            st_after, _, _, _ = http_call("GET", f"/api/v1/documents/{pdf_id}", token=tok1)
            exists_after = expected_disk_file.exists()
            disk_ok = existed_before and not exists_after
            record(
                "Execute 3: Download & Delete",
                "DELETE PDF + xác nhận 404 DB + xóa file ổ đĩa",
                "204, after=404, existed_before=True, exists_after=False",
                f"{st}, after={st_after}, existed_before={existed_before}, exists_after={exists_after}",
                st == 204 and st_after == 404 and disk_ok,
                ms,
            )
            created_docs = [item for item in created_docs if item[2] != pdf_id]
    finally:
        for owner_tok, _owner_uid, doc_id in list(created_docs):
            try:
                http_call("DELETE", f"/api/v1/documents/{doc_id}", token=owner_tok)
            except Exception as exc:
                print(f"[WARN] Không xóa được doc {doc_id}: {exc}")

    write_report(results, report_path, BASE_URL, max_mb, max_files, [email_1, email_2], uploads_dir)
    passed_count = sum(1 for r in results if r.passed)
    print(f"\nHoàn tất: {passed_count}/{len(results)} PASS. Report: {report_path}")
    return 0 if passed_count == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
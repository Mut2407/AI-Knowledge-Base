# Checklist 6 Module Chính -- AI Knowledge Base (DocuMind)

## Tổng quan

**Mục tiêu dự án:** Xây dựng hệ thống AI Knowledge Base cho phép người
dùng tải tài liệu lên, xử lý nội dung, lập chỉ mục vector, tìm kiếm
thông tin và đặt câu hỏi thông qua RAG (Retrieval-Augmented Generation).

**Quy ước thuật ngữ:**

-   **Proposal:** Đề xuất và xác định giải pháp, phạm vi hoặc công nghệ.
-   **Implementation:** Hiện thực hóa giải pháp bằng thiết kế và code.
-   **Execute:** Thực thi chương trình, pipeline, kiểm thử hoặc triển
    khai.
-   **Artifact:** Sản phẩm đầu ra có thể bàn giao, lưu trữ hoặc sử dụng
    lại.

------------------------------------------------------------------------

## Module 1 -- Document Management

**Mục tiêu:** Quản lý tài liệu đầu vào của hệ thống.

### Proposal

-   [x] Xác định các định dạng tài liệu hỗ trợ: PDF, DOCX, TXT, MD.
-   [x] Xác định giới hạn dung lượng và số lượng file upload.
-   [x] Thiết kế cấu trúc metadata cho tài liệu.
-   [x] Xác định vòng đời và trạng thái tài liệu.

### Implementation

-   [x] Xây dựng API upload tài liệu.
-   [x] Xây dựng API download và xem thông tin tài liệu.
-   [x] Xây dựng API delete tài liệu.
-   [x] Xây dựng chức năng quản lý metadata.
-   [x] Xây dựng cơ chế kiểm tra định dạng và dung lượng file.
-   [x] Lưu thông tin tài liệu vào database.

### Execute

-   [x] Chạy API upload với từng định dạng tài liệu.
-   [x] Kiểm tra trường hợp file không hợp lệ hoặc vượt giới hạn.
-   [x] Kiểm tra chức năng download và delete.
-   [x] Kiểm tra metadata được lưu chính xác.

### Artifact

-   [x] Document Management API.
-   [x] Database Schema cho tài liệu.
-   [x] API Documentation.
-   [x] Test Report cho Document Management.

------------------------------------------------------------------------

## Module 2 -- Document Processing & Ingestion

**Mục tiêu:** Trích xuất, làm sạch và chia nội dung tài liệu thành các
đoạn phù hợp để xử lý tiếp.

### Proposal

-   [ ] Thiết kế quy trình Document Ingestion Pipeline.
-   [ ] Lựa chọn thư viện đọc PDF, DOCX, TXT và MD.
-   [ ] Xác định chiến lược Text Cleaning.
-   [ ] Xác định chiến lược Chunking.
-   [ ] Xác định cách xử lý tài liệu lỗi, trùng lặp hoặc không đọc được.

### Implementation

-   [ ] Xây dựng PDF Parser.
-   [ ] Xây dựng DOCX Parser.
-   [ ] Xây dựng TXT và Markdown Parser.
-   [ ] Xây dựng chức năng chuẩn hóa và làm sạch văn bản.
-   [ ] Xây dựng Chunking Strategy.
-   [ ] Lưu nội dung đã trích xuất và các chunks.
-   [ ] Xây dựng xử lý lỗi và logging cho ingestion pipeline.

### Execute

-   [ ] Chạy ingestion pipeline với nhiều định dạng tài liệu.
-   [ ] Kiểm tra nội dung trích xuất so với tài liệu gốc.
-   [ ] Kiểm tra số lượng và kích thước chunks.
-   [ ] Kiểm tra tài liệu rỗng, lỗi hoặc trùng lặp.
-   [ ] Đo thời gian xử lý tài liệu.

### Artifact

-   [ ] Document Processing Pipeline.
-   [ ] Parsed Text.
-   [ ] Chunk Dataset.
-   [ ] Processing Logs.
-   [ ] Test Report cho Document Processing.

------------------------------------------------------------------------

## Module 3 -- Embedding & Vector Database

**Mục tiêu:** Chuyển các đoạn văn bản thành vector embeddings và lưu trữ
để phục vụ tìm kiếm ngữ nghĩa.

### Proposal

-   [ ] Lựa chọn Embedding Model.
-   [ ] Xác định kích thước vector và cách quản lý phiên bản model.
-   [ ] Lựa chọn Vector Database: PostgreSQL + pgvector.
-   [ ] Thiết kế schema lưu chunks, embeddings và metadata.
-   [ ] Xác định chiến lược cập nhật hoặc xóa embeddings khi tài liệu
    thay đổi.

### Implementation

-   [ ] Tích hợp Embedding Model.
-   [ ] Xây dựng chức năng tạo embeddings từ document chunks.
-   [ ] Tích hợp PostgreSQL và pgvector.
-   [ ] Xây dựng chức năng lưu embeddings và metadata.
-   [ ] Xây dựng chức năng tìm kiếm vector cơ bản.
-   [ ] Xử lý lỗi khi tạo hoặc lưu embeddings.
-   [ ] Xây dựng cơ chế tái lập chỉ mục khi cần thiết.

### Execute

-   [ ] Chạy embedding pipeline trên tập document chunks.
-   [ ] Kiểm tra vector được tạo đúng kích thước.
-   [ ] Kiểm tra dữ liệu embeddings được lưu vào database.
-   [ ] Thử truy vấn vector similarity.
-   [ ] Kiểm tra cập nhật và xóa embeddings.

### Artifact

-   [ ] Embedding Pipeline.
-   [ ] Vector Database Schema.
-   [ ] Indexed Documents.
-   [ ] Embedding Execution Logs.
-   [ ] Test Report cho Embedding & Vector Database.

------------------------------------------------------------------------

## Module 4 -- Retrieval & Search Engine

**Mục tiêu:** Tìm ra các đoạn tài liệu liên quan nhất với câu hỏi của
người dùng.

### Proposal

-   [ ] Xác định chiến lược tìm kiếm: Semantic Search, Keyword Search
    hoặc Hybrid Search.
-   [ ] Xác định thuật toán và metric đánh giá độ tương đồng.
-   [ ] Xác định số lượng kết quả Top-K.
-   [ ] Đánh giá nhu cầu sử dụng Reranking.
-   [ ] Xây dựng bộ câu hỏi và tài liệu mẫu để đánh giá retrieval.

### Implementation

-   [ ] Xây dựng Semantic Search.
-   [ ] Xây dựng Keyword Search nếu cần.
-   [ ] Xây dựng Hybrid Search.
-   [ ] Tích hợp Reranking Model nếu cần.
-   [ ] Xây dựng API truy vấn tìm kiếm.
-   [ ] Trả về nội dung chunks cùng metadata và nguồn tài liệu.
-   [ ] Xây dựng cơ chế lọc kết quả theo quyền truy cập tài liệu.

### Execute

-   [ ] Chạy thử nghiệm với bộ câu hỏi mẫu.
-   [ ] Kiểm tra mức độ liên quan của Top-K results.
-   [ ] So sánh Semantic Search và Hybrid Search.
-   [ ] Đánh giá Retrieval bằng Recall@K, MRR hoặc NDCG.
-   [ ] Đo thời gian phản hồi của Search API.

### Artifact

-   [ ] Retrieval Engine.
-   [ ] Search API.
-   [ ] Retrieval Evaluation Dataset.
-   [ ] Retrieval Evaluation Report.
-   [ ] Search Execution Logs.

------------------------------------------------------------------------

## Module 5 -- RAG & AI Chatbot

**Mục tiêu:** Kết hợp kết quả truy xuất với Large Language Model (LLM)
để trả lời câu hỏi dựa trên tài liệu.

### Proposal

-   [ ] Thiết kế RAG Architecture.
-   [ ] Lựa chọn LLM Provider: Gemini API hoặc OpenAI API.
-   [ ] Xác định Prompt Strategy.
-   [ ] Xác định cách đưa context vào LLM.
-   [ ] Xác định định dạng câu trả lời và cách trích dẫn nguồn.
-   [ ] Xác định yêu cầu về streaming và giới hạn token.

### Implementation

-   [ ] Tích hợp LLM API.
-   [ ] Xây dựng Prompt Template.
-   [ ] Xây dựng RAG Pipeline: Query → Retrieval → Context → LLM →
    Response.
-   [ ] Xây dựng API chat.
-   [ ] Hiển thị Citation/Source cho câu trả lời.
-   [ ] Hỗ trợ Streaming Response.
-   [ ] Xử lý trường hợp không tìm thấy context phù hợp.
-   [ ] Xây dựng quản lý lịch sử hội thoại nếu cần.

### Execute

-   [ ] Chạy thử nghiệm hỏi đáp trên bộ tài liệu mẫu.
-   [ ] Kiểm tra câu trả lời có bám sát context hay không.
-   [ ] Kiểm tra Citation có trỏ đúng tài liệu và đoạn nội dung hay
    không.
-   [ ] Kiểm tra trường hợp câu hỏi ngoài phạm vi tài liệu.
-   [ ] Đánh giá chất lượng câu trả lời và độ trung thực (Faithfulness).
-   [ ] Đo latency và chi phí trung bình mỗi truy vấn.

### Artifact

-   [ ] RAG Pipeline.
-   [ ] AI Chat API.
-   [ ] Chatbot Interface.
-   [ ] Prompt Templates.
-   [ ] RAG Evaluation Report.
-   [ ] Chat Execution Logs.

------------------------------------------------------------------------

## Module 6 -- Security, Evaluation & DevOps

**Mục tiêu:** Bảo vệ dữ liệu, đánh giá chất lượng và triển khai hệ thống
có khả năng vận hành, giám sát.

### Proposal

-   [ ] Xác định yêu cầu Authentication và Authorization.
-   [ ] Xác định vai trò người dùng và quyền truy cập.
-   [ ] Xác định tiêu chí đánh giá chất lượng RAG.
-   [ ] Xác định yêu cầu hiệu năng và khả năng mở rộng.
-   [ ] Thiết kế quy trình CI/CD và môi trường triển khai.
-   [ ] Xác định các chỉ số cần giám sát.

### Implementation

-   [ ] Xây dựng JWT Authentication.
-   [ ] Xây dựng Role-Based Access Control (RBAC).
-   [ ] Đảm bảo người dùng chỉ truy cập tài liệu được cấp quyền.
-   [ ] Viết Unit Test và Integration Test.
-   [ ] Dockerize ứng dụng.
-   [ ] Xây dựng CI/CD bằng GitHub Actions.
-   [ ] Tích hợp Prometheus để thu thập metrics.
-   [ ] Tích hợp Grafana để trực quan hóa metrics.
-   [ ] Quản lý secrets và biến môi trường an toàn.
-   [ ] Xây dựng logging và health check.

### Execute

-   [ ] Chạy Unit Test và Integration Test.
-   [ ] Chạy CI/CD pipeline.
-   [ ] Build Docker Image.
-   [ ] Triển khai ứng dụng lên môi trường mục tiêu.
-   [ ] Kiểm tra Authentication và Authorization.
-   [ ] Kiểm tra monitoring, logging và health check.
-   [ ] Kiểm tra hiệu năng và độ ổn định sau triển khai.

### Artifact

-   [ ] Docker Image.
-   [ ] Test Report.
-   [ ] CI/CD Pipeline Configuration.
-   [ ] Deployment Configuration.
-   [ ] Prometheus/Grafana Dashboard.
-   [ ] Monitoring and Logging Documentation.
-   [ ] Deployment Guide.

------------------------------------------------------------------------

## Definition of Done -- Tiêu chí hoàn thành dự án

-   [ ] Người dùng có thể upload và quản lý tài liệu.
-   [ ] Hệ thống trích xuất và chia nhỏ nội dung tài liệu chính xác.
-   [ ] Embeddings được tạo và lưu trữ trong vector database.
-   [ ] Người dùng có thể tìm kiếm nội dung liên quan.
-   [ ] Chatbot có thể trả lời dựa trên tài liệu đã cung cấp.
-   [ ] Câu trả lời có trích dẫn nguồn phù hợp.
-   [ ] Có Authentication và kiểm soát quyền truy cập tài liệu.
-   [ ] Có Unit Test và Integration Test.
-   [ ] Ứng dụng được đóng gói bằng Docker.
-   [ ] CI/CD pipeline hoạt động.
-   [ ] Có logging và monitoring cơ bản.
-   [ ] Có README, Architecture Documentation và Deployment Guide.

------------------------------------------------------------------------

## Ghi chú

-   Không bắt buộc mọi module phải có đủ bốn nhóm Proposal,
    Implementation, Execute và Artifact ở cùng mức độ chi tiết.
-   **Proposal** tập trung vào quyết định và thiết kế trước khi thực
    hiện.
-   **Implementation** tập trung vào việc xây dựng giải pháp.
-   **Execute** tập trung vào việc chạy và kiểm chứng giải pháp.
-   **Artifact** là đầu ra có thể lưu trữ, bàn giao hoặc sử dụng lại.
-   Ưu tiên hoàn thành luồng RAG cốt lõi trước: Document Management →
    Processing → Embedding → Retrieval → RAG Chatbot. Sau đó hoàn thiện
    Security, Evaluation và DevOps.

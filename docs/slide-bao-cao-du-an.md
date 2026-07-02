# Slide báo cáo dự án EXAM AGENT

## Slide 1 - Tiêu đề

**EXAM AGENT**

Trợ lý học tập AI theo mô hình closed-loop RAG, chỉ trả lời dựa trên tài liệu người dùng cung cấp.

**Nội dung trình bày:** cấu trúc project, frontend/backend, model, tools, knowledge base, ADK, Google Console và hướng publish web riêng.

**Note ảnh demo:** chụp màn hình dashboard tổng quan của ứng dụng.

---

## Slide 2 - Bài toán và mục tiêu

- Người học có nhiều tài liệu PDF, DOCX, PPTX, TXT nhưng khó ôn tập nhanh.
- Cần hỏi đáp nội dung tài liệu và tạo đề ôn tập có nguồn rõ ràng.
- Không muốn AI trả lời lan man từ Internet hoặc tự bịa kiến thức.
- EXAM AGENT giới hạn câu trả lời trong tài liệu upload và luôn kèm citation.

**Thông điệp chính:** AI chỉ hữu ích trong học tập nếu câu trả lời có căn cứ từ tài liệu gốc.

---

## Slide 3 - Kiến trúc tổng quan

```text
React/Vite Frontend
        |
        v
FastAPI Backend
        |
        v
ADK Agent Runner
        |
        +--> Local Knowledge Base
        +--> ADK Function Tools
        +--> Gemini model khi online
```

- Frontend hiển thị UI và gọi API.
- Backend xử lý upload, retrieval, chat, exam và security.
- ADK điều phối agent/model trong online mode.
- Knowledge base là nguồn sự thật duy nhất.

**Note ảnh demo:** chụp sơ đồ kiến trúc tự vẽ hoặc chụp slide này sau khi dựng thành PPT.

---

## Slide 4 - Công nghệ sử dụng

**Frontend**

- React 19
- Vite 6
- TypeScript
- Tailwind CSS v4
- lucide-react icons

**Backend**

- Python
- FastAPI
- Pydantic v2
- Uvicorn
- pytest/httpx TestClient

**AI/Cloud**

- Google ADK
- Gemini model
- Google Cloud Storage tuỳ chọn
- Vertex AI/RAG Engine/Vector Search cho giai đoạn production

---

## Slide 5 - Cấu trúc frontend

- `src/pages/Dashboard.tsx`: màn hình chính, ghép các panel.
- `src/lib/api.ts`: wrapper `fetch` gọi backend.
- `src/hooks/useDocuments.ts`: upload/list/delete tài liệu.
- `src/hooks/useChat.ts`: gửi câu hỏi và lưu lịch sử chat.
- `src/components/UploadPanel.tsx`: upload file.
- `src/components/ChatPanel.tsx`: hỏi đáp.
- `src/components/ExamGenerator.tsx`: tạo đề ôn tập.
- `src/components/SourceViewer.tsx`: xem nguồn citation.

**Note ảnh demo:** chụp phần upload, danh sách tài liệu, chat, exam generator và source viewer.

---

## Slide 6 - Cấu trúc backend

- `main.py`: tạo FastAPI app, CORS, router, error handler.
- `config.py`: đọc `.env`, chọn agent mode và model.
- `security.py`: user scope, CORS validation, error sanitization.
- `api/`: các endpoint health, documents, chat, exams.
- `schemas/`: Pydantic request/response contracts.
- `services/`: storage, ingestion, metadata, retrieval, exam formatting.
- `agent/`: ADK root agent, prompts, runner và tools.

**Thông điệp chính:** backend được chia layer để dễ thay local storage/retrieval bằng Google managed services sau này.

---

## Slide 7 - Model sử dụng

- Model mặc định: `gemini-2.5-pro`.
- Cấu hình bằng biến môi trường `GEMINI_MODEL`.
- Temperature mặc định: `0.1` để câu trả lời ổn định.
- `AGENT_MODE=online`: dùng ADK/Gemini nếu có Google config.
- `AGENT_MODE=offline`: không gọi Google, chỉ trả lời từ local knowledge base.
- `AGENT_MODE=auto`: tự chọn online nếu có config, nếu không thì offline.

**Note ảnh demo:** chụp `/api/health` để thấy `geminiModel`, `agentMode`, `activeAgentMode`.

---

## Slide 8 - Tools của ADK agent

Agent chỉ được gọi các function tools sau:

- `query_knowledge_base`: tìm chunk trong tài liệu upload.
- `generate_exam_from_sources`: tạo đề từ nguồn được retrieve.
- `list_documents`: liệt kê tài liệu của user.
- `get_document_sources`: lấy source chunk để hiển thị citation.
- `delete_document`: xoá mềm tài liệu và chunk liên quan.

Không có web search tool.

**Thông điệp chính:** agent không được tự đi Internet, không được bịa citation.

---

## Slide 9 - Knowledge base

- File gốc được lưu ở `LOCAL_DATA_DIR/uploads` hoặc GCS khi production.
- Metadata document lưu các thông tin: document id, file name, file type, page count, status, source URI, user id.
- Nội dung tài liệu được tách thành page và chunk.
- Chunk lưu page number, text, source URI, user id và ingest status.
- Retrieval local dùng token overlap scoring để tìm chunk phù hợp.

**Note ảnh demo:** chụp thư mục `.local_data` hoặc chụp document list sau khi upload.

---

## Slide 10 - Luồng upload và ingestion

```text
User upload file
  -> Frontend FormData
  -> POST /api/documents/upload
  -> StorageService validate và lưu file
  -> IngestionService trích text theo page
  -> chunk_pages()
  -> RetrievalService index chunks
  -> MetadataService lưu JSON
  -> Frontend refresh danh sách tài liệu
```

**Kết quả:** tài liệu chuyển sang trạng thái `ready`, sẵn sàng cho chat và tạo đề.

**Note ảnh demo:** chụp trước/sau upload một file mẫu.

---

## Slide 11 - Luồng chat hỏi đáp

```text
User đặt câu hỏi
  -> POST /api/chat
  -> Runner kiểm tra lời chào/no documents
  -> Online: ADK/Gemini + tools
  -> Offline: local retrieval
  -> Trả answer + citations
```

- Lời chào được trả lời nhanh, không retrieval.
- Câu hỏi học thuật phải dùng tài liệu.
- Không có tài liệu thì yêu cầu upload trước.
- Không tìm thấy kiến thức thì trả đúng refusal message.

**Note ảnh demo:** chụp một câu hỏi có citation và một câu hỏi ngoài tài liệu.

---

## Slide 12 - Luồng tạo đề ôn tập

- Frontend gửi topic, số câu MCQ, số câu essay và danh sách document được chọn.
- Backend retrieve nguồn phù hợp.
- `ExamService` tạo Section A, Section B, Section C.
- Mỗi câu hỏi và đáp án đều có citation.
- Nếu tài liệu không đủ nội dung, backend trả `insufficientMaterial: true`.

**Note ảnh demo:** chụp màn hình đề được tạo, nút Copy/MD và citation trong đề.

---

## Slide 13 - ADK được dùng như thế nào

- `backend/app/agent/exam_agent.py` build `root_agent`.
- `backend/app/agent/agent.py` export `root_agent` theo convention ADK.
- System instruction nằm ở `prompts.py`.
- Tools nằm ở `tools.py`.
- `runner.py` là cầu nối giữa FastAPI và ADK runtime.
- Có thể chạy local bằng `adk run app/agent` hoặc `adk web --port 8001`.

**Thông điệp chính:** FastAPI phục vụ sản phẩm, ADK điều phối AI.

**Note ảnh demo:** nếu chạy được ADK CLI, chụp terminal `adk run` hoặc giao diện `adk web`.

---

## Slide 14 - Google Console và production

Cần chuẩn bị trên Google Cloud:

- Google Cloud project.
- Enable Vertex AI API, Cloud Storage API và API Agent Platform liên quan.
- GCS bucket để lưu file gốc.
- Service account có quyền truy cập GCS và Vertex AI.
- Biến môi trường production: project, region, model, bucket, CORS, `AGENT_MODE=online`.
- Managed retrieval: Vertex AI RAG Engine, Vector Search hoặc Agent Platform retrieval.

**Note ảnh demo:** chụp Google Cloud project, API đã enable, Cloud Run service, GCS bucket và biến môi trường.

---

## Slide 15 - Đóng gói và publish web riêng

**Frontend**

- `npm run build`
- Deploy `frontend/dist` lên Firebase Hosting, Vercel hoặc static Cloud Run.
- Set domain chính: `https://your-domain.com`.

**Backend**

- Deploy FastAPI lên Cloud Run.
- Set backend URL: `https://api.your-domain.com`.
- Set `ALLOWED_ORIGINS=https://your-domain.com`.
- Frontend set `VITE_API_BASE_URL=https://api.your-domain.com`.

**Note ảnh demo:** chụp trang web sau deploy và health check production.

---

## Slide 16 - Kết quả debug và kiểm thử

Lỗi backend đã sửa:

- Request `/api/chat` trong test gửi `userId` body nhưng backend local ghi đè thành `local-user`.
- Nếu `local-user` đã có tài liệu, backend trả nhánh retrieval/refusal sai với kỳ vọng "upload documents first".
- Đã thêm resolver user id cho local/test; header vẫn ưu tiên khi có `X-User-Id`.

Kiểm thử:

- Backend: 17 test passed.
- Frontend: `npm run build` passed.

**Note ảnh demo:** chụp terminal pytest và frontend build.

---

## Slide 17 - Kết luận

- Project đã có cấu trúc frontend/backend rõ ràng.
- Backend có API contract, service boundary và ADK runner.
- Knowledge base hiện chạy local, có đường nâng cấp lên Google managed retrieval.
- Frontend đã có workflow upload, chat, citation và tạo đề.
- Bước tiếp theo để production: auth thật, database, managed retrieval, Cloud Run, hosting frontend và domain riêng.

**Thông điệp chốt:** EXAM AGENT là nền tảng tốt để demo ADK-first RAG app, sau đó mở rộng lên Google Cloud production.

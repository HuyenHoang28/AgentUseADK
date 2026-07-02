# Báo cáo cấu trúc dự án EXAM AGENT

## 1. Mục tiêu của dự án

EXAM AGENT là một ứng dụng trợ lý học tập dùng AI, nhưng không trả lời tự do từ Internet hoặc từ kiến thức nền không kiểm soát. Người dùng tải tài liệu học tập lên hệ thống, sau đó có thể hỏi đáp nội dung trong tài liệu, xem nguồn trích dẫn, và tạo đề ôn tập gồm câu trắc nghiệm, câu tự luận và đáp án chi tiết.

Điểm quan trọng nhất của dự án là mô hình closed-loop RAG. "Closed-loop" nghĩa là vòng kiến thức bị giới hạn trong tài liệu người dùng cung cấp. "RAG" là Retrieval-Augmented Generation: trước khi AI trả lời, backend tìm các đoạn tài liệu liên quan, đưa các đoạn đó cho agent/model, rồi yêu cầu câu trả lời phải bám vào nguồn tìm được. Nếu tài liệu không chứa kiến thức cần hỏi, hệ thống trả đúng thông điệp: `Kiến thức này không có trong tài liệu bạn cung cấp`.

Project được thiết kế theo hướng ADK-first. Điều này nghĩa là Google ADK agent là lớp điều phối AI trong chế độ online, còn FastAPI là lớp API sản phẩm để frontend gọi vào. Khi chưa cấu hình Google/Gemini, hệ thống vẫn chạy được ở chế độ offline bằng local knowledge base.

## 2. Giải thích nhanh cho người mới

Frontend là phần người dùng nhìn thấy và thao tác trên trình duyệt. Trong project này frontend là ứng dụng React/Vite. Nó hiển thị màn hình upload, danh sách tài liệu, khung chat, công cụ tạo đề và khung xem citation. Frontend không tự đọc PDF, không gọi Gemini trực tiếp, và không lưu knowledge base. Nó chỉ gọi API backend.

Backend là phần server chạy phía sau. Trong project này backend là FastAPI Python. Backend nhận file upload, kiểm tra file, tách nội dung thành chunk, lưu metadata, tìm kiếm chunk liên quan, gọi ADK/Gemini khi cần, và trả JSON response về cho frontend.

API là hợp đồng giao tiếp giữa frontend và backend. Ví dụ frontend gọi `POST /api/chat` để gửi câu hỏi, backend trả về `answer`, `citations`, `usedRetrieval` và `routedThroughAdk`. Frontend không cần biết chi tiết backend tách file như thế nào; nó chỉ cần biết đường dẫn API và định dạng response.

Knowledge base là kho kiến thức của ứng dụng. Ở local, knowledge base nằm trong `backend/.local_data`: file gốc nằm trong `uploads`, metadata tài liệu nằm trong JSON, chunk nội dung nằm trong JSON. Về production, phần này nên được thay bằng database, Cloud Storage và một backend retrieval quản lý bởi Google như Vertex AI RAG Engine hoặc Vector Search.

ADK là Agent Development Kit của Google. Trong project này ADK giúp định nghĩa root agent, model Gemini, system instruction và danh sách function tools mà agent được phép gọi. Agent không có web search tool, nên không thể lấy thông tin ngoài tài liệu upload.

## 3. Cấu trúc thư mục project

```text
AgentUseADK/
  README.md
  prompt.txt
  docs/
    architecture.md
    api.md
    deployment.md
    setup.md
    test-checklist.md
    bao-cao-cau-truc-du-an.md
    slide-bao-cao-du-an.md
  backend/
    .env
    .env.example
    requirements.txt
    pytest.ini
    scripts/
      export_openapi.py
    app/
      main.py
      config.py
      security.py
      api/
        health.py
        documents.py
        chat.py
        exams.py
      agent/
        agent.py
        exam_agent.py
        prompts.py
        runner.py
        tools.py
      schemas/
        common.py
        document.py
        chat.py
        exam.py
      services/
        storage_service.py
        ingestion_service.py
        metadata_service.py
        retrieval_service.py
        exam_service.py
        factory.py
      tests/
        test_health.py
        test_chat_contract.py
        test_security_contract.py
  frontend/
    package.json
    vite.config.ts
    index.html
    src/
      main.tsx
      App.tsx
      pages/Dashboard.tsx
      lib/api.ts
      hooks/useDocuments.ts
      hooks/useChat.ts
      components/
        UploadPanel.tsx
        DocumentList.tsx
        ChatPanel.tsx
        ExamGenerator.tsx
        SourceViewer.tsx
        ui/
      types/
        chat.ts
        document.ts
        exam.ts
```

`README.md` là tài liệu tổng quan nhanh: mục tiêu, tech stack, cách chạy local, ADK agent và deployment. `docs/` chứa tài liệu thiết kế theo từng chủ đề. Báo cáo này là bản tổng hợp chi tiết hơn cho người mới.

`backend/` là server Python. `app/main.py` tạo FastAPI app, cài CORS, security headers, exception handlers và include các router. `app/config.py` đọc biến môi trường từ `.env`, quyết định chế độ agent, model Gemini, đường dẫn local data và CORS. `app/security.py` xử lý user scope, validate `X-User-Id`, CORS và thông điệp lỗi public.

`backend/app/api/` chứa các API endpoint. `health.py` trả trạng thái backend. `documents.py` xử lý upload, list và delete tài liệu. `chat.py` xử lý câu hỏi chat. `exams.py` tạo đề ôn tập.

`backend/app/agent/` là lớp ADK. `exam_agent.py` tạo `root_agent` theo convention của ADK. `prompts.py` chứa system instruction và refusal message. `tools.py` chứa function tools mà agent được gọi. `runner.py` là lớp trung gian để FastAPI gọi agent, đồng thời có fallback offline.

`backend/app/services/` là các lớp nghiệp vụ và hạ tầng. `storage_service.py` kiểm tra file và lưu file. `ingestion_service.py` đọc text theo page và cắt chunk. `metadata_service.py` lưu metadata local bằng JSON. `retrieval_service.py` tìm chunk liên quan. `exam_service.py` biến chunk thành đề thi có citation. `factory.py` tạo singleton service bằng `lru_cache`.

`backend/app/schemas/` là các Pydantic model dùng để validate request/response. Tất cả model kế thừa `CamelModel` để Python dùng snake_case, còn JSON trả cho frontend dùng camelCase.

`frontend/` là ứng dụng React. `src/lib/api.ts` là wrapper gọi backend. `src/hooks/` quản lý state gọi API. `src/components/` là UI theo từng chức năng. `src/pages/Dashboard.tsx` ghép tất cả component thành màn hình chính.

## 4. Khi chạy dự án thì hệ thống hoạt động như thế nào

### 4.1 Chạy backend local

Lệnh thường dùng:

```powershell
cd backend
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Khi FastAPI start, Python import `app.main`, gọi `create_app()`, đọc settings từ `.env`, validate CORS, tạo app, gắn middleware và include router. Backend mở cổng mặc định `http://127.0.0.1:8000`. Trang OpenAPI nằm ở `http://localhost:8000/docs`, health check nằm ở `GET /api/health`.

Nếu `ENVIRONMENT=local`, backend cho phép các origin loopback như `localhost:5173` và `127.0.0.1:5173`. Nếu không có `X-User-Id`, local dùng user mặc định `local-user`. Riêng chat/exam có thể nhận `userId` trong body khi local/test để tránh dùng nhầm dữ liệu của `local-user`; nếu có header thì header vẫn ưu tiên.

### 4.2 Chạy frontend local

Lệnh thường dùng:

```powershell
cd frontend
npm install
npm run dev
```

Vite mở frontend ở `http://localhost:5173`. Trong local, `VITE_API_BASE_URL` nên để rỗng. Khi đó `vite.config.ts` proxy mọi request bắt đầu bằng `/api` sang `http://127.0.0.1:8000`. Vì vậy frontend có thể gọi `/api/chat` mà không cần hard-code URL backend.

### 4.3 Luồng upload tài liệu

Người dùng kéo thả file vào `UploadPanel` hoặc bấm Upload. Frontend tạo `FormData`, gắn file vào field `file`, rồi gọi `POST /api/documents/upload`. Backend nhận `UploadFile`, `StorageService` kiểm tra extension, content type, kích thước, file signature và file rỗng. Nếu hợp lệ, file được lưu vào `backend/.local_data/uploads` hoặc upload lên GCS nếu có `GCS_BUCKET_NAME`.

Sau đó `IngestionService` tạo document metadata ở trạng thái `processing`, đọc text từ file, tách text theo page, cắt thành chunk, rồi gọi `RetrievalService.index_chunks()`. `MetadataService` lưu danh sách document và chunk vào JSON. Khi xong, document chuyển sang `ready`, frontend refresh danh sách tài liệu và hiển thị status.

### 4.4 Luồng chat hỏi đáp

Người dùng nhập câu hỏi trong `ChatPanel`. `useChat` gọi `sendChat()` trong `frontend/src/lib/api.ts`, request đi tới `POST /api/chat` với body gồm `message`, `documentIds` và các giá trị mặc định.

Backend `chat.py` tạo request có user scope, sau đó gọi `get_agent_runtime().chat()`. Trong `runner.py`, hệ thống xử lý theo thứ tự:

1. Nếu message là lời chào, cảm ơn hoặc tạm biệt đơn giản, trả lời trực tiếp và không retrieval.
2. Nếu user chưa có tài liệu nào, trả lời yêu cầu upload documents first.
3. Nếu cấu hình online hợp lệ, gọi ADK runtime để agent/Gemini xử lý.
4. Nếu không online hoặc được fallback, dùng local retrieval để tìm chunk liên quan.
5. Nếu không tìm thấy chunk phù hợp, trả refusal message đúng contract.
6. Nếu có chunk, tạo answer có citation gồm file name, page number, chunk id, excerpt và score.

### 4.5 Luồng tạo đề ôn tập

Người dùng mở `ExamGenerator`, chọn tài liệu, nhập topic tùy chọn, số câu MCQ và essay. Frontend gọi `POST /api/exams/generate`. Backend gọi `ExamAgentRuntime.generate_exam()`. Nếu online, prompt tạo đề có thể đi qua ADK/Gemini. Payload cuối cùng vẫn được tạo từ `generate_exam_from_sources()` và `ExamService`, đảm bảo mỗi câu hỏi và đáp án đều có citation. Nếu tài liệu không đủ nội dung, response có `insufficientMaterial: true` thay vì bịa câu hỏi.

## 5. Backend được triển khai như thế nào

Backend đi theo kiến trúc layer rõ ràng.

API layer nằm trong `app/api`. Layer này chỉ nhận HTTP request, validate request qua Pydantic, gọi service/runtime và trả response. Nó không trực tiếp xử lý chi tiết đọc file hay tìm kiếm chunk.

Schema layer nằm trong `app/schemas`. Đây là hợp đồng dữ liệu. Ví dụ `ChatRequest` quy định `message` bắt buộc có độ dài 1-8000 ký tự, `top_k` nằm trong 1-20. `ApiResponse[T]` bọc mọi response thành `{ data, message }`. `ErrorResponse` bọc lỗi thành `{ code, message, details, requestId, timestamp }`.

Service layer nằm trong `app/services`. Mỗi service có trách nhiệm riêng: storage, ingestion, metadata, retrieval, exam formatting. Cách chia này giúp sau này thay local JSON bằng database hoặc thay local retrieval bằng Vertex AI mà không cần sửa nhiều API endpoint.

Agent layer nằm trong `app/agent`. `root_agent` là đối tượng ADK. FastAPI không gọi Gemini trực tiếp; nó gọi `runner.py`. Runner quyết định dùng online ADK hay offline local. Cách này giúp ứng dụng vẫn demo được trên laptop khi chưa có Google API key.

Security layer hiện có gồm CORS, user scoping, upload validation, security headers và public error handling. Trong production, backend yêu cầu `X-User-Id`; trong local, nếu thiếu header thì dùng `local-user` để tiện demo.

## 6. Frontend được triển khai như thế nào

Frontend là React single page app. `main.tsx` mount app vào DOM. `App.tsx` hiển thị `Dashboard`. `Dashboard.tsx` là màn hình chính gồm ba cột: upload/documents, chat, exam/sources.

`src/lib/api.ts` là nơi duy nhất đóng gói `fetch`. Nó lấy `VITE_API_BASE_URL`, ghép với API path, tự động set `Content-Type: application/json` nếu body không phải `FormData`, parse response envelope và ném lỗi nếu backend trả status không OK.

`useDocuments.ts` quản lý danh sách tài liệu: load list, upload, delete và refresh. `useChat.ts` quản lý messages, pending state và error khi gửi câu hỏi. Components UI chỉ nhận props và hiển thị, nên dễ đọc hơn.

Các component chính:

- `UploadPanel`: kéo thả/upload file.
- `DocumentList`: hiển thị danh sách document, checkbox chọn document, nút delete.
- `ChatPanel`: hiển thị lịch sử chat và citation badge.
- `ExamGenerator`: chọn tài liệu/topic/số câu, tạo đề, copy/download markdown.
- `SourceViewer`: hiển thị excerpt của citation khi bấm vào citation.

Style dùng Tailwind CSS v4, lucide-react icons và các primitive local trong `components/ui`. Theme hiện tại có phong cách dashboard học tập, card border gọn, màu nền giấy và ribbon knowledge boundary.

## 7. Model, tool, knowledge base và ADK

Model mặc định là `gemini-2.5-pro`, cấu hình bằng `GEMINI_MODEL`. Temperature mặc định là `0.1`, phù hợp với ứng dụng học tập cần tính ổn định, ít sáng tạo ngoài nguồn.

ADK tools hiện có:

- `query_knowledge_base`: tìm chunk trong tài liệu upload.
- `generate_exam_from_sources`: tạo đề từ chunk có nguồn.
- `list_documents`: liệt kê tài liệu của user.
- `get_document_sources`: lấy chunk nguồn để hiện citation.
- `delete_document`: soft-delete document và xoá chunk liên quan.

Không có tool web search. Đây là điểm quan trọng vì project muốn đảm bảo agent không trả lời bằng Internet hoặc kiến thức ngoài tài liệu.

Knowledge base local nằm trong `LOCAL_DATA_DIR`, mặc định là `.local_data`. Metadata document và chunk hiện đang lưu bằng file JSON. Retrieval local hiện dùng overlap token scoring đơn giản: tách token của câu hỏi và chunk, tính điểm theo overlap, sắp xếp giảm dần và trả top K chunk.

`AGENT_MODE` điều khiển cách chạy:

- `auto`: nếu có Google model config thì online, nếu không thì offline.
- `online`: bắt buộc có Google config, nếu thiếu sẽ trả 502 với thông điệp cấu hình.
- `offline`: không gọi Google, chỉ dùng local knowledge base.

## 8. Sau này dùng cho ADK và Google Console như thế nào

Với Google Console, cần tạo hoặc chọn Google Cloud project. Sau đó enable các API liên quan: Vertex AI API, Cloud Storage API và các API của Agent Platform/Gemini Enterprise tuỳ đường triển khai. Nếu dùng Vertex AI, cần chạy `gcloud auth application-default login`, set project và region.

Biến môi trường quan trọng cho online mode:

```env
GOOGLE_CLOUD_PROJECT=your-project
GOOGLE_CLOUD_LOCATION=us-central1
GOOGLE_GENAI_USE_VERTEXAI=true
GEMINI_MODEL=gemini-2.5-pro
AGENT_MODE=online
USE_ADK_RUNTIME=true
GCS_BUCKET_NAME=your-bucket
ALLOWED_ORIGINS=https://your-domain.com
ENVIRONMENT=production
```

Nếu dùng Gemini Developer API thay Vertex AI, đặt `GOOGLE_API_KEY` và `GOOGLE_GENAI_USE_VERTEXAI=false`. Không nên commit API key vào Git.

Với Cloud Storage, file gốc nên lưu vào GCS bucket. Code `StorageService` đã có nhánh upload lên GCS nếu `GCS_BUCKET_NAME` được set. Service account của Cloud Run/Agent runtime cần quyền đọc ghi bucket.

Với managed retrieval, code hiện mới đặt boundary trong `RetrievalService`. Để lên production lớn, cần chọn một backend: Vertex AI RAG Engine corpus, Vertex AI Vector Search, hoặc Agent Platform retrieval. Sau đó hoàn thiện connector trong `RetrievalService` để index/query chunk lên backend đó. API và frontend không cần đổi nhiều nếu giữ nguyên service contract.

Với ADK CLI, agent được export ở `backend/app/agent/agent.py`, biến `root_agent` theo convention. Có thể chạy:

```powershell
cd backend
adk run app/agent
adk web --port 8001
```

Khi deploy với Agent Platform, cần trỏ runtime vào package agent này. Nếu vẫn dùng frontend custom, FastAPI nên tiếp tục làm product API layer, còn ADK là agent orchestration layer bên trong.

## 9. Đóng gói và publish lên web riêng

Phương án đi production dễ hiểu nhất là tách frontend và backend:

1. Backend lên Cloud Run.
2. Frontend lên Firebase Hosting, Vercel hoặc static Cloud Run.
3. Domain riêng trỏ tới frontend.
4. Backend có domain riêng hoặc Cloud Run URL.
5. Frontend set `VITE_API_BASE_URL=https://api.your-domain.com`.
6. Backend set `ALLOWED_ORIGINS=https://your-domain.com`.

Quy trình build frontend:

```powershell
cd frontend
npm install
npm run build
```

Thư mục deploy là `frontend/dist`. Nếu dùng Firebase Hosting, cấu hình public directory là `dist`. Nếu dùng Vercel, set root là `frontend` và build command là `npm run build`.

Quy trình deploy backend lên Cloud Run có thể dùng `gcloud run deploy --source backend`. Project hiện chưa có Dockerfile riêng, nên Cloud Run source deploy sẽ dựa vào buildpack nếu môi trường phù hợp. Nếu muốn ổn định hơn, nên thêm Dockerfile cho backend.

Sau deploy cần kiểm tra:

- `GET /api/health` trả `status=ok`.
- Frontend list documents được.
- Upload file tạo metadata và chunk.
- Chat trả citation.
- Exam generator tạo đề có citation.
- CORS chỉ cho phép domain thật.
- Production error không lộ stack trace/nội dung nhạy cảm.

## 10. Bảo mật, dữ liệu và khả năng mở rộng

User scoping hiện dựa vào `X-User-Id`. Đây là cơ chế demo/contract, chưa phải authentication đầy đủ. Khi lên production, cần thêm login thật sự bằng Firebase Auth, Google Identity Platform, Auth0 hoặc một identity provider khác. Backend nên xác thực token, lấy user id từ token, không tin user id do frontend tự gửi.

Upload security đã có các lớp kiểm tra cơ bản: extension, content type, file signature, size limit và path delete safety. Tuy vậy production nên bổ sung antivirus scan, rate limit, quota theo user và background job cho file lớn.

Local metadata JSON phù hợp demo và test, nhưng production nên dùng database như Firestore, Cloud SQL hoặc PostgreSQL. Khi nhiều user upload đồng thời, JSON file có lock cục bộ không đủ cho multi-instance Cloud Run.

Retrieval local phù hợp demo offline, nhưng với dữ liệu lớn nên dùng embedding/vector search. Lúc đó chunk sẽ được embed, index vào Vector Search/RAG Engine, và query sẽ dựa vào semantic similarity thay vì token overlap đơn giản.

## 11. Lỗi backend vừa sửa

Lỗi test/backend request bị fail nằm ở luồng user scope của `/api/chat`. Test gửi `userId` trong JSON body để giả lập một user chưa có tài liệu, nhưng route cũ luôn ghi đè thành user lấy từ dependency. Ở local, dependency trả `local-user`; nếu `.local_data` đã có tài liệu của `local-user`, backend tưởng user này đã có tài liệu và đi tiếp vào retrieval. Khi retrieval không tìm thấy chunk liên quan, nó trả refusal message thay vì thông báo upload tài liệu trước.

Cách sửa:

- Thêm `LOCAL_DEFAULT_USER_ID` và `resolve_body_user_id()` trong `backend/app/security.py`.
- Trong `backend/app/api/chat.py` và `backend/app/api/exams.py`, nếu local default là `local-user` và request body có `userId`, dùng body userId đã validate.
- Nếu request có `X-User-Id`, header vẫn ưu tiên.

Kết quả kiểm tra:

```text
backend: 17 passed
frontend: npm run build passed
```

## 12. Checklist demo nên chuẩn bị

- Màn hình dashboard lúc mới vào app.
- Upload một file TXT/PDF thành công, document status `ready`.
- Chat hỏi một câu có trong tài liệu và hiển thị citation.
- Bấm citation để hiển thị SourceViewer.
- Hỏi một câu không có trong tài liệu và nhận refusal message đúng contract.
- Tạo đề ôn tập gồm Section A/B/C.
- Mở `http://localhost:8000/docs` để demo OpenAPI.
- Mở `GET /api/health` để demo agent mode và retrieval backend.
- Nếu có Google Console: chụp Cloud Run service, GCS bucket, Vertex AI/API enable và env vars đã cấu hình.

## 13. Assumptions và decision log

Assumptions:

- Đối tượng đọc báo cáo là người mới biết lập trình web, cần giải thích frontend/backend/API từ đầu.
- Project đang ở giai đoạn local demo/prototype, chưa có auth production và chưa có managed retrieval connector hoàn chỉnh.
- Tài liệu cần bằng tiếng Việt, chấp nhận dùng một số thuật ngữ tiếng Anh vì đây là tên công nghệ/framework.
- Slide cần có note vị trí demo hình ảnh để người dùng chụp sau, chưa gọi 2slides API vì chưa có API key và việc gọi API có thể tốn credit.

Decision log:

- Giữ FastAPI làm product API layer vì frontend cần REST contract ổn định và OpenAPI để demo.
- Giữ ADK làm orchestration layer trong online mode vì đây là mục tiêu chính của project.
- Giữ local offline mode để demo trên laptop khi chưa có Google API key.
- Giữ knowledge base trong service boundary để sau này thay local JSON/retrieval bằng Google managed retrieval mà ít ảnh hưởng frontend/API.
- Tạo báo cáo riêng trong `docs/bao-cao-cau-truc-du-an.md` thay vì viết đè lên README, vì README nên ngắn gọn.

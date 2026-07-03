# Script thuyet trinh va demo san pham EXAM AGENT

## Slide 1 - EXAM AGENT

Xin chao thay co va cac ban. Hom nay em trinh bay san pham EXAM AGENT, mot tro ly hoc tap AI duoc thiet ke de tra loi va tao de on tap dua tren tai lieu do chinh nguoi dung upload.

Diem khac biet cua san pham la AI khong tra loi tu Internet hay tu kien thuc nen khong kiem soat. Moi cau tra loi hoc thuat phai duoc lay tu tai lieu nguoi dung cung cap va co citation ro rang.

Trong phan trinh bay, em se di qua bai toan, gia tri san pham, kien truc, sau do demo cac workflow chinh: upload tai lieu, chat hoi dap, citation, tao de on tap, flashcards va adaptive quiz.

**Thao tac demo:** mo dashboard EXAM AGENT o trinh duyet.

---

## Slide 2 - Van de can giai quyet

Van de thuc te la sinh vien thuong co rat nhieu tai lieu hoc tap: file PDF, Word, slide PowerPoint, sach hoac ghi chu. Khi on thi, viec tim lai kien thuc trong tat ca tai lieu nay ton nhieu thoi gian.

Neu dung AI thong thuong, cau tra loi co the nghe hop ly nhung lai khong chac co nam trong tai lieu mon hoc hay khong. Dieu nay rat nguy hiem khi on thi, vi nguoi hoc can cau tra loi dung theo nguon goc tai lieu.

Vi vay, san pham dat muc tieu tao mot vong kien thuc dong: user dua tai lieu vao, he thong chi tra loi trong pham vi do, neu khong co thong tin thi tu choi thay vi bia.

---

## Slide 3 - Gia tri san pham

Voi EXAM AGENT, nguoi dung co the upload tai lieu hoc tap va bien chung thanh mot knowledge base ca nhan.

Sau do nguoi dung co the dat cau hoi ve noi dung trong tai lieu. Cau tra loi tra ve khong chi co text, ma con co citation gom ten file, so trang, chunk id va excerpt de kiem tra lai.

Ngoai hoi dap, san pham con tao practice exam gom cau trac nghiem, cau tu luan va dap an chi tiet. Them vao do, phan Practice Tools ho tro flashcards va adaptive quiz, giup nguoi hoc on lai cac phan con yeu.

**Thao tac demo:** chi tren man hinh cac khu vuc Upload, Documents, Chat Q&A, Exam Generator, Practice Tools va Sources.

---

## Slide 4 - Kien truc tong quan

Kien truc du an di theo huong ADK-first. Frontend React chi la lop giao dien, khong goi Gemini truc tiep. Moi thao tac deu di qua FastAPI backend.

FastAPI dong vai tro product API layer: nhan upload, nhan request chat, nhan request tao de va tra JSON cho frontend. Khi can xu ly AI, backend di qua ADK Agent Runner.

Agent Runner co the chay online bang Google ADK va Gemini khi co config. Neu chua co Google key, app van demo duoc bang offline mode, dung local knowledge base va retrieval don gian.

Services duoc tach rieng de sau nay de nang cap: storage co the doi sang GCS, metadata co the doi sang database, retrieval co the doi sang Vertex AI RAG Engine hoac Vector Search.

---

## Slide 5 - Knowledge boundary va citation

Diem quan trong nhat cua san pham la knowledge boundary. Knowledge base cua user la single source of truth.

Agent khong co web search tool, nen khong the tu lay noi dung Internet. Voi cau hoi hoc thuat, backend bat buoc retrieve tai lieu truoc. Neu retrieve khong co noi dung phu hop, he thong tra dung thong diep: `Kien thuc nay khong co trong tai lieu ban cung cap`.

Citation giup nguoi hoc khong phai tin AI mot cach mu quang. User co the bam citation de xem doan nguon, tu do kiem tra cau tra loi co dung voi tai lieu hay khong.

**Chuyen sang demo:** bay gio em se upload mot tai lieu mau va cho thay he thong tao citation nhu the nao.

---

## Slide 6 - Demo 1: Upload tai lieu

O demo dau tien, em se upload mot file tai lieu hoc tap. Frontend gui file bang FormData toi endpoint `POST /api/documents/upload`.

O backend, `StorageService` kiem tra extension, content type, kich thuoc file va ca file signature. Dieu nay giup tranh truong hop user doi ten file gia, vi du file text nhung dat duoi `.pdf`.

Sau khi file hop le, `IngestionService` doc text, tach theo page hoac slide, roi cat thanh cac chunk. Cac chunk nay duoc luu vao local knowledge base de dung cho retrieval.

Khi xu ly xong, document status chuyen sang `ready`, va frontend refresh lai danh sach tai lieu.

**Thao tac demo:** upload file mau, chi status `ready`, file type va total pages.

---

## Slide 7 - Demo 2: Chat hoi dap co citation

Tiep theo, em dat mot cau hoi nam trong tai lieu vua upload. Frontend goi `POST /api/chat`.

Runner se kiem tra day co phai loi chao don gian hay khong. Neu la cau hoi hoc thuat, runner goi retrieval de tim chunk lien quan trong tai lieu cua user.

Khi co chunk, he thong tao answer va kem danh sach citations. Tren giao dien, citations hien thanh badge. Khi bam vao citation, Source Viewer hien excerpt goc, ten file va so trang.

Day la diem giup san pham phu hop voi hoc tap: cau tra loi khong chi dung, ma con co nguon de doi chieu.

**Thao tac demo:** hoi mot cau co trong tai lieu, bam citation, chi excerpt trong Source Viewer.

---

## Slide 8 - Demo 3: Refusal va no-documents flow

Bay gio em demo truong hop he thong khong co nguon. Neu em hoi mot kien thuc khong nam trong tai lieu, he thong se khong bia cau tra loi.

Thay vao do, response tra ve dung thong diep contract: `Kien thuc nay khong co trong tai lieu ban cung cap`.

Neu user chua upload tai lieu nao ma dat cau hoi hoc thuat, backend se yeu cau upload documents first. Rieng cac tin nhan nhu hello, xin chao, cam on thi he thong co the tra loi lich su ma khong can retrieval.

**Thong diep:** muc tieu cua closed-loop RAG khong phai tra loi tat ca, ma la tra loi dung trong pham vi tai lieu.

---

## Slide 9 - Demo 4: Tao de on tap

Sau khi da co tai lieu, nguoi dung co the tao de on tap. Tren giao dien, em co the chon mot hoac nhieu document, nhap topic tuy chon, chon so cau MCQ va essay.

Frontend goi `POST /api/exams/generate`. Backend retrieve cac chunk phu hop va `ExamService` format thanh ba phan: Section A la cau trac nghiem, Section B la cau tu luan, Section C la dap an chi tiet.

Moi cau hoi va moi dap an deu co citation. Neu tai lieu khong du noi dung de tao so cau yeu cau, he thong tra `insufficientMaterial` thay vi tao them cau hoi khong co nguon.

**Thao tac demo:** tao exam 1-2 MCQ va 1 essay de nhanh, bam citation, thu Copy hoac export Markdown.

---

## Slide 10 - Demo 5: Practice tools

Ngoai de on tap day du, san pham co Practice Tools cho viec hoc nhanh.

Flashcards tao cac the hoi-dap ngan tu chunk trong tai lieu, moi the co citation. User co the reveal cau tra loi khi san sang.

Adaptive quiz tao cau hoi trac nghiem. Sau khi user submit, he thong biet cau nao sai va co the uu tien cac source chunk bi sai trong lan quiz tiep theo. Cach nay bien citation thanh co so cho viec on tap ca nhan hoa.

**Thao tac demo:** tao 2 flashcards, reveal mot the, start adaptive quiz, chon dap an va submit.

---

## Slide 11 - Backend va ADK trong code

Ve phan code, `main.py` tao FastAPI app, gan CORS, routers va security headers.

Thu muc `api` chua cac endpoint health, documents, chat va exams. Thu muc `schemas` chua Pydantic contracts de backend va frontend thong nhat du lieu.

Phan ADK nam trong `backend/app/agent`. `exam_agent.py` build `root_agent`, `prompts.py` chua system instruction, `tools.py` chua function tools, va `runner.py` la cau noi giua FastAPI va ADK runtime.

**Thao tac demo:** mo `/api/health` de cho thay model, agent mode, retrieval backend; hoac mo `/docs` de xem OpenAPI.

---

## Slide 12 - Trang thai hien tai va kiem thu

Hien tai du an da chay duoc local. Neu chua co Google key, offline mode van cho phep upload, retrieve, chat va tao de tu local knowledge base.

Neu co Google config, online mode se dung ADK runtime va Gemini. Model mac dinh la `gemini-2.5-pro`, temperature mac dinh la `0.1`.

Phan test bao phu cac contract quan trong: health check, chat greeting, refusal message, exam generation, export, upload security, CORS va user scoping. Frontend build bang Vite va TypeScript.

---

## Slide 13 - Roadmap len production

De dua san pham len production, can them authentication that thay vi chi dung `X-User-Id`. Co the dung Firebase Auth, Google Identity Platform hoac Auth0.

Local JSON metadata nen duoc thay bang database. Original files nen luu len GCS. Retrieval nen dung Vertex AI RAG Engine, Vector Search hoac retrieval mechanism cua Agent Platform.

Backend co the deploy len Cloud Run, frontend deploy len Firebase Hosting, Vercel hoac static Cloud Run. Sau do cau hinh CORS, domain, monitoring va secret management.

---

## Slide 14 - Ket luan

Tong ket lai, EXAM AGENT giai quyet bai toan on tap tu tai lieu ca nhan bang cach dat ranh gioi kien thuc ro rang.

Gia tri cot loi cua san pham la citation, refusal khi khong co nguon, va workflow hoc tap tu upload den chat, tao de, flashcards va adaptive quiz.

Kien truc hien tai tach ro frontend, backend, ADK agent, tools va services, nen vua de demo local, vua co duong nang cap len Google Cloud production.

Em xin ket thuc phan trinh bay va san sang nhan cau hoi.

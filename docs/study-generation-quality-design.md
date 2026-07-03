# Study Generation Quality Design

## Understanding Summary

- Cải thiện toàn bộ phần học tập: Exam Generator, Adaptive Quiz, Flashcards và cách hiển thị đáp án/source.
- Câu hỏi phải đa dạng, phủ đều nội dung tài liệu, nhưng chỉ tập trung vào kiến thức cốt lõi.
- Không hỏi metadata như citation, file, page, tác giả, ngày tạo, nguồn trích dẫn hoặc "đoạn trích nào đúng".
- Đề ôn tập cần phân tầng độ khó: dễ, trung bình, vận dụng.
- Đáp án cần có cấu trúc học tập: MCQ giải thích vì sao đúng/sai từng option; essay có dàn ý, ý chính, đáp án mẫu và nguồn.
- Ưu tiên online ADK/Gemini để sinh câu hỏi tự nhiên hơn; offline/local chỉ là fallback.
- Thiết kế nhắm tới nhóm nhỏ/lớp học: nhiều user, mỗi user vài chục tài liệu, thời gian generate mục tiêu 10-30 giây.

## Assumptions

- Tài liệu học tập đã được ingest thành chunks như hiện tại.
- Hệ thống được phép gửi nội dung chunk cần thiết lên Gemini/ADK cho mục tiêu demo/học tập.
- Citation vẫn bắt buộc tồn tại cho mọi câu hỏi và đáp án, nhưng citation không được trở thành nội dung câu hỏi.
- Chưa cần queue/background job trong giai đoạn hiện tại; synchronous request 10-30 giây là chấp nhận được.
- Cần giữ API/frontend tương thích nhất có thể bằng cách thêm field mới thay vì phá contract cũ ngay.
- Local fallback cần chạy không lỗi, nhưng không phải nguồn chất lượng chính.

## Decision Log

| Decision | Alternatives Considered | Rationale |
|:---|:---|:---|
| Phạm vi cải thiện gồm exam, adaptive quiz, flashcards và hiển thị đáp án/source. | Chỉ sửa Exam Generator; sửa Exam + Adaptive Quiz. | Các phần học tập đang dùng pattern câu hỏi giống nhau, nên cần xử lý đồng bộ. |
| Chọn hướng Coverage Planner + Gemini Structured Generation. | Prompt-only Gemini; local rule-based generator. | Cần vừa phủ đều nội dung, vừa có câu hỏi tự nhiên và kiểm soát chất lượng. |
| Coverage Planner chỉ chọn nội dung, không tự viết câu hỏi. | Để Gemini tự chọn tất cả; để local tự sinh câu hỏi. | Backend kiểm soát coverage tốt hơn, còn Gemini tập trung diễn đạt câu hỏi/đáp án. |
| Structured output cho MCQ, essay, flashcard và adaptive quiz. | Trả markdown/text thuần. | UI và export cần render đẹp, kiểm thử được, ít phụ thuộc parsing string. |
| Chặn metadata trong wording câu hỏi nhưng vẫn giữ citation trong payload. | Bỏ citation khỏi generated item; cho phép hỏi theo source. | Citation cần cho kiểm chứng, nhưng không phải kiến thức học tập. |
| Giữ synchronous flow trước, chưa thêm queue. | Queue/background jobs ngay. | Mục tiêu nhóm nhỏ/lớp học, 10-30 giây là đủ; queue tăng độ phức tạp chưa cần thiết. |

## Final Design

### 1. Backend Flow

Flow sinh nội dung học tập:

```text
Exam/Quiz/Flashcard request
-> select documents/chunks
-> Coverage Planner
-> Gemini/ADK structured generation
-> validate output
-> attach citations
-> frontend render structured answer
```

Coverage Planner chọn nội dung học tập trước khi gọi Gemini:

- Lấy chunks theo document/topic.
- Loại hoặc giảm trọng số chunk có dấu hiệu metadata: tác giả, mục lục, tài liệu tham khảo, page/citation text.
- Chia nội dung theo document/page/chapter nếu có đủ tín hiệu.
- Chọn coverage items đại diện để không dồn câu hỏi vào chunk đầu.
- Gắn metadata nội bộ cho từng item: `coverageId`, `chunkId`, `difficultyTarget`, `learningObjective`.

Các learning objective đề xuất:

- `definition`
- `concept_understanding`
- `comparison`
- `cause_effect`
- `process_steps`
- `application`

Gemini/ADK nhận payload đã được lọc và yêu cầu sinh JSON có cấu trúc. Prompt phải nêu rõ: không hỏi file/page/citation/tác giả; mỗi câu phải dùng ít nhất một coverage item; citation do backend gắn lại từ chunk gốc.

### 2. Structured Output

MCQ nên có thêm cấu trúc:

```ts
{
  questionId: string;
  difficulty: "easy" | "medium" | "application";
  learningObjective: string;
  question: string;
  options: { A: string; B: string; C: string; D: string };
  correctOption: "A" | "B" | "C" | "D";
  explanation: {
    correct: string;
    incorrect: Partial<Record<"A" | "B" | "C" | "D", string>>;
    keyTakeaway: string;
  };
  citations: Citation[];
}
```

Essay nên có:

```ts
{
  questionId: string;
  difficulty: "medium" | "application";
  learningObjective: string;
  question: string;
  outline: string[];
  keyPoints: string[];
  sampleAnswer: string;
  citations: Citation[];
}
```

Flashcard nên có:

```ts
{
  cardId: string;
  difficulty: "easy" | "medium" | "application";
  front: string;
  back: {
    shortAnswer: string;
    keyPoints: string[];
    memoryHint?: string;
  };
  citations: Citation[];
}
```

Adaptive quiz dùng schema gần giống MCQ và thêm `focusReason`, `sourceWeakness`, `reviewTip`.

Để giảm rủi ro, giữ các field cũ như `question`, `answer`, `markdown`, `citations`, rồi thêm field mới. Frontend dùng field mới nếu có.

### 3. Question Quality Rules

Các rule cần enforce bằng prompt và backend validator:

- Không hỏi metadata: file name, page number, citation, source, author, excerpt, bibliography, reference.
- Mỗi câu hỏi phải kiểm tra một ý học tập rõ ràng: khái niệm, quy trình, so sánh, nguyên nhân-kết quả, ứng dụng.
- Không dùng nguyên văn excerpt dài làm option.
- Distractors phải hợp lý: sai vì nhầm khái niệm, thiếu điều kiện, đảo quan hệ nguyên nhân-kết quả hoặc quá khái quát.
- Coverage không được tập trung hết vào chunk đầu.
- Difficulty distribution:
  - `easy`: nhận biết, định nghĩa, ý chính.
  - `medium`: giải thích, so sánh, liên hệ.
  - `application`: áp dụng tình huống nhỏ, chọn giải pháp, suy luận từ nội dung.
- Essay hỏi trực tiếp nội dung, ví dụ "Phân tích vai trò của...", "So sánh...", "Trình bày quy trình...".
- Flashcards hỏi kiến thức cần nhớ, không hỏi nguồn.

Validator backend nên check:

- `question` không chứa forbidden terms như `citation`, `source`, `page`, `file`, `author`, `excerpt`.
- Options không quá dài và không trùng nguyên văn chunk dài.
- Có đủ phân bố difficulty theo số lượng câu.
- Mỗi câu có citation gắn từ chunk gốc.
- Mỗi coverage item không bị dùng quá nhiều lần.

### 4. Frontend Display

MCQ card:

- Header gồm `questionId`, badge độ khó, badge objective.
- Question text rõ ràng.
- Options hiển thị thành rows.
- Answer section gồm:
  - `Đáp án đúng`
  - `Vì sao đúng`
  - `Vì sao các đáp án khác sai`
  - `Kiến thức cần nhớ`
  - `Nguồn`

Essay card:

- Header gồm `questionId`, difficulty, objective.
- Question.
- `Dàn ý gợi ý`
- `Ý chính cần có`
- `Đáp án mẫu`
- `Nguồn`

Flashcard:

- Mặt trước là câu hỏi ngắn về khái niệm/quy trình/so sánh.
- Mặt sau gồm `Trả lời ngắn`, `Ý cần nhớ`, `Mẹo nhớ` nếu có, và citation.

Adaptive quiz:

- Sau submit, hiển thị correct/incorrect state cho từng option.
- Hiển thị explanation đúng/sai ngay trong card.
- Nếu user sai, hiển thị `reviewTip` và dùng missed chunk cho lần Adapt tiếp theo.

Export Markdown/DOCX/HTML nên dùng cùng cấu trúc học tập để file tải về vẫn hữu ích.

### 5. Reliability, Scale, Maintenance

Performance:

- Giới hạn số coverage items gửi Gemini, ví dụ 8-20 items tùy số câu.
- Rút gọn mỗi coverage item còn phần lõi, không gửi chunk quá dài.
- Topic rỗng thì phủ đều tài liệu; topic có giá trị thì ưu tiên topic nhưng vẫn chống trùng nội dung.
- Request quá lớn nên trả thông báo giảm số câu hoặc giảm tài liệu.

Scale:

- Local JSON phù hợp demo; nhóm nhỏ/lớp học nên sớm thay bằng database nếu dùng thật.
- Gemini call cần timeout và retry nhẹ cho lỗi format.
- Không retry nhiều để tránh tăng latency/quota.

Security/privacy:

- Online mode được phép gửi chunk cần thiết lên Gemini.
- Không gửi toàn bộ tài liệu nếu chỉ cần selected coverage items.
- User scoping tiếp tục bắt buộc để không lẫn tài liệu giữa user.

Reliability:

- Nếu Gemini fail/invalid JSON, retry một lần bằng repair prompt.
- Nếu vẫn fail, fallback local có thông báo chất lượng thấp hơn hoặc trả lỗi rõ tùy `AGENT_MODE`.
- Validator chặn câu hỏi metadata và câu thiếu citation.

Maintenance:

- Tách module:
  - `coverage_planner`
  - `question_quality_validator`
  - `structured_generation`
- Test bằng fixtures chunks để đảm bảo:
  - không hỏi citation/page/file;
  - coverage không dồn vào một chunk;
  - mọi câu có citation;
  - output đủ cấu trúc explanation/outline/key points.

## Implementation Handoff Draft

Khi triển khai, thứ tự hợp lý:

1. Mở rộng schema backend/frontend theo hướng backward-compatible.
2. Thêm Coverage Planner.
3. Thêm prompt structured generation và parser/validator.
4. Gắn vào exam trước.
5. Mở rộng sang flashcards và adaptive quiz.
6. Nâng UI render structured answers.
7. Cập nhật export Markdown/DOCX/HTML.
8. Thêm tests contract và quality rules.

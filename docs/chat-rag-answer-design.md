# Chat RAG Answer Design

## Understanding Summary

- Chatbot answers should be natural Vietnamese by default.
- The app must keep closed-loop RAG: answers come only from uploaded documents.
- The refusal contract stays unchanged: `Kiến thức này không có trong tài liệu bạn cung cấp`.
- Default answers should be concise; detailed answers are used when the question asks for explanation, examples, comparison, or analysis.
- Offline mode must remain demo-ready without Google API keys.
- Online mode should use ADK/Gemini for wording quality, while backend remains the citation authority.

## Assumptions

- Vietnamese is the default answer language for product chat.
- Plain text with clear sections is enough for the current frontend because `ChatPanel` preserves whitespace.
- Retrieval quality improvements are out of scope for this pass unless answer formatting exposes a blocking issue.
- ADK tools remain available for ADK CLI and future workflows, but product chat should retrieve grounding chunks in the backend first.

## Decision Log

- Use a combined Option 1 + Option 3 approach.
- Backend retrieves chunks before composing any academic answer.
- Backend attaches citations from retrieved chunks for both offline and online answers.
- Offline mode uses a deterministic Vietnamese formatter.
- Online mode sends a grounded prompt with retrieved context to ADK/Gemini and uses local formatter as fallback when allowed.
- Do not add a markdown renderer or new retrieval backend in this pass.

## Final Design

The chat path follows this flow:

1. Handle simple greetings without retrieval.
2. Check whether the user has uploaded documents.
3. Retrieve grounding chunks using the current document/user scope.
4. Return the exact refusal message if no chunks match.
5. Build citations from retrieved chunks.
6. If online ADK is available, call ADK with a grounded prompt that includes only the retrieved context.
7. If ADK returns a usable answer, return that answer with backend citations.
8. If ADK is unavailable and fallback is allowed, or if the app is offline, return the deterministic local answer.

Default local answer shape:

```text
Trả lời ngắn:
...

Ý chính:
- ...

Nguồn:
- file, trang
```

Detailed local answer additionally includes a short explanation section when the user asks for detail.

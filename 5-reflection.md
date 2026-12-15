# 5. Reflection — Generative AI

## What AI did well
AI assistance helped me organise the project workflow and produce structured content for the Vocabulary Flashcard Builder. In the application, the Groq-based workflow is designed to generate example sentences, synonyms and antonyms, and quiz-question content in JSON format. AI also helped me think through prompt instructions and how to make responses easier for the application to validate.

## Where AI failed or needed checking
AI-generated content cannot be assumed to be correct. A vocabulary word can have multiple meanings, and an example sentence may use a different meaning from the one in the dataset. The project addresses this risk by comparing the AI-stated meaning with the dataset meaning and retrying once with a stricter prompt when the check fails.

This validation is not perfect. The meaning comparison is based on lexical overlap, so it can incorrectly accept or reject an answer. The test log also makes an important distinction: the 22 recorded passing tests use a fake Groq client. They test application logic and error handling, but do not prove the quality of live model responses. Live Groq tests and the prompt-improvement experiment are still pending.

## What I learned
- A clear prompt should state the exact task, required output structure and constraints.
- Structured JSON is useful, but the application must still parse and validate the response.
- AI output should be checked against a reliable source such as the project's vocabulary dataset.
- Testing with mocked responses is useful for repeatable software tests, but it is different from testing a real AI service.
- Limit the information sent to an AI service. This project sends only the selected word and relevant vocabulary details rather than the complete CSV.
- Known limitations and failed tests should be documented honestly.

## What I will do differently
1. Run live tests with a valid Groq API key using several words, including both meanings of “Bank”.
2. Run the existing v1-versus-v2 prompt experiment and record the actual outputs and human review results.
3. Check a sample of generated synonyms and antonyms against a trusted dictionary.
4. Keep examples of incorrect AI responses as well as successful ones, so failures are visible.
5. Improve the meaning-validation method if testing shows that lexical overlap is not reliable enough.
6. Re-test after each change and report the measured result rather than assuming that a change improved the system.

## Current evidence and limitations
The repository's `test-log.md` records 22 offline tests passing, along with successful syntax compilation and a headless Streamlit health check. The AI responses in those tests are mocked. At the time this reflection was written, live Groq calls, the prompt experiment, dictionary checks for synonyms, and manual browser checks were still listed as pending. I will update this reflection when I have completed those checks.

---
This reflection describes the evidence currently recorded in the project repository. It does not claim that pending tests have been completed.

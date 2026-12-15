# Presentation Slide Outline — AI-Powered Vocabulary Flashcard Builder

## Slide 1 — Title
- AI-Powered Vocabulary Flashcard Builder
- Generative AI Mini Project
- Name: Sanjana N

## Slide 2 — Problem Statement
- Students often memorise word lists without understanding words in context.
- AI-generated examples may use the wrong meaning of a word.
- The project aims to support vocabulary practice with meaning-aware checks.

## Slide 3 — Proposed Solution
- A Streamlit application built with Python and Pandas.
- Groq API provides example sentences, synonyms and antonyms, and quiz-question content.
- Dataset-based validation checks selected AI outputs.

## Slide 4 — Main Features
- Vocabulary library with search and filters.
- Flashcards and learned-status tracking.
- AI Word Assistant.
- Fill-in-the-blank quiz.
- Learning progress dashboard and CSV download.

## Slide 5 — AI Workflow
1. User selects a vocabulary word.
2. Application sends the word, part of speech, dataset meaning and level to the AI service.
3. AI returns structured JSON.
4. Application parses and validates the response.
5. If example meaning validation fails, a stricter prompt is attempted once.
6. Unverified output is labelled rather than silently trusted.

## Slide 6 — Testing and Current Results
- Repository test log records 22 offline tests passing.
- CSV validation, quiz checks, error handling and page rendering are covered.
- AI tests use a fake Groq client.
- Live Groq testing and the prompt experiment remain pending.

## Slide 7 — Responsible AI and Limitations
- Only the selected word and relevant vocabulary fields are sent to the API.
- No personal data is required for the vocabulary workflow.
- Meaning similarity uses a lexical-overlap heuristic and can make mistakes.
- AI-generated content still needs human review.

## Slide 8 — Conclusion and Next Steps
- Demonstrate the app with real inputs.
- Run live Groq tests.
- Complete and record the v1-versus-v2 prompt experiment.
- Verify generated synonyms against a trusted dictionary.

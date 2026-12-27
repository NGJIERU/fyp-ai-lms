# backend/app/services/tutor

The AI tutor.

- `__init__.py`: Exports the tutor services.
- `ai_tutor.py`: Main tutor: calls the language model for explanations, chat, hints, summaries and quizzes; answers from course materials when the model is unavailable.
- `rag_pipeline.py`: Finds relevant course material and builds it into the prompt (RAG).
- `answer_checker.py`: Marks MCQ, short text, Python code and step-by-step answers. Python code runs unsandboxed, so it is off by default.

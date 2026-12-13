# Knowledge

**Why:** answers developers' questions with citations (RAG via Claude) and generates the onboarding guide. Q&A and the Guide share this context by decision.

## Terms
- **Conversation**: a chat thread.
- **Question**: a user's message.
- **Answer**: Claude's reply, built with RAG.
- **Citation**: a link from an answer to a file and its lines.
- **Onboarding Guide**: the generated project overview.

## Events
- **Publishes (internal only):** `QuestionAsked`, `AnswerGenerated`, `AnswerRated`, `OnboardingGuideGenerated`
- **Listens to:** `SourceIndexed` (switch chat to the new Index Version, regenerate the guide)

Full structure: [docs/bc-map.md#knowledge](../../../docs/bc-map.md#knowledge)

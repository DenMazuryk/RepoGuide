# Event flow

Which context listens to which, through events. See [events.md](events.md) for definitions.

```mermaid
flowchart LR
    ID[Identity & Workspace]
    SRC[Sources]
    IDX[Indexing]
    KN[Knowledge<br/>Q&A + Guide]
    GH((GitHub webhook))

    ID -- UserSignedUp --> SRC
    GH -- push --> SRC
    SRC -- RepositoryConnected --> IDX
    SRC -- NotionPageImported --> IDX
    SRC -- CommitsPushed --> IDX
    IDX -- IndexingFailed --> SRC
    IDX -- SourceIndexed --> KN
    KN -- QuestionAsked / AnswerGenerated / AnswerRated --> KN
```

## Reactions

- `SourceIndexed` starts a new `OnboardingGuideGenerated` and switches chat to the new Index Version.
- `IndexingFailed` marks the repository as "needs attention" in the UI.
- `AnswerRated` 👎 can later feed a list of badly answered questions for the guide.

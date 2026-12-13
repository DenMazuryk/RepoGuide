# RepoGuide

An assistant that helps developers get up to speed in a new codebase.

## Problem

New team members spend weeks figuring out how a project is put together.

## Solution

A SaaS for development teams. RepoGuide indexes a GitHub repository and its documentation (README, Notion). It answers questions like "where is payment handled?" or "how do I run the project locally?" with links to specific files and lines. It also generates an onboarding guide for the project.

## Stack

- **Backend:** Python + FastAPI
- **Database:** PostgreSQL + pgvector
- **Frontend:** Next.js
- **Deploy:** Railway or Fly.io

## Features

- Sign in with GitHub OAuth
- Connect a repository and index its code (chunking + embeddings)
- Chat whose answers cite files and lines (RAG via the Claude API)
- Import Notion pages as extra context
- Generate an onboarding guide (project structure, how to run it, key modules)
- Reindex after new commits via a GitHub webhook

## Docs

- [Domain events and bounded contexts](docs/domain/events.md)
- [Event flow](docs/domain/event-flow.md)

# Contributing

Thanks for helping improve MongoDB PDF RAG.

## Development setup

1. Install Python 3.12, MongoDB Atlas access, and Ollama.
2. Create a virtual environment and install `requirements.txt`.
3. Copy `.env.example` to `.env` and configure your own Atlas connection.
4. Pull the local models listed in the README.
5. Keep credentials and private PDFs out of commits.

## Changes

- Preserve the local Ollama workflow and the 768 dimensional embedding/index contract unless a migration is included.
- Keep changes focused and document any configuration or behavior changes.
- Add or update tests for deterministic logic and configuration handling.
- Do not include real credentials, personal PDFs, generated model files, or private data.
- Before opening a pull request, run the available checks and describe what you ran. Do not claim external Atlas/Ollama checks unless they were actually run.

## Pull requests

Include a concise summary, motivation, setup changes, verification commands/results, and any screenshots for UI changes. For behavior changes, explain migration steps.

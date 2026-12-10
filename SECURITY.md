# Security Policy

## Supported versions

Security fixes are accepted for the latest version on the default branch.

## Reporting a vulnerability

Do not open a public issue containing credentials, exploit details, or private documents. Contact the repository owner privately through GitHub's security advisory reporting feature. Include affected files, impact, and reproduction details when safe.

## Handling secrets and data

- Store `MONGODB_URI` only in an untracked local `.env` file.
- Never commit database credentials, API keys, logs containing sensitive data, or private PDFs.
- Restrict Atlas network access and database user permissions to what the project needs.
- This app sends document text to the configured local Ollama service for topic labeling and answering. Review your deployment and model settings before using confidential content.
- Rotate credentials immediately if they are accidentally exposed.

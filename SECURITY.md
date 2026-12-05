# Security Policy

## Supported versions

| Version | Supported |
| ------- | --------- |
| 0.1.x   | Yes       |

## Reporting a vulnerability

Report security vulnerabilities privately through GitHub private vulnerability reporting for this repository:

<https://github.com/gaiyinhuosite/topicbrief/security/advisories/new>

How the feature works is documented by GitHub:

<https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability>

The maintainer needs to enable private vulnerability reporting in the repository settings (Settings, then Advanced Security, then Private vulnerability reporting) before that page accepts reports.

Do not open a public issue for a security report.

This project does not publish a security contact email. Use GitHub private vulnerability reporting only.

## Notes for reports

- Include the topicbrief version, the command you ran, and a config with secrets removed.
- Do not include API keys. `XAI_API_KEY` and `GROK_API_KEY` are environment variables, not topic-file fields.
- Live RSS, arXiv, and the optional Grok plugin are the only paths that should make network calls. The sample topic and the test suite stay offline.

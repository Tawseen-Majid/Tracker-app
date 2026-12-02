# Security policy

## Reporting a vulnerability
Open a private security advisory on this repository, or contact the maintainers directly.
Do not post exploit details in public issues.

## How the pipeline protects the code
| Control | Tool | Fails the pipeline on |
|---|---|---|
| Secret scanning (full history) | Gitleaks | any secret found |
| Static analysis | SonarCloud | a failed quality gate |
| Dependency scan | Snyk, plus Dependabot PRs | a high or critical vulnerability |
| Image scan | Trivy | a high or critical vulnerability |
| Dockerfile lint | Hadolint | any warning or error |

Scanners are never disabled and thresholds are never lowered. Secrets are never committed:
`.env` is git-ignored, CI uses GitHub OIDC to assume AWS roles (no long-lived keys), and runtime
secrets live in SSM Parameter Store (SecureString). Instances have no SSH; use SSM Session Manager.

## Known findings and accepted risks
None at the moment. If a scanner reports something that cannot be fixed yet, list it here with the
finding ID, the reason, who decided it, and the date it must be reviewed again.
# Security policy

## Reporting a vulnerability

Open a private security advisory on this repository, or contact the maintainers directly. Do not post exploit details in public issues.

## How the pipeline protects the code

| Control | Tool | Fails the pipeline on |
|---|---|---|
| Secret scanning (full git history) | Gitleaks | any secret found |
| Static analysis | SonarCloud | a failed quality gate |
| Dependency scan | Snyk (plus Dependabot PRs) | a high or critical vulnerability |
| Image scan | Trivy | a high or critical vulnerability |
| Dockerfile lint | Hadolint | any warning or error |

Every scan is a separate, required status check on `main`, so a failing scan blocks the merge. Scanners are never disabled and thresholds are never lowered. Every image that is pushed to ECR is the same image that passed Trivy.

## Identities, secrets and network

- **No long-lived AWS keys.** CI and deployment assume IAM roles through GitHub OIDC. Three separate least-privilege roles exist: `tracker-ci-role` (push to the two ECR repositories only), `tracker-deploy-role` (SSM parameters under `/tracker/*`, the Auto Scaling group `tracker-asg`, read-only describe calls) and `tracker-instance-role` (pull from ECR, read `/tracker/*` parameters, write logs, SSM agent). The CI and deploy trust policies accept only this repository's `main` branch.
- **Secrets stay out of git.** `.env` is git-ignored. Runtime secrets (`database-url`, `jwt-secret`) are SSM Parameter Store SecureString values. GitHub holds only role ARNs and scanner tokens (`SONAR_TOKEN`, `SNYK_TOKEN`).
- **No SSH.** Instances have no key pair and no open port 22; use SSM Session Manager.
- **Instances accept traffic only from the load balancer** (security group reference). The database accepts connections only from the app security group. Instances and the database have no public IP addresses.
- **IMDSv2 is required** on the instances. `DEV_AUTH` must never be set in Docker or on AWS.
- **Containers** run as non-root users on pinned base images.
- **Dependabot** is enabled for pip, npm, GitHub Actions and Docker, weekly.

## Known findings, decisions and accepted risks

| Item | Decision and reason | Review |
|---|---|---|
| Trivy runs with `ignore-unfixed: true` | Vulnerabilities that have no fixed version yet cannot be remediated; fixable high and critical findings still fail the build. The severity threshold (HIGH, CRITICAL) was not lowered. Base images are pinned and re-evaluated by Dependabot. | Review when a new base image tag is adopted |
| Hadolint ignores in the Dockerfiles (`DL3005`, `DL3008`, `DL3017`) | The runtime images run `apt-get upgrade` or `apk upgrade` on purpose so that OS security patches are applied at build time, which is what Trivy checks. Packages are not pinned individually because the pinned base image already fixes the repository state. | Review with each base image change |
| Fake secret used for the Gitleaks demonstration | A dummy `AKIA...EXAMPLE` value was committed on the throwaway branch `demo/secret-leak` to show Gitleaks blocking pull request #22. The pull request was never merged and the branch was deleted, so the value is not in `main`'s history. | Closed |
| Traffic between the browser and the load balancer is HTTP | HTTPS needs a domain name and an ACM certificate, which this course project does not have. No credentials other than the application's own demo users cross the connection. Add an ACM certificate and a 443 listener with an HTTP redirect to fix. | Before any real use |
| Single NAT gateway | Cost trade-off. An AZ failure would stop outbound access (image pulls, SSM) from the other AZ's private subnet but not inbound user traffic. | Before any real use |
| Single-AZ RDS instance | Cost trade-off; create it with `--multi-az` for a standby in production. | Before any real use |

No unresolved high or critical findings from Snyk, Trivy, SonarCloud or Gitleaks are open at the time of submission. If a scanner reports something that cannot be fixed yet, list it in the table above with the finding ID, the reason, who decided it and the date it must be reviewed again.

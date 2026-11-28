# Security policy

TODO(DevSecOps stage): fill in for the course project.

- Report a vulnerability by opening a private security advisory on this repository, or contact the
  maintainers directly. Do not post exploit details in public issues.
- Never commit secrets. `.env` is git-ignored; use `.env.example` for variable names only.
- Automated checks planned: secret scan, dependency scan, SAST, container image scan (see docs/PIPELINE.md).

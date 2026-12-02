# infra/

The AWS environment is built with the AWS CLI, as the brief allows, and every step is documented so it can be rebuilt exactly:

- **[`docs/AWS_DEPLOYMENT.md`](../docs/AWS_DEPLOYMENT.md)**: VPC, subnets, route tables, security groups, ECR, RDS, IAM and OIDC, launch template, load balancer, Auto Scaling Group, monitoring, first deploy, demonstrations and troubleshooting.
- **[README, Tear everything down](../README.md#tear-everything-down)**: how to remove all of it when grading is finished.
- **[`docs/ARCHITECTURE.md`](../docs/ARCHITECTURE.md)**: the network design and why.

`infra/terraform/` is intentionally empty; the group chose the CLI approach. Generated policy JSON files (`gh-trust.json`, `ci-policy.json`, ...) are created in a scratch folder outside the repository and are not committed. `*.tfstate` is git-ignored.

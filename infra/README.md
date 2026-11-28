# infra/

TODO(AWS stage). Infrastructure as code for the target environment:

- VPC with 2 availability zones (public and private subnets)
- Application Load Balancer, Auto Scaling Group across both AZs
- RDS PostgreSQL (Multi-AZ), ECR repositories, CloudWatch logs and alarms
- Secrets in SSM Parameter Store or Secrets Manager, never in git

Put the code in `infra/terraform/` (or the tool the group picks). `*.tfstate` is git-ignored.

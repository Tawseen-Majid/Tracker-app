#!/usr/bin/env bash
set -euo pipefail
exec > >(tee -a /var/log/tracker-bootstrap.log) 2>&1

PREFIX="/tracker"
COMPOSE_VERSION="v2.29.7"
APP_DIR="/opt/tracker"

# IMDSv2 (the launch template requires tokens).
TOKEN="$(curl -fsS -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 300')"
imds() { curl -fsS -H "X-aws-ec2-metadata-token: ${TOKEN}" "http://169.254.169.254/latest/meta-data/$1"; }
INSTANCE_ID="$(imds instance-id)"
AWS_REGION="$(imds placement/region)"
export AWS_DEFAULT_REGION="${AWS_REGION}"
ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
ECR_REGISTRY="${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

dnf install -y docker amazon-cloudwatch-agent
systemctl enable --now docker
mkdir -p /usr/local/lib/docker/cli-plugins
curl -fsSL "https://github.com/docker/compose/releases/download/${COMPOSE_VERSION}/docker-compose-linux-x86_64" \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
chmod +x /usr/local/lib/docker/cli-plugins/docker-compose

# CloudWatch agent: memory metric per Auto Scaling group (CPU comes from EC2 automatically).
cat > /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json <<'JSON'
{
  "metrics": {
    "namespace": "Tracker",
    "append_dimensions": { "AutoScalingGroupName": "${aws:AutoScalingGroupName}" },
    "metrics_collected": { "mem": { "measurement": ["mem_used_percent"], "metrics_collection_interval": 60 } }
  }
}
JSON
/opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -s \
  -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json

param() { aws ssm get-parameter --name "${PREFIX}/$1" --with-decryption --query Parameter.Value --output text; }

mkdir -p "${APP_DIR}"
umask 077
{
  echo "DATABASE_URL=$(param database-url)"
  echo "JWT_SECRET=$(param jwt-secret)"
  echo "CORS_ORIGINS="
  echo "AUTO_CREATE_TABLES=0"
  echo "DEV_AUTH=0"
  echo "LOG_LEVEL=INFO"
} > "${APP_DIR}/app.env"
{
  echo "ECR_REGISTRY=${ECR_REGISTRY}"
  echo "IMAGE_TAG=$(param image-tag)"
  echo "AWS_REGION=${AWS_REGION}"
  echo "INSTANCE_ID=${INSTANCE_ID}"
} > "${APP_DIR}/compose.env"
param compose-file > "${APP_DIR}/docker-compose.yml"
umask 022

aws ecr get-login-password | docker login --username AWS --password-stdin "${ECR_REGISTRY}"
docker compose --project-directory "${APP_DIR}" --env-file "${APP_DIR}/compose.env" \
  -f "${APP_DIR}/docker-compose.yml" up -d

# Do not return until the backend answers, so a bad image shows up in the boot log.
for _ in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null; then
    echo "tracker is healthy"
    exit 0
  fi
  sleep 5
done
echo "tracker did not become healthy" >&2
exit 1
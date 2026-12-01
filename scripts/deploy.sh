#!/usr/bin/env bash
set -euo pipefail

TAG="${1:?usage: deploy.sh IMAGE_TAG}"
: "${AWS_REGION:?set AWS_REGION}"
: "${ASG_NAME:?set ASG_NAME}"
: "${ALB_URL:?set ALB_URL}"
PREFIX="${SSM_PREFIX:-/tracker}"
CAPACITY="${FIRST_DEPLOY_CAPACITY:-2}"
HERE="$(cd "$(dirname "$0")" && pwd)"
COMPOSE_FILE="${HERE}/../docker-compose.prod.yml"

export AWS_DEFAULT_REGION="${AWS_REGION}"

get_param() { aws ssm get-parameter --name "${PREFIX}/$1" --query Parameter.Value --output text 2>/dev/null || true; }
put_param() { aws ssm put-parameter --name "${PREFIX}/$1" --type String --overwrite --value "$2" >/dev/null; }

image_exists() { # repo tag
  aws ecr describe-images --repository-name "$1" --image-ids "imageTag=$2" >/dev/null 2>&1
}

in_service_count() {
  # shellcheck disable=SC2016  # backticks belong to the JMESPath query, not the shell
  aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names "${ASG_NAME}" \
    --query 'length(AutoScalingGroups[0].Instances[?LifecycleState==`InService`])' --output text
}

wait_for_refresh() { # refresh-id
  local id="$1" status
  for _ in $(seq 1 120); do
    status="$(aws autoscaling describe-instance-refreshes --auto-scaling-group-name "${ASG_NAME}" \
      --instance-refresh-ids "${id}" --query 'InstanceRefreshes[0].Status' --output text)"
    echo "instance refresh ${id}: ${status}"
    case "${status}" in
      Successful) return 0 ;;
      Failed | Cancelled | RollbackSuccessful | RollbackFailed) return 1 ;;
    esac
    sleep 30
  done
  echo "timed out waiting for instance refresh" >&2
  return 1
}

# Point the fleet at ${1} and replace instances in a rolling way.
# Called inside "if", where "set -e" is off, so every step that can fail ends in "|| return 1".
roll_out() {
  local tag="$1" running id
  put_param image-tag "${tag}" || return 1
  running="$(in_service_count)" || return 1
  if [ "${running}" -eq 0 ]; then
    # First deploy (or the group was scaled to zero to save money): bring it up at full size.
    echo "No running instances: scaling the group to ${CAPACITY} (min and desired)"
    aws autoscaling update-auto-scaling-group --auto-scaling-group-name "${ASG_NAME}" \
      --min-size "${CAPACITY}" --desired-capacity "${CAPACITY}" || return 1
    return 0
  fi
  # Launch a new instance before terminating an old one, so capacity never drops below 100%.
  id="$(aws autoscaling start-instance-refresh --auto-scaling-group-name "${ASG_NAME}" \
    --preferences '{"MinHealthyPercentage":100,"MaxHealthyPercentage":200,"InstanceWarmup":180}' \
    --query InstanceRefreshId --output text)" || return 1
  wait_for_refresh "${id}"
}

for repo in tracker-backend tracker-frontend; do
  image_exists "${repo}" "${TAG}" || { echo "${repo}:${TAG} not found in ECR" >&2; exit 1; }
done

PREVIOUS="$(get_param image-tag)"
echo "Deploying ${TAG} (previous: ${PREVIOUS:-none})"
put_param compose-file "$(cat "${COMPOSE_FILE}")"

if roll_out "${TAG}" && "${HERE}/smoke_test.sh" "${ALB_URL}"; then
  put_param previous-image-tag "${PREVIOUS:-none}"
  echo "Deploy of ${TAG} succeeded"
  exit 0
fi

echo "Deploy of ${TAG} FAILED" >&2
if [ -z "${PREVIOUS}" ] || [ "${PREVIOUS}" = "None" ] || [ "${PREVIOUS}" = "none" ]; then
  echo "No previous version to roll back to" >&2
  exit 1
fi
echo "Rolling back to ${PREVIOUS}" >&2
if roll_out "${PREVIOUS}" && "${HERE}/smoke_test.sh" "${ALB_URL}"; then
  echo "Rollback to ${PREVIOUS} succeeded; marking the pipeline as failed" >&2
else
  echo "ROLLBACK ALSO FAILED. Check the ASG activity history and /var/log/tracker-bootstrap.log on an instance." >&2
fi
exit 1
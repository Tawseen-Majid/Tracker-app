#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:?usage: push_images.sh <version> <git-sha>}"
SHA="${2:?usage: push_images.sh <version> <git-sha>}"
: "${ECR_REGISTRY:?set ECR_REGISTRY}"
: "${AWS_REGION:?set AWS_REGION}"

[[ "${VERSION}" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "version must look like v1.2.3" >&2; exit 2; }

tag_exists() { # repo tag
  aws ecr describe-images --region "${AWS_REGION}" --repository-name "$1" \
    --image-ids "imageTag=$2" >/dev/null 2>&1
}

for svc in backend frontend; do
  repo="tracker-${svc}"
  for tag in "${SHA}" "${VERSION}"; do
    if tag_exists "${repo}" "${tag}"; then
      echo "${repo}:${tag} already exists, skipping"
      continue
    fi
    docker tag "tracker-${svc}:ci" "${ECR_REGISTRY}/${repo}:${tag}"
    docker push "${ECR_REGISTRY}/${repo}:${tag}"
  done
done
echo "Pushed ${VERSION} (${SHA}) to ${ECR_REGISTRY}"
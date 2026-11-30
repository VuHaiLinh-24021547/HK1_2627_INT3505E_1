#!/usr/bin/env bash
set -euo pipefail

SHA="${1:-}"
if [ -z "$SHA" ]; then
  echo "Usage: $0 <git-sha>" >&2
  exit 1
fi

# Thay <owner>/<repo> bằng tên repo viết thường trên GitHub (hoặc truyền qua biến môi trường IMAGE_REPO)
IMAGE_REPO="${IMAGE_REPO:-ghcr.io/vuhailinh-24021547/hk1_2627_int3505e_1}"
CONTAINER_NAME="${CONTAINER_NAME:-flask-api}"
PORT="${PORT:-8000}"
HEALTH_URL="http://127.0.0.1:${PORT}/healthz"
NEW_IMAGE="${IMAGE_REPO}:${SHA}"

echo "==> Pulling image: ${NEW_IMAGE}"
docker pull "$NEW_IMAGE"

# Lưu lại image đang chạy trước đó để rollback nếu bản mới lỗi
PREV_IMAGE=""
if docker ps -a --format '{{.Names}}' | grep -qx "$CONTAINER_NAME"; then
  PREV_IMAGE=$(docker inspect --format='{{.Config.Image}}' "$CONTAINER_NAME")
  echo "==> Previous image detected: ${PREV_IMAGE}"
fi

start_container() {
  local img="$1"
  local ver="$2"
  docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
  docker run -d \
    --name "$CONTAINER_NAME" \
    --restart unless-stopped \
    -p "${PORT}:8000" \
    -e "APP_VERSION=${ver}" \
    "$img"
}

check_readiness() {
  for i in $(seq 1 15); do
    if curl -fsS "$HEALTH_URL" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  return 1
}

echo "==> Starting new container with ${NEW_IMAGE}"
start_container "$NEW_IMAGE" "$SHA"

echo "==> Checking readiness at ${HEALTH_URL}"
if check_readiness; then
  echo "==> Deploy succeeded! Service is healthy (${SHA})."
  exit 0
fi

echo "==> Readiness check FAILED for ${NEW_IMAGE}. Logs:" >&2
docker logs "$CONTAINER_NAME" >&2 || true

if [ -n "$PREV_IMAGE" ]; then
  echo "==> Rolling back to previous image: ${PREV_IMAGE}" >&2
  start_container "$PREV_IMAGE" "rollback"
  if check_readiness; then
    echo "==> Rollback succeeded (${PREV_IMAGE} is healthy)." >&2
  else
    echo "==> Rollback ALSO failed!" >&2
  fi
else
  docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
fi

exit 1

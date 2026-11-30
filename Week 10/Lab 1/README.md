# Thực hành 4.1: CI/CD cho Flask API trên VM Ubuntu

## Cấu trúc thư mục

- `app.py`: Flask API cung cấp `GET /healthz` (trả về HTTP 200) và `GET /`.
- `test_app.py`: Unit test bằng `pytest`.
- `requirements.txt`: Bao gồm `flask`, `gunicorn`, `pytest`.
- `Dockerfile`: Multi-stage build với `python:3.12-slim`, chạy non-root (`USER 65532:65532`) và `gunicorn`.
- `.github/workflows/ci.yml`: Pipeline `test` → `publish` (GHCR theo Git SHA) → `deploy` (SSH tới VM).
- `deploy.sh`: Script deploy đặt tại `/opt/api/deploy.sh` trên VM Ubuntu, hỗ trợ kiểm tra readiness (`/healthz`) và tự động rollback khi không đạt.

## 1. Chạy và test cục bộ

```bash
pip install -r requirements.txt
pytest -q
gunicorn -b 0.0.0.0:8000 app:app
```

Kiểm tra endpoint:

```bash
curl -i http://localhost:8000/healthz
```

## 2. Build và chạy thử với Docker

```bash
docker build -t flask-api:local .
docker run -d --name flask-api -p 8000:8000 flask-api:local
curl -i http://localhost:8000/healthz
```

## 3. Cấu hình trên GitHub Repository

> **Lưu ý:** Nếu bạn dùng repo riêng cho bài Lab này, giữ `.github/workflows/ci.yml` ở thư mục gốc của repo. Nếu dùng chung monorepo, cần copy `.github/workflows/ci.yml` ra thư mục gốc và chỉnh `working-directory` / Docker build context tương ứng.

Vào **Settings → Secrets and variables → Actions** và tạo 3 secrets:

- `PROD_HOST`: IP hoặc domain của VM Ubuntu
- `PROD_USER`: User SSH trên VM (có quyền chạy `docker`)
- `SSH_KEY`: Private SSH key để GitHub Actions kết nối vào VM

Vào **Settings → Environments** tạo environment tên `production` (nếu muốn dùng bảo vệ môi trường deploy).

## 4. Cấu hình trên VM Ubuntu

1. Cài đặt Docker và thêm user vào nhóm `docker`:
   ```bash
   sudo usermod -aG docker "$USER"
   ```
2. Đăng nhập GHCR trên VM để có quyền pull image (dùng GitHub PAT có quyền `read:packages`):
   ```bash
   echo "<GHCR_PAT>" | docker login ghcr.io -u <github-username> --password-stdin
   ```
3. Cài đặt script deploy tại `/opt/api/deploy.sh`:
   ```bash
   sudo mkdir -p /opt/api
   sudo cp deploy.sh /opt/api/deploy.sh
   sudo chmod +x /opt/api/deploy.sh
   ```
   Mở `/opt/api/deploy.sh` và thay `ghcr.io/<owner>/<repo>` bằng tên repo GitHub (viết thường) của bạn.

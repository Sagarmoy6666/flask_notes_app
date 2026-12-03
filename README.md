# Notes App — Flask + SQLite + Docker + Jenkins

A simple notes app (web UI + REST API) deployed to EC2 with a Jenkins pipeline.

**Flow:** `git push` → GitHub webhook → Jenkins (on EC2) → test → build Docker image → run container on the same EC2 → health check.

## Tech stack
| Layer | Tech | Why |
|---|---|---|
| Backend | Python Flask | Tiny, readable, easy to teach |
| DB | SQLite (Docker volume) | No separate DB server needed |
| Server | Gunicorn | Production WSGI server |
| Packaging | Docker | Same artifact everywhere |
| CI/CD | Jenkins declarative pipeline | Jenkinsfile lives in the repo |

## Run locally
```bash
pip install -r requirements.txt
python app.py              # http://localhost:5000
pytest -v                  # run tests
# or with Docker
docker build -t notes-app . && docker run -p 5000:5000 notes-app
```

API:
```bash
curl localhost:5000/api/notes
curl -X POST localhost:5000/api/notes -H 'Content-Type: application/json' -d '{"title":"Hi","body":"first note"}'
curl -X DELETE localhost:5000/api/notes/1
```

## One-time EC2 / Jenkins setup

1. **Install Docker on the Jenkins EC2** (Amazon Linux 2023 shown; use apt on Ubuntu):
   ```bash
   sudo apt update
   sudo apt install -y docker.io git
   sudo systemctl enable --now docker
   sudo usermod -aG docker jenkins ##if it is a jenkins master node
   sudo usermod -aG docker ubuntu #if it is a jenkins worker node
   sudo systemctl restart jenkins
   ```
2. **Security group** — inbound: `8080` (Jenkins, ideally your IP only), `5000` (app), `22` (SSH, your IP).
3. **Jenkins plugins** — Git, GitHub, Pipeline (usually installed with suggested plugins).
4. **Push this code to GitHub.**
5. **Create the job** — New Item → *Pipeline* →
   - *Build Triggers*: tick **GitHub hook trigger for GITScm polling**
   - *Pipeline*: **Pipeline script from SCM** → Git → repo URL → branch `*/main` → Script Path `Jenkinsfile`
   - Private repo? Add a credential (GitHub username + Personal Access Token).
6. **GitHub webhook** — Repo → Settings → Webhooks → Add:
   - Payload URL: `http://<EC2-PUBLIC-IP>:8080/github-webhook/` (trailing slash matters)
   - Content type: `application/json`, event: *Just the push event*
7. Click **Build Now** once, then every push deploys automatically.

Open `http://<EC2-PUBLIC-IP>:5000`.

## Troubleshooting
- `permission denied ... docker.sock` → jenkins user not in docker group; run step 1's `usermod` and restart Jenkins.
- Webhook shows red ✗ in GitHub → port 8080 not open to GitHub, or missing trailing `/` in URL.
- Health check fails → check `docker logs notes-app` in the console output.

## Next steps (good extensions for training)
- Push image to **Docker Hub / Amazon ECR** and deploy to a separate app EC2 over SSH.
- Add a **SonarQube** or **Trivy** scan stage.
- Swap SQLite for **RDS PostgreSQL**.
- Move deployment to **ECS / EKS**.

# Dockerized Student Management System (Django + PostgreSQL + Redis)

A beginner-friendly **Student Management System** built for college DevOps and Docker training sessions. Students can clone the repository, build a custom Docker image for Django, run multi-container services with Docker Compose, and observe how **Django**, **PostgreSQL**, and **Redis** communicate over an isolated Docker network.

> **Classroom Note:** This setup uses Django's built-in development server (`runserver`) with `DEBUG=True` for local learning and demonstrations. It is **not** intended for production deployment (use a WSGI/ASGI server such as Gunicorn with `DEBUG=False` in production).

---

## 1. What the Project Does

The application provides a responsive admin dashboard to manage student records:

- **Dashboard (`/`)**: Displays total students, active students, inactive students, and recently registered students.
- **Student Directory (`/students/`)**: Lists all students with search (by full name or Student ID), filtering (by department and status), and pagination (8 students per page with Previous/Next links).
- **Student CRUD**:
  - Add a new student (with automatic sequential ID generation such as `STU-2026-001`).
  - View individual student profile details (`/students/<id>/`).
  - Edit an existing student record (`/students/<id>/edit/`).
  - Delete a student with a confirmation step (`/students/<id>/delete/`).
- **Redis Caching**: Caches the student list and dashboard statistics for 300 seconds (`CACHE_TTL`) and invalidates the cache whenever a student is added, updated, or deleted.
- **System Health Endpoint (`/health/`)**: Verifies live connectivity to both PostgreSQL and Redis and returns JSON status.

---

## 2. Technologies Used

| Layer | Technology | Purpose |
|---|---|---|
| Backend Framework | Python 3.13 + Django 6.1.x | Models, ModelForms, Views, Templates, ORM, Pagination |
| Database | PostgreSQL 16 (`postgres:16-alpine`) + `psycopg` | Persistent relational storage |
| Cache | Redis 7 (`redis:7-alpine`) + `django-redis` | In-memory caching of student list & dashboard stats |
| Containerization | Docker & Docker Compose | Reproducible isolated services & internal networking |
| Frontend | HTML, CSS, JavaScript (Django Templates) | Responsive admin dashboard without extra JS frameworks |

---

## 3. Application Architecture

```text
Browser (http://localhost:8000)
   │
   ▼
[web] Django Container (Python 3.13 + Django 6.1)
   ├──► [redis] Redis 7 Container (redis://redis:6379/1)
   │       ├── Cache HIT  -> Return cached student list immediately
   │       └── Cache MISS -> Query PostgreSQL, store result in Redis (TTL 300s)
   │
   └──► [db] PostgreSQL 16 Container (db:5432)
           └── Stores persistent student data in named volume "postgres_data"
```

---

## 4. Docker Concepts Explained for Beginners

### What is Docker and why is it used here?
Docker packages an application and its exact runtime dependencies into standardized units called **containers**. Instead of every student manually installing Python 3.13, PostgreSQL 16, and Redis 7 differently on Windows, macOS, or Linux ("it works on my machine"), Docker ensures everyone runs the exact same stack.

### What is a Docker Image?
A **Docker image** is a read-only blueprint/template built from instructions in a `Dockerfile` (for example, `python:3.13-slim` + `pip install -r requirements.txt` + our project code). You build an image once and can launch containers from it.

### What is a Docker Container?
A **Docker container** is a live, running instance of a Docker image. Each container has its own isolated filesystem, processes, and environment variables.

### Why are PostgreSQL and Redis separate containers?
Following the single-responsibility container principle:
- Each service can be started, restarted, inspected, or upgraded independently.
- Official images (`postgres:16-alpine` and `redis:7-alpine`) are maintained and hardened by their vendors.
- It mirrors real-world multi-service architectures where the web app, database, and cache run as separate processes.

### How Docker Compose connects the services
`docker-compose.yml` creates a shared bridge network (`sms_network`) and attaches `web`, `db`, and `redis` to it. Inside this network, Docker's built-in DNS lets containers reach each other by **service name**:
- Django connects to PostgreSQL at host `db` (not `localhost`).
- Django connects to Redis at host `redis` (not `localhost`).

`depends_on` with `condition: service_healthy` ensures Django waits until PostgreSQL (`pg_isready`) and Redis (`redis-cli ping`) are both ready before running migrations and starting `runserver`.

---

## 5. Installing Docker Desktop (Windows)

1. Download **Docker Desktop for Windows** from https://www.docker.com/products/docker-desktop/.
2. Run the installer (enable WSL 2 when prompted) and restart your computer if requested.
3. Open **Docker Desktop** from the Start Menu and wait until the bottom status shows **Engine running**.
4. Verify installation in **PowerShell** or **CMD**:
   ```powershell
   docker --version
   docker compose version
   ```

---

## 6. Getting Started Step-by-Step

### Step 1: Clone the GitHub repository
In **PowerShell** or **CMD**:
```powershell
git clone <YOUR_REPOSITORY_URL>
cd "student-management-docker"
```
*(If working inside the `sample project` folder of this workspace, open PowerShell/CMD inside that directory.)*

### Step 2: Configure the `.env` file
Copy `.env.example` to `.env` and edit the placeholder values (`SECRET_KEY` and `POSTGRES_PASSWORD`):

**PowerShell:**
```powershell
Copy-Item .env.example .env
notepad .env
```

**Windows CMD:**
```cmd
copy .env.example .env
notepad .env
```

> **Important:** Keep `POSTGRES_HOST=db` and `REDIS_HOST=redis` when running via Docker Compose. Never commit `.env` to GitHub.

### Step 3: Build the Docker image and start all containers
```powershell
docker compose up --build
```
Or run in the background (detached mode):
```powershell
docker compose up -d --build
```

Because `docker-compose.yml` waits for `db` and `redis` health checks and runs `python manage.py migrate --noinput`, the database tables are created automatically on startup. Once the logs show `Starting development server at http://0.0.0.0:8000/`, open:

- **Application:** http://localhost:8000/
- **Health Check JSON:** http://localhost:8000/health/
- **Django Admin:** http://localhost:8000/admin/

---

## 7. Student Learning Commands (CMD & PowerShell Reference)

### Check Docker versions
```powershell
docker --version
docker compose version
```

### Build or rebuild the image after code/dependency changes
```powershell
docker compose build
```

### Start containers in the background
```powershell
docker compose up -d
```

### Check running containers
```powershell
docker ps
docker compose ps
```

### List downloaded and built Docker images
```powershell
docker images
```

### View container logs
View combined logs from all services:
```powershell
docker compose logs
```
View logs specifically for the Django container (use `-f` to stream live):
```powershell
docker compose logs web
```

### Run Django migrations manually
```powershell
docker compose exec web python manage.py migrate
```

### Create a Django superuser (for `/admin/`)
```powershell
docker compose exec web python manage.py createsuperuser
```

### Open an interactive shell inside the Django container
Enter the running `web` container shell to inspect files or run commands:
```powershell
docker compose exec web sh
```

### Open an interactive Django shell inside the `web` container
```powershell
docker compose exec web python manage.py shell
```

### Enter the PostgreSQL container (`psql`)
```powershell
docker compose exec db psql -U student_admin -d student_db
```
Useful `psql` commands once inside:
- `\dt` — list tables (look for `students_student`)
- `SELECT student_id, full_name, status FROM students_student;` — inspect rows
- `\q` — quit `psql`

### Access Redis CLI inside the `redis` container
```powershell
docker compose exec redis redis-cli
```
Useful `redis-cli` commands once inside (remember Django uses logical DB `1`):
- `PING` — expect `PONG`
- `SELECT 1` — switch to Redis database 1
- `KEYS *` — inspect cached keys (e.g., `student_mgmt:1:student_list`)
- `TTL student_mgmt:1:student_list` — inspect remaining cache lifetime in seconds
- `exit` — exit `redis-cli`

### Stop and restart containers (without removing them)
Pause running containers and start or restart them again:
```powershell
docker compose stop
docker compose start
docker compose restart
```

### Stop and remove containers (keeping PostgreSQL data)
```powershell
docker compose down
```
This stops and removes the `web`, `db`, and `redis` containers and the Docker network, **while keeping the `postgres_data` volume intact**. When you run `docker compose up -d` again, all your student records will still be there.

### Stop and remove containers AND delete persistent database volumes
```powershell
docker compose down -v
```
> **Warning:** The `-v` flag deletes named volumes (including `postgres_data`), which **permanently erases all PostgreSQL student records** stored for this project. Use this only when you intentionally want a clean, empty database.

---

## 8. Common Docker Errors and Solutions

| Error / Symptom | Likely Cause | Solution |
|---|---|---|
| `open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified` | Docker Desktop is not running | Launch Docker Desktop from the Start Menu and wait until it shows **Engine running**. |
| `env file .env not found` | `.env` was not created yet | Run `copy .env.example .env` (CMD) or `Copy-Item .env.example .env` (PowerShell) and set values. |
| `Bind for 0.0.0.0:8000 failed: port is already allocated` | Another app or container is using port `8000` | Run `docker ps` to see what is using `8000` and stop it, or change the host port in `docker-compose.yml` (e.g., `"8001:8000"`). |
| `could not translate host name "db" to address` | Running `manage.py` locally outside Docker while `POSTGRES_HOST=db` | Inside Docker use `docker compose exec web ...`. Outside Docker set `POSTGRES_HOST=localhost` and `REDIS_HOST=localhost` in `.env` (and publish ports). |
| Code changes do not reflect in the container after editing `requirements.txt` or `Dockerfile` | Existing image still uses old dependencies | Rebuild with `docker compose up -d --build`. |
| Database changes / missing tables | Migrations not generated or applied | Run `docker compose exec web python manage.py makemigrations` and `docker compose exec web python manage.py migrate`. |

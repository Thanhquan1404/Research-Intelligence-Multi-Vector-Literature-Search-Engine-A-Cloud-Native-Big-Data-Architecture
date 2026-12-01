# Ubuntu Storage & Vector DB VM Setup Guide (Node B)

This guide explains how to provision a fresh **Ubuntu VM (Node B)** with **Tailscale** as the dedicated storage and vector database node for the 3-node distributed arXiv pipeline:

- **PostgreSQL + `pgvector` (`:5432`)**: Stores paper & section-chunk `VECTOR(768)` embeddings with **HNSW** cosine similarity indexes and GIN full-text search.
- **PgBouncer (`:6432`)**: Transaction-mode connection pooler (`pool_mode = transaction`) supporting concurrent client and worker connections.
- **MinIO S3 Object Storage (`:9000` API, `:9001` Console)**: Stores raw PDFs (`<MINIO_RAW_BUCKET>`) and structured Parquet data (`<MINIO_LAKE_BUCKET>`).
- **UFW Firewall**: Restricts database and object storage ports to the Tailscale mesh (`tailscale0`) and optional local VM bridge subnet.

> **Placeholder Convention**: Replace every `<PLACEHOLDER>` in angle brackets with your own personal values (usernames, passwords, IPs, and bucket/database names).

---

## Architecture Overview

```text
Node A (macOS Orchestrator)                     Node B (Ubuntu VM: <VM_TAILSCALE_IP>)
───────────────────────────                     ───────────────────────────────────────
FastAPI / Worker / PySpark
  ├── S3 API (:9000) ──────── Tailscale ──────▶ MinIO Server (:9000 API, :9001 Console)
  ├── Pooled SQL (:6432) ──── Tailscale ──────▶ PgBouncer (:6432) ──▶ PostgreSQL (:5432)
  └── Health / Disk (:22) ─── Tailscale ──────▶ OpenSSH + PostgreSQL (:5432)
```

---

## Prerequisites

1. An Ubuntu VM (e.g., Ubuntu 24.04 / 26.04 LTS, `arm64` or `amd64`) with:
   - `openssh-server` enabled
   - **Tailscale** installed and authenticated (`tailscale ip -4` returns `<VM_TAILSCALE_IP>`)
2. SSH access from your orchestrator machine (Node A):
   ```bash
   ssh <VM_SSH_USER>@<VM_TAILSCALE_IP>
   ```

---

## Step 1: Pre-Flight & Base Packages

SSH into the Ubuntu VM and check architecture, OS codename, and available disk space:

```bash
uname -m
lsb_release -a
df -h /
free -m
```

Update `apt` and install base tools:

```bash
sudo apt-get update
sudo apt-get install -y curl ca-certificates ufw
```

---

## Step 2: Install & Configure PostgreSQL + `pgvector` (`:5432`)

1. Check the available PostgreSQL + `pgvector` package version for your Ubuntu release (e.g., `16`, `17`, or `18`):

   ```bash
   apt-cache search pgvector
   ```

2. Install PostgreSQL and the matching `pgvector` package (replace `<PG_VERSION>` with the version shown above, e.g. `16` or `18`):

   ```bash
   sudo apt-get install -y postgresql postgresql-<PG_VERSION>-pgvector
   ```

3. Allow PostgreSQL to listen on Tailscale and local interfaces in `/etc/postgresql/<PG_VERSION>/main/postgresql.conf`:

   ```ini
   listen_addresses = '*'
   port = 5432
   max_connections = 100
   ```

4. Allow SCRAM-SHA-256 authentication from localhost, Tailscale CGNAT (`100.64.0.0/10`), and your VM LAN subnet (if applicable) in `/etc/postgresql/<PG_VERSION>/main/pg_hba.conf`:

   ```text
   host    all             all             127.0.0.1/32            scram-sha-256
   host    all             all             100.64.0.0/10           scram-sha-256
   host    all             all             <VM_LAN_SUBNET>         scram-sha-256
   ```

5. Restart PostgreSQL:

   ```bash
   sudo systemctl restart postgresql
   ```

6. Create the database role and database:

   ```bash
   sudo -u postgres psql -c "CREATE ROLE <PGVECTOR_USER> WITH LOGIN SUPERUSER PASSWORD '<PGVECTOR_PASSWORD>';"
   sudo -u postgres psql -c "CREATE DATABASE <PGVECTOR_DB> OWNER <PGVECTOR_USER>;"
   ```

7. Copy `docker/scripts/init_pgvector.sql` from the repository to the VM and initialize the `vector` extension, tables, HNSW indexes (`m = 16, ef_construction = 64`), and GIN full-text index:

   ```bash
   # From Node A (local repo):
   scp docker/scripts/init_pgvector.sql <VM_SSH_USER>@<VM_TAILSCALE_IP>:/tmp/init_pgvector.sql

   # On Node B (Ubuntu VM):
   sudo -u postgres psql -d <PGVECTOR_DB> -f /tmp/init_pgvector.sql
   sudo -u postgres psql -d <PGVECTOR_DB> -c "ALTER TABLE arxiv_paper_embeddings OWNER TO <PGVECTOR_USER>; ALTER TABLE arxiv_paper_chunks OWNER TO <PGVECTOR_USER>;"
   rm -f /tmp/init_pgvector.sql
   ```

---

## Step 3: Install & Configure PgBouncer (`:6432`)

PgBouncer pools client connections in `transaction` mode so concurrent API requests and workers do not exhaust PostgreSQL backend connections.

1. Install PgBouncer:

   ```bash
   sudo apt-get install -y pgbouncer
   ```

2. Configure `/etc/pgbouncer/userlist.txt`:

   > **Note**: When `auth_type = scram-sha-256`, PgBouncer needs the plaintext password in `userlist.txt` (or an `auth_query` setup) to authenticate upstream to PostgreSQL on `127.0.0.1:5432`. Keep file permissions restricted to `640` (`postgres:postgres`).

   ```text
   "<PGVECTOR_USER>" "<PGVECTOR_PASSWORD>"
   ```

   ```bash
   sudo chown postgres:postgres /etc/pgbouncer/userlist.txt
   sudo chmod 640 /etc/pgbouncer/userlist.txt
   ```

3. Configure `/etc/pgbouncer/pgbouncer.ini`:

   ```ini
   [databases]
   <PGVECTOR_DB> = host=127.0.0.1 port=5432 dbname=<PGVECTOR_DB>

   [pgbouncer]
   logfile = /var/log/postgresql/pgbouncer.log
   pidfile = /var/run/postgresql/pgbouncer.pid
   listen_addr = 0.0.0.0
   listen_port = 6432
   unix_socket_dir = /var/run/postgresql

   auth_type = scram-sha-256
   auth_file = /etc/pgbouncer/userlist.txt
   admin_users = <PGVECTOR_USER>
   stats_users = <PGVECTOR_USER>

   pool_mode = transaction
   max_client_conn = 100
   default_pool_size = 15
   reserve_pool_size = 5
   reserve_pool_timeout = 5.0
   max_db_connections = 25

   server_reset_query = DISCARD ALL
   server_check_query = SELECT 1
   server_check_delay = 30
   server_idle_timeout = 600

   ignore_startup_parameters = extra_float_digits,options

   log_connections = 1
   log_disconnections = 1
   log_pooler_errors = 1
   ```

4. Enable and start PgBouncer:

   ```bash
   sudo chown postgres:postgres /etc/pgbouncer/pgbouncer.ini
   sudo chmod 640 /etc/pgbouncer/pgbouncer.ini
   sudo systemctl enable pgbouncer
   sudo systemctl restart pgbouncer
   sudo systemctl is-active pgbouncer
   ```

---

## Step 4: Install & Configure MinIO S3 Object Storage (`:9000` & `:9001`)

> **Important**: Pre-compiled community binaries on `dl.min.io` have been deprecated (HTTP 410). You can obtain the static `minio` binary either by extracting `/usr/local/bin/minio` from the official `alpine/minio:latest-release` Docker image on your host machine (`docker create` + `docker cp`) or by compiling from source (`go install github.com/minio/minio@latest`) on a machine with sufficient `/tmp` and disk space.

1. Place the `minio` binary at `/usr/local/bin/minio` on the VM and make it executable:

   ```bash
   # From Node A (e.g., extracting from alpine/minio:latest-release for linux/arm64 or linux/amd64):
   CID=$(docker create --platform linux/<ARCH> alpine/minio:latest-release)
   docker cp "$CID:/usr/local/bin/minio" /tmp/minio
   docker rm "$CID"
   scp /tmp/minio <VM_SSH_USER>@<VM_TAILSCALE_IP>:/tmp/minio

   # On Node B (Ubuntu VM):
   sudo mv /tmp/minio /usr/local/bin/minio
   sudo chmod +x /usr/local/bin/minio
   ```

2. Create a dedicated system user and data directory:

   ```bash
   sudo useradd -r -s /sbin/nologin minio-user
   sudo mkdir -p /var/lib/minio/data
   sudo chown -R minio-user:minio-user /var/lib/minio
   ```

3. Create `/etc/default/minio`:

   ```bash
   sudo tee /etc/default/minio >/dev/null <<'EOF'
   MINIO_ROOT_USER=<MINIO_USER>
   MINIO_ROOT_PASSWORD=<MINIO_PASSWORD>
   MINIO_VOLUMES="/var/lib/minio/data"
   MINIO_OPTS="--address :9000 --console-address :9001"
   EOF
   sudo chown root:minio-user /etc/default/minio
   sudo chmod 640 /etc/default/minio
   ```

4. Create `/etc/systemd/system/minio.service`:

   ```ini
   [Unit]
   Description=MinIO Object Storage
   Wants=network-online.target
   After=network-online.target
   AssertFileIsExecutable=/usr/local/bin/minio

   [Service]
   WorkingDirectory=/var/lib/minio
   User=minio-user
   Group=minio-user
   ProtectProc=invisible
   EnvironmentFile=-/etc/default/minio
   ExecStartPre=/bin/bash -c "if [ -z \"${MINIO_VOLUMES}\" ]; then echo \"MINIO_VOLUMES not set\"; exit 1; fi"
   ExecStart=/usr/local/bin/minio server $MINIO_OPTS $MINIO_VOLUMES
   Restart=always
   LimitNOFILE=65536
   TasksMax=infinity
   TimeoutStopSec=infinity
   SendSIGKILL=no

   [Install]
   WantedBy=multi-user.target
   ```

5. Enable and start MinIO:

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable minio
   sudo systemctl restart minio
   curl -sf http://127.0.0.1:9000/minio/health/live && echo "MinIO is live"
   ```

6. Provision the two required buckets (`<MINIO_RAW_BUCKET>` e.g. `raw-arxiv-pdfs`, and `<MINIO_LAKE_BUCKET>` e.g. `arxiv-parquet-lake`) from Node A:

   ```bash
   .venv/bin/python -c '
   from minio import Minio
   client = Minio("<VM_TAILSCALE_IP>:9000", access_key="<MINIO_USER>", secret_key="<MINIO_PASSWORD>", secure=False)
   for bucket in ["<MINIO_RAW_BUCKET>", "<MINIO_LAKE_BUCKET>"]:
       if not client.bucket_exists(bucket):
           client.make_bucket(bucket)
   print([b.name for b in client.list_buckets()])
   '
   ```

---

## Step 5: Configure UFW Firewall

Allow SSH and restrict storage/database ports (`5432`, `6432`, `9000`, `9001`) to the Tailscale interface (`tailscale0`) and optional local VM subnet:

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp

for PORT in 5432 6432 9000 9001; do
    sudo ufw allow in on tailscale0 to any port "$PORT" proto tcp
    sudo ufw allow from <VM_LAN_SUBNET> to any port "$PORT" proto tcp
done

sudo ufw --force enable
sudo ufw status verbose
```

---

## Step 6: Update Local `.env` on Node A

In your project root `.env` on Node A, point the distributed profile to your VM:

```dotenv
INFRA_PROFILE=distributed

VM_HOST=<VM_TAILSCALE_IP>
VM_SSH_USER=<VM_SSH_USER>
VM_SSH_PASSWORD=<VM_SSH_PASSWORD>

MINIO_ENABLED=true
MINIO_ENDPOINT=<VM_TAILSCALE_IP>:9000
MINIO_PORT=9000
MINIO_USER=<MINIO_USER>
MINIO_PASSWORD=<MINIO_PASSWORD>
MINIO_SECURE=false
MINIO_RAW_BUCKET=<MINIO_RAW_BUCKET>
MINIO_LAKE_BUCKET=<MINIO_LAKE_BUCKET>

PGVECTOR_ENABLED=true
PGVECTOR_HOST=<VM_TAILSCALE_IP>
PGVECTOR_PORT=6432
PGVECTOR_DB=<PGVECTOR_DB>
PGVECTOR_USER=<PGVECTOR_USER>
PGVECTOR_PASSWORD=<PGVECTOR_PASSWORD>
```

---

## Step 7: Dry-Run Verification (From Node A)

Run these non-destructive checks from Node A to verify the entire VM stack:

1. **Port & MinIO Health Check**:
   ```bash
   for p in 22 5432 6432 9000 9001; do nc -zw3 <VM_TAILSCALE_IP> $p && echo "PORT $p OPEN"; done
   curl -sf http://<VM_TAILSCALE_IP>:9000/minio/health/live && echo "MINIO OK"
   ```

2. **Storage Telemetry API Contract Suite**:
   ```bash
   .venv/bin/python scripts/test_storage_endpoints.py
   ```

3. **MinIO Web Console**:
   Open `http://<VM_TAILSCALE_IP>:9001` in your browser and sign in with `<MINIO_USER>` / `<MINIO_PASSWORD>` to confirm `<MINIO_RAW_BUCKET>` and `<MINIO_LAKE_BUCKET>` are present.

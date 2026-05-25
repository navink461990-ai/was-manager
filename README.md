# WAS Manager — IBM WebSphere Management Console

A production-ready Flask web console for managing IBM WebSphere Application Server
through Ansible playbooks, running on a Linux jump server.

---

## Features

| Feature | Description |
|---|---|
| **Server Search** | Enter a hostname → see Linux facts + WAS server status instantly |
| **App Server Control** | Start / Stop / Restart WAS via Ansible (startServer / stopServer) |
| **Web Server Control** | Start / Stop / Restart IBM HTTP Server (IHS / apachectl) |
| **Profile Backup** | Run `manageprofiles.sh -backupProfile` remotely and report file path |
| **Fixpack Installation** | Install WAS fixpacks via IBM Installation Manager (`imcl`) |
| **Log Analysis** | Tail SystemOut, SystemErr, IHS logs and surface errors / warnings |
| **Certificate Verification** | List all certs in `trust.p12`, show expiry status and days remaining |
| **Health API** | `/api/health` endpoint to verify jump server and Ansible readiness |

---

## Project Structure

```
was-manager/
│
├── app/                         # Flask application package
│   ├── __init__.py              # App factory (create_app)
│   ├── app.py                   # Legacy single-file entry (kept for reference)
│   ├── routes/                  # Blueprint route handlers
│   │   ├── __init__.py
│   │   ├── main.py              # / and /search
│   │   ├── appserver.py         # /appserver/<action>
│   │   ├── webserver.py         # /webserver/<action>
│   │   ├── backup.py            # /backup/run
│   │   ├── fixpack.py           # /fixpack/install
│   │   ├── logs.py              # /logs/analyze
│   │   ├── certificate.py       # /certificate/verify
│   │   └── api.py               # /api/health, /api/status/*
│   ├── services/                # Business logic layer
│   │   ├── __init__.py
│   │   ├── ansible_runner.py    # Wraps ansible-playbook + ad-hoc
│   │   └── was_parser.py        # Parses WAS/Ansible output
│   ├── static/
│   │   ├── css/main.css         # Dark terminal-themed UI
│   │   └── js/main.js           # Vanilla JS for API calls
│   └── templates/               # Jinja2 HTML templates
│       ├── base.html
│       ├── index.html           # Dashboard
│       ├── search.html          # Server search + status
│       ├── appserver.html       # App + web server control
│       ├── backup.html
│       ├── fixpack.html
│       ├── logs.html
│       └── certificate.html
│
├── ansible/
│   ├── ansible.cfg              # Project-level Ansible config
│   ├── inventory/
│   │   ├── hosts                # Your server inventory (gitignored)
│   │   └── hosts.example        # Template — copy and edit
│   ├── playbooks/               # All Ansible playbooks
│   │   ├── was_appserver_start.yml
│   │   ├── was_appserver_stop.yml
│   │   ├── was_appserver_restart.yml
│   │   ├── ihs_webserver_start.yml
│   │   ├── ihs_webserver_stop.yml
│   │   ├── ihs_webserver_restart.yml
│   │   ├── was_backup_profile.yml
│   │   ├── was_fixpack_install.yml
│   │   ├── was_log_analysis.yml
│   │   ├── was_cert_verify.yml
│   │   └── check_was_status.yml
│   └── roles/                   # Reusable Ansible roles
│       ├── was_appserver/
│       ├── ihs_webserver/
│       ├── was_backup/
│       ├── was_fixpack/
│       ├── was_cert/
│       └── was_logs/
│
├── config/
│   ├── __init__.py
│   └── settings.py              # DevelopmentConfig / ProductionConfig
│
├── deploy/
│   ├── systemd/was-manager.service   # systemd unit file
│   └── nginx/was-manager.conf        # Nginx reverse proxy config
│
├── docs/                        # Additional documentation
├── scripts/
│   ├── setup.sh                 # One-shot server setup script
│   └── test_ansible.sh          # Connectivity pre-check
├── tests/
│   ├── __init__.py
│   ├── test_routes.py           # HTTP route smoke tests
│   └── test_parsers.py          # Unit tests for WAS parsers
│
├── wsgi.py                      # WSGI entry for gunicorn/uwsgi
├── run.py                       # Dev server launcher
├── requirements.txt
├── ansible.cfg                  # Root-level Ansible config
├── .env.example                 # Environment variable template
├── .gitignore
└── README.md
```

---

## Step-by-Step Deployment Guide

### Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.9+ |
| Ansible | 2.14+ (on jump server) |
| Linux jump server | RHEL / CentOS / Ubuntu |
| SSH access | From jump server to all WAS hosts |

---

### Step 1 — Clone the Repository

```bash
# On your jump server (as root or a user with sudo)
cd /opt
git clone https://github.com/YOUR_ORG/was-manager.git
cd was-manager
```

---

### Step 2 — Create a Dedicated Service User

```bash
# Create a non-root user to run the Flask app
sudo useradd -r -s /bin/bash -d /opt/was-manager wasmanager
sudo chown -R wasmanager:wasmanager /opt/was-manager
```

---

### Step 3 — Install System Dependencies

**RHEL / CentOS 8+**
```bash
sudo dnf install -y python3 python3-pip python3-venv git nginx
sudo dnf install -y ansible   # or via pip: pip3 install ansible
```

**Ubuntu / Debian**
```bash
sudo apt-get update
sudo apt-get install -y python3 python3-pip python3-venv git nginx ansible
```

Verify Ansible is installed:
```bash
ansible --version
# Should show: ansible [core 2.14.x]
```

---

### Step 4 — Set Up Python Virtual Environment

```bash
cd /opt/was-manager
sudo -u wasmanager python3 -m venv venv
sudo -u wasmanager venv/bin/pip install --upgrade pip
sudo -u wasmanager venv/bin/pip install -r requirements.txt
```

---

### Step 5 — Configure Environment Variables

```bash
# Copy the example file
cp .env.example .env
vi .env      # or nano .env
```

Set these values at minimum:

```dotenv
FLASK_ENV=production
SECRET_KEY=<run: python3 -c "import secrets; print(secrets.token_hex(32))">

ANSIBLE_PLAYBOOKS_DIR=/opt/was-manager/ansible/playbooks
ANSIBLE_INVENTORY=/opt/was-manager/ansible/inventory/hosts

WAS_BASE_DIR=/opt/IBM/WebSphere/AppServer
WAS_ADMIN_USER=wasadmin
WAS_ADMIN_PASS=your_was_admin_password
```

Secure the file:
```bash
chmod 600 .env
chown wasmanager:wasmanager .env
```

---

### Step 6 — Configure Ansible Inventory

```bash
cp ansible/inventory/hosts.example ansible/inventory/hosts
vi ansible/inventory/hosts
```

Add your WAS servers:
```ini
[was_app_servers]
was-prod-01  ansible_host=10.10.1.101
was-prod-02  ansible_host=10.10.1.102

[ihs_web_servers]
ihs-prod-01  ansible_host=10.10.1.201

[was_app_servers:vars]
ansible_user=wasadmin
ansible_ssh_private_key_file=/home/wasmanager/.ssh/id_rsa
```

---

### Step 7 — Set Up SSH Key-Based Authentication

```bash
# Generate SSH key for the wasmanager user
sudo -u wasmanager ssh-keygen -t rsa -b 4096 \
    -f /home/wasmanager/.ssh/id_rsa -N ""

# View the public key
cat /home/wasmanager/.ssh/id_rsa.pub
```

Copy the public key to **each WAS server**:
```bash
# Option A: ssh-copy-id (if password auth is available temporarily)
ssh-copy-id -i /home/wasmanager/.ssh/id_rsa.pub wasadmin@10.10.1.101

# Option B: Manual — on each WAS server run:
# mkdir -p ~/.ssh && echo "PASTE_PUBLIC_KEY_HERE" >> ~/.ssh/authorized_keys
# chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys
```

---

### Step 8 — Test Ansible Connectivity

```bash
# As wasmanager user
sudo -u wasmanager bash scripts/test_ansible.sh

# Expected: SUCCESS for each host
# was-prod-01 | SUCCESS => {"changed": false, "ping": "pong"}
```

If a host fails:
- Check SSH key is in place on that server
- Verify `ansible_user` matches the WAS OS user
- Check firewall: port 22 open from jump server to WAS servers

---

### Step 9 — Create Log Directory

```bash
sudo mkdir -p /var/log/was-manager
sudo chown wasmanager:wasmanager /var/log/was-manager
```

---

### Step 10 — Install and Start systemd Service

```bash
# Copy the service file
sudo cp deploy/systemd/was-manager.service /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable (auto-start on boot) and start
sudo systemctl enable was-manager
sudo systemctl start was-manager

# Check status
sudo systemctl status was-manager
```

Verify it is running:
```bash
curl http://localhost:5000/api/health
# {"status": "ok", "ansible": {"available": true, "version": "ansible [core 2.x.x]"}}
```

View live logs:
```bash
sudo journalctl -u was-manager -f
```

---

### Step 11 — Configure Nginx Reverse Proxy (Recommended)

```bash
# Copy the Nginx config
sudo cp deploy/nginx/was-manager.conf /etc/nginx/conf.d/

# Edit to set your server name and SSL cert paths
sudo vi /etc/nginx/conf.d/was-manager.conf
```

For self-signed SSL (internal use):
```bash
sudo openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
    -keyout /etc/ssl/private/was-manager.key \
    -out /etc/ssl/certs/was-manager.crt \
    -subj "/CN=jump-server.internal"
```

Test and start Nginx:
```bash
sudo nginx -t
sudo systemctl enable nginx
sudo systemctl start nginx
```

---

### Step 12 — Run Tests

```bash
sudo -u wasmanager venv/bin/pip install pytest
sudo -u wasmanager venv/bin/pytest tests/ -v
```

---

### Step 13 — Access the Console

Open in your browser:
```
http://your-jump-server-ip:5000        # Direct (dev)
https://your-jump-server.internal       # Via Nginx (production)
```

---

## Updating the Application

```bash
cd /opt/was-manager

# Pull latest changes
git pull

# Install any new dependencies
sudo -u wasmanager venv/bin/pip install -r requirements.txt

# Restart the service
sudo systemctl restart was-manager
```

---

## Pushing to GitHub

```bash
# First time — initialize and push
git init
git remote add origin https://github.com/YOUR_ORG/was-manager.git
git add .
git commit -m "Initial commit — WAS Manager v1.0"
git branch -M main
git push -u origin main
```

For subsequent updates:
```bash
git add .
git commit -m "Describe your change"
git push
```

> ⚠️ The `.gitignore` excludes `.env` and `ansible/inventory/hosts` — never commit credentials or real server IPs.

---

## Environment Variables Reference

| Variable | Default | Description |
|---|---|---|
| `FLASK_ENV` | `production` | `development` or `production` |
| `SECRET_KEY` | — | Flask session secret — **always set this** |
| `ANSIBLE_PLAYBOOKS_DIR` | `ansible/playbooks` | Path to playbooks directory |
| `ANSIBLE_INVENTORY` | `ansible/inventory/hosts` | Path to inventory file |
| `ANSIBLE_TIMEOUT` | `300` | Max seconds per playbook run |
| `WAS_BASE_DIR` | `/opt/IBM/WebSphere/AppServer` | WAS installation path |
| `IHS_BASE_DIR` | `/opt/IBM/HTTPServer` | IHS installation path |
| `TRUST_STORE_BASE` | `$WAS_BASE_DIR/profiles` | Base path for trust.p12 lookup |
| `IMCL_PATH` | `/opt/IBM/InstallationManager/eclipse/tools/imcl` | IBM IMCL binary path |
| `WAS_ADMIN_USER` | `wasadmin` | WAS admin username |
| `WAS_ADMIN_PASS` | — | WAS admin password |
| `LOG_LEVEL` | `INFO` | Python log level |
| `PORT` | `5000` | Flask listen port |

---

## Troubleshooting

**Ansible not found**
```bash
which ansible
# If missing: pip3 install ansible  OR  dnf install ansible
```

**Permission denied on SSH**
```bash
# Test manually
ssh -i /home/wasmanager/.ssh/id_rsa wasadmin@was-prod-01
```

**Playbook times out**
Increase `ANSIBLE_TIMEOUT` in `.env` — fixpack installs can take 10–15 minutes.

**Flask service won't start**
```bash
sudo journalctl -u was-manager -n 50
# Look for Python import errors or missing .env values
```

---

## Security Notes

- Run the Flask app as a dedicated non-root user (`wasmanager`)
- Restrict Nginx access to internal IP ranges only
- Store WAS passwords in `.env` (never in Git)
- Consider Ansible Vault for `ansible/inventory/hosts` if it contains sensitive data
- Use HTTPS (Nginx + self-signed or internal CA cert) even on internal networks
- Rotate the `SECRET_KEY` periodically

---

## License

MIT — see [LICENSE](LICENSE)

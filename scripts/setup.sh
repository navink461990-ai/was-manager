#!/usr/bin/env bash
# scripts/setup.sh — Full setup on the jump server (run as root or with sudo)
set -euo pipefail

APP_USER="wasmanager"
APP_DIR="/opt/was-manager"
VENV_DIR="$APP_DIR/venv"
LOG_DIR="/var/log/was-manager"
REPO_URL="${REPO_URL:-https://github.com/YOUR_ORG/was-manager.git}"

echo "========================================"
echo " WAS Manager — Jump Server Setup"
echo "========================================"

# 1. System dependencies
echo "[1/9] Installing system packages..."
if command -v dnf &>/dev/null; then
    dnf install -y python3 python3-pip python3-venv ansible git nginx
elif command -v yum &>/dev/null; then
    yum install -y python3 python3-pip ansible git nginx
elif command -v apt-get &>/dev/null; then
    apt-get update -y
    apt-get install -y python3 python3-pip python3-venv ansible git nginx
fi

# 2. Create service user
echo "[2/9] Creating service user '$APP_USER'..."
id "$APP_USER" &>/dev/null || useradd -r -s /bin/bash -d "$APP_DIR" "$APP_USER"

# 3. Clone or update repo
echo "[3/9] Cloning repository to $APP_DIR..."
if [ -d "$APP_DIR/.git" ]; then
    git -C "$APP_DIR" pull
else
    git clone "$REPO_URL" "$APP_DIR"
fi
chown -R "$APP_USER":"$APP_USER" "$APP_DIR"

# 4. Virtual environment
echo "[4/9] Creating Python virtual environment..."
sudo -u "$APP_USER" python3 -m venv "$VENV_DIR"
sudo -u "$APP_USER" "$VENV_DIR/bin/pip" install --upgrade pip
sudo -u "$APP_USER" "$VENV_DIR/bin/pip" install -r "$APP_DIR/requirements.txt"

# 5. Environment file
echo "[5/9] Creating .env from example..."
if [ ! -f "$APP_DIR/.env" ]; then
    cp "$APP_DIR/.env.example" "$APP_DIR/.env"
    # Generate a random secret key
    SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")
    sed -i "s/replace-with-a-long-random-string/$SECRET/" "$APP_DIR/.env"
    echo "  !! Edit $APP_DIR/.env with your real settings before starting !!"
fi

# 6. Ansible inventory
echo "[6/9] Setting up Ansible inventory..."
if [ ! -f "$APP_DIR/ansible/inventory/hosts" ]; then
    cp "$APP_DIR/ansible/inventory/hosts.example" "$APP_DIR/ansible/inventory/hosts"
    echo "  !! Edit $APP_DIR/ansible/inventory/hosts with your server list !!"
fi

# 7. SSH key for Ansible
echo "[7/9] Setting up SSH key for Ansible..."
SSH_DIR="/home/$APP_USER/.ssh"
mkdir -p "$SSH_DIR"
if [ ! -f "$SSH_DIR/id_rsa" ]; then
    sudo -u "$APP_USER" ssh-keygen -t rsa -b 4096 -f "$SSH_DIR/id_rsa" -N ""
    echo "  !! Copy $SSH_DIR/id_rsa.pub to ~/.ssh/authorized_keys on each WAS server !!"
fi
chmod 700 "$SSH_DIR"
chmod 600 "$SSH_DIR/id_rsa" 2>/dev/null || true

# 8. Logs directory
echo "[8/9] Creating log directory..."
mkdir -p "$LOG_DIR"
chown "$APP_USER":"$APP_USER" "$LOG_DIR"

# 9. Systemd service
echo "[9/9] Installing systemd service..."
cp "$APP_DIR/deploy/systemd/was-manager.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable was-manager

echo ""
echo "========================================"
echo " Setup complete!"
echo "========================================"
echo ""
echo "Next steps:"
echo "  1. Edit $APP_DIR/.env"
echo "  2. Edit $APP_DIR/ansible/inventory/hosts"
echo "  3. Distribute SSH key: cat $SSH_DIR/id_rsa.pub"
echo "  4. Test Ansible: ansible all -m ping -i $APP_DIR/ansible/inventory/hosts"
echo "  5. Start service: systemctl start was-manager"
echo "  6. Configure nginx: cp $APP_DIR/deploy/nginx/was-manager.conf /etc/nginx/conf.d/"
echo "  7. Start nginx: systemctl start nginx"
echo ""

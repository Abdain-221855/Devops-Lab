#!/usr/bin/env bash
# EC2 user-data (runs once as root at first boot): installs Docker + Compose + Ansible, clones the repo
# and starts the whole stack. No SSH is needed to deploy. Progress log: /var/log/airline-bootstrap.log
set -euxo pipefail
exec > >(tee -a /var/log/airline-bootstrap.log) 2>&1
export DEBIAN_FRONTEND=noninteractive
REPO_URL="${REPO_URL:-https://github.com/Abdain-221855/Devops-Lab.git}"

apt-get update -y
apt-get install -y ca-certificates curl git
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" > /etc/apt/sources.list.d/docker.list
apt-get update -y
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin ansible python3-docker
usermod -aG docker ubuntu
systemctl enable --now docker
ansible-galaxy collection install community.docker --collections-path /usr/share/ansible/collections || true

# Fetch the code and start the stack (frontend on :80, PHP API behind it)
sudo -u ubuntu git clone "$REPO_URL" /home/ubuntu/Devops-Lab
cd /home/ubuntu/Devops-Lab
TOKEN=$(curl -fsS -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 300' || true)
PUBLIC_IP=$(curl -fsS -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/public-ipv4 || true)
sudo -u ubuntu cp .env.example .env
sed -i "s#^CORS_ALLOWED_ORIGINS=.*#CORS_ALLOWED_ORIGINS=http://${PUBLIC_IP},http://localhost#" .env
chown ubuntu:ubuntu .env
docker compose up -d --build
for i in $(seq 1 60); do curl -fs http://localhost/api/health && break; sleep 5; done
echo "DEPLOYED: http://${PUBLIC_IP}/"

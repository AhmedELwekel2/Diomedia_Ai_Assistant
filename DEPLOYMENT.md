# Deployment Guide: Shala Mock Exam Platform

Follow these steps to deploy the Shala Mock Exam Platform on your VPS using Docker.

## Prerequisites
Ensure your VPS has the following installed:
- **Docker** and **Docker Compose**
- **Git**

## 1. Clone the Repository
SSH into your VPS and run:
```bash
git clone https://github.com/transformixdeploy/shala_projcet.git
cd shala_projcet
```

## 2. Environment Configuration
The `.env` file is NOT in the repository for security reasons. You must create it manually on the VPS.

1. Create the `backend/.env` file:
```bash
nano backend/.env
```

2. Paste your configuration (Azure OpenAI keys, etc.):
```env
# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=your_api_key_here
AZURE_OPENAI_ENDPOINT=https://your-endpoint.openai.azure.com/
AZURE_OPENAI_API_VERSION=2024-02-15-preview
AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-5.3-chat
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small

# Security
SECRET_KEY=your_super_secret_key_here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

## 3. Deploy with Docker Compose
Run the following command to build and start all services (Frontend, Backend, Database, pgAdmin):
```bash
docker compose up -d --build
```

## 4. Access the Application
- **Frontend**: `http://<your-vps-ip>:8099`
- **Backend API**: `http://<your-vps-ip>:8011`
- **pgAdmin**: `http://<your-vps-ip>:5566`

## Useful Commands
- **View Logs**: `docker compose logs -f`
- **Stop Services**: `docker compose down`
- **Restart Backend**: `docker compose restart backend`
- **Update Code**: 
  ```bash
  git pull origin main
  docker compose up -d --build
  ```

## 5. Domain & Reverse Proxy (Optional)
To use a domain like `Shala.thetransformix.com` without ports:

1. Install Nginx on your VPS host (not inside Docker):
   ```bash
   sudo apt update
   sudo apt install nginx
   ```

2. Create a configuration file:
   ```bash
   sudo nano /etc/nginx/sites-available/shala
   ```

3. Paste the contents of `nginx_vps.conf` (located in the repo) into this file.

4. Enable the site and restart Nginx:
   ```bash
   sudo ln -s /etc/nginx/sites-available/shala /etc/nginx/sites-enabled/
   sudo nginx -t
   sudo systemctl restart nginx
   ```

5. **Firewall**: Ensure Port 80 is open in Azure NSG and UFW.

## 6. HTTPS Setup (SSL)
To enable HTTPS for `Shala.thetransformix.com`:

1. Install Certbot on the VPS:
   ```bash
   sudo snap install --classic certbot
   sudo ln -s /snap/bin/certbot /usr/bin/certbot
   ```

2. Run Certbot to get the certificate (Nginx must be running):
   ```bash
   sudo certbot --nginx -d Shala.thetransformix.com
   ```

3. Follow the interactive prompts (email, terms of service). Select the option to **Redirect HTTP to HTTPS**.

4. Certbot will automatically update your `/etc/nginx/sites-available/shala` file and restart Nginx.

5. **Firewall**: Ensure Port **443** is open in Azure NSG and UFW.

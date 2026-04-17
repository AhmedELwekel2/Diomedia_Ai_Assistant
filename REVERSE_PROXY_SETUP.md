# Reverse Proxy Setup Guide for Shala Mock Exam Platform

**Your VPS Details:**
- IP: 165.22.84.74
- Username: root
- Domain: Nadeem.diomedea.ai

## Step 1: SSH into Your VPS

On your local machine (in terminal/PowerShell):

```bash
ssh root@165.22.84.74
```

When prompted, enter your password: `cjp)^3akp7czPq`

## Step 2: Navigate to Your Project Directory

```bash
cd shala_projcet-main
```

## Step 3: Update Nginx Configuration for Your Domain

First, let's view the current nginx configuration:

```bash
cat nginx_vps.conf
```

Now create the Nginx configuration file with your domain:

```bash
sudo nano /etc/nginx/sites-available/shala
```

Copy and paste this configuration (updated for your domain):

```nginx
server {
    listen 80;
    server_name Nadeem.diomedea.ai;

    # Frontend Proxy
    location / {
        proxy_pass http://127.0.0.1:8099;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Backend API Proxy
    location /api {
        proxy_pass http://127.0.0.1:8011/api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Increase timeouts for long-running AI generation tasks
        proxy_read_timeout 600s;
        proxy_connect_timeout 600s;
        proxy_send_timeout 600s;
    }
}
```

**Save and exit:** Press `Ctrl+X`, then `Y`, then `Enter`

## Step 4: Enable the Site

```bash
sudo ln -s /etc/nginx/sites-available/shala /etc/nginx/sites-enabled/
```

## Step 5: Remove Default Site (if exists)

```bash
sudo rm -f /etc/nginx/sites-enabled/default
```

## Step 6: Test Nginx Configuration

```bash
sudo nginx -t
```

You should see: `syntax is ok` and `test is successful`

## Step 7: Restart Nginx

```bash
sudo systemctl restart nginx
```

## Step 8: Check Nginx Status

```bash
sudo systemctl status nginx
```

You should see `active (running)`

## Step 9: Open Firewall Port 80

```bash
sudo ufw allow 80/tcp
sudo ufw status
```

## Step 10: Configure Domain DNS

**IMPORTANT:** You must point your domain `Nadeem.diomedea.ai` to your VPS IP `165.22.84.74`

This is done at your domain registrar (where you bought the domain):
1. Log into your domain registrar (e.g., GoDaddy, Namecheap, etc.)
2. Go to DNS management
3. Create an A record:
   - **Type:** A
   - **Name:** @ (or leave blank)
   - **Value:** 165.22.84.74
   - **TTL:** 300 (or default)

## Step 11: Test Your Setup

After DNS propagates (can take 10-30 minutes), access your application:

**Frontend:** http://Nadeem.diomedea.ai

You can also test locally on the VPS:

```bash
curl http://Nadeem.diomedea.ai
```

## Optional: Setup HTTPS (SSL Certificate)

After the reverse proxy is working, follow these steps for HTTPS:

### Install Certbot

```bash
sudo snap install --classic certbot
sudo ln -s /snap/bin/certbot /usr/bin/certbot
```

### Get SSL Certificate

```bash
sudo certbot --nginx -d Nadeem.diomedea.ai
```

Follow the prompts:
1. Enter your email
2. Agree to terms
3. Choose to **Redirect HTTP to HTTPS** (recommended)

Certbot will automatically update your Nginx configuration.

### Open Firewall Port 443

```bash
sudo ufw allow 443/tcp
```

### Test HTTPS

Access your application at: https://Nadeem.diomedea.ai

## Troubleshooting

### Nginx won't start

Check error logs:
```bash
sudo tail -f /var/log/nginx/error.log
```

### Port already in use

Check what's using port 80:
```bash
sudo netstat -tlnp | grep :80
```

### Docker containers not accessible

Check if Docker services are running:
```bash
docker compose ps
```

If not running:
```bash
docker compose up -d
```

### Check Nginx is proxying correctly

```bash
curl http://localhost:8099
curl http://localhost:8011/api
```

Both should return responses.

## Useful Commands

```bash
# Check Nginx status
sudo systemctl status nginx

# Restart Nginx
sudo systemctl restart nginx

# Test Nginx configuration
sudo nginx -t

# View Nginx access logs
sudo tail -f /var/log/nginx/access.log

# View Nginx error logs
sudo tail -f /var/log/nginx/error.log

# Edit Nginx configuration
sudo nano /etc/nginx/sites-available/shala

# Check firewall status
sudo ufw status

# Allow additional ports
sudo ufw allow 443/tcp
```

## Summary

After completing these steps:
- ✅ Nginx installed and configured
- ✅ Reverse proxy set up for frontend and backend
- ✅ Domain DNS pointed to VPS
- ✅ Firewall configured
- ✅ Application accessible at http://Nadeem.diomedea.ai
- ✅ (Optional) HTTPS enabled with SSL certificate

Your application will be accessible without port numbers through your custom domain!
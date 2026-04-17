#!/bin/bash

# Reverse Proxy Setup Script for Nadeem.diomedea.ai
# Pre-configured for domain: Nadeem.diomedea.ai
# Usage: Upload to VPS and run with: sudo bash setup_reverse_proxy_nadeem.sh

set -e

echo "========================================="
echo "Reverse Proxy Setup for Nadeem.diomedea.ai"
echo "========================================="

DOMAIN="Nadeem.diomedea.ai"

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "Please run as root (sudo $0)"
    exit 1
fi

# Step 1: Update and Install Nginx
echo "Step 1: Installing Nginx..."
apt update
apt install -y nginx

# Step 2: Create Nginx configuration with your domain
echo "Step 2: Creating Nginx configuration for $DOMAIN..."
cat > /etc/nginx/sites-available/shala << 'EOF'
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
EOF

# Step 3: Enable the site
echo "Step 3: Enabling the site..."
ln -sf /etc/nginx/sites-available/shala /etc/nginx/sites-enabled/

# Remove default site if it exists
if [ -f /etc/nginx/sites-enabled/default ]; then
    rm /etc/nginx/sites-enabled/default
    echo "Removed default Nginx site"
fi

# Step 4: Test Nginx configuration
echo "Step 4: Testing Nginx configuration..."
if nginx -t; then
    echo "✓ Nginx configuration is valid"
else
    echo "✗ Nginx configuration test failed!"
    exit 1
fi

# Step 5: Restart Nginx
echo "Step 5: Restarting Nginx..."
systemctl restart nginx

# Check if Nginx started successfully
if systemctl is-active --quiet nginx; then
    echo "✓ Nginx is running"
else
    echo "✗ Nginx failed to start!"
    echo "Check logs with: tail -f /var/log/nginx/error.log"
    exit 1
fi

# Step 6: Configure Firewall (UFW)
echo "Step 6: Configuring Firewall..."
if command -v ufw &> /dev/null; then
    ufw allow 80/tcp
    echo "✓ Firewall rule for port 80 added"
    
    # Also allow 443 for future HTTPS
    ufw allow 443/tcp
    echo "✓ Firewall rule for port 443 added"
else
    echo "⚠ UFW not installed. Skipping firewall configuration."
    echo "Please ensure Ports 80 and 443 are open in your Azure NSG."
fi

# Step 7: Check Docker services
echo "Step 7: Checking Docker services..."
if command -v docker &> /dev/null; then
    cd /root/shala_projcet-main 2>/dev/null || cd /root/shala_projcet-main/shala_projcet 2>/dev/null || true
    if [ -f "docker-compose.yml" ] || [ -f "docker-compose.vps.yml" ]; then
        echo "✓ Found Docker Compose file"
        echo "Docker services status:"
        docker compose ps 2>/dev/null || docker-compose ps 2>/dev/null || echo "Unable to check Docker services"
    else
        echo "⚠ Docker Compose file not found in current directory"
    fi
else
    echo "⚠ Docker not found on this system"
fi

echo ""
echo "========================================="
echo "✓ Reverse Proxy Setup Complete!"
echo "========================================="
echo ""
echo "Configuration Summary:"
echo "  Domain: $DOMAIN"
echo "  Frontend: http://$DOMAIN"
echo "  Backend API: http://$DOMAIN/api"
echo ""
echo "IMPORTANT NEXT STEPS:"
echo "====================="
echo ""
echo "1. CONFIGURE DNS (CRITICAL):"
echo "   You MUST point your domain to your VPS IP:"
echo "   - Go to your domain registrar (where you bought Nadeem.diomedea.ai)"
echo "   - Create an A record:"
echo "     Type: A"
echo "     Name: @ (or leave blank)"
echo "     Value: 165.22.84.74"
echo "   - Wait 10-30 minutes for DNS propagation"
echo ""
echo "2. Test locally on VPS:"
echo "   curl http://localhost"
echo ""
echo "3. After DNS propagates, test from your browser:"
echo "   http://$DOMAIN"
echo ""
echo "4. For HTTPS (SSL Certificate):"
echo "   Run: sudo bash setup_ssl_nadeem.sh"
echo ""
echo "Useful Commands:"
echo "================"
echo "  - Check Nginx status:    systemctl status nginx"
echo "  - View Nginx logs:       tail -f /var/log/nginx/error.log"
echo "  - Test configuration:    nginx -t"
echo "  - Restart Nginx:         systemctl restart nginx"
echo "  - Check firewall:        ufw status"
echo ""
echo "Troubleshooting:"
echo "================"
echo "  - If Nginx won't start:  tail -f /var/log/nginx/error.log"
echo "  - Check port 80:         netstat -tlnp | grep :80"
echo "  - Test Docker services:  docker compose ps"
echo ""
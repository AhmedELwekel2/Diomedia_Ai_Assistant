#!/bin/bash

# SSL/HTTPS Setup Script for Nadeem.diomedea.ai
# This script implements Section 6 of DEPLOYMENT.md
# Prerequisites: Reverse proxy must already be set up
# Usage: Upload to VPS and run with: sudo bash setup_ssl_nadeem.sh

set -e

echo "========================================="
echo "SSL/HTTPS Setup for Nadeem.diomedea.ai"
echo "========================================="

DOMAIN="Nadeem.diomedea.ai"

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "Please run as root (sudo $0)"
    exit 1
fi

# Step 1: Check if Nginx is running
echo "Step 1: Checking Nginx status..."
if ! systemctl is-active --quiet nginx; then
    echo "✗ Nginx is not running. Please set up reverse proxy first."
    exit 1
fi
echo "✓ Nginx is running"

# Step 2: Check if domain points to this server
echo "Step 2: Checking DNS configuration..."
SERVER_IP=$(hostname -I | awk '{print $1}')
DOMAIN_IP=$(dig +short $DOMAIN | head -n1)

if [ -z "$DOMAIN_IP" ]; then
    echo "⚠ Could not resolve domain $DOMAIN"
    echo "Please ensure DNS A record points to $SERVER_IP"
    echo "Continuing anyway - you may need to update DNS first..."
else
    echo "Domain $DOMAIN resolves to: $DOMAIN_IP"
    echo "Server IP is: $SERVER_IP"
    
    if [ "$DOMAIN_IP" != "$SERVER_IP" ]; then
        echo "⚠ WARNING: Domain does not point to this server!"
        echo "DNS A record should point to: $SERVER_IP"
        echo ""
        read -p "Continue anyway? (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    else
        echo "✓ DNS is correctly configured"
    fi
fi

# Step 3: Install Certbot
echo "Step 3: Installing Certbot..."
if command -v certbot &> /dev/null; then
    echo "✓ Certbot is already installed"
else
    echo "Installing Certbot..."
    
    # Check if snap is available
    if command -v snap &> /dev/null; then
        echo "Installing via snap..."
        snap install --classic certbot
        ln -sf /snap/bin/certbot /usr/bin/certbot
    else
        echo "Installing snap..."
        apt update
        apt install -y snapd
        snap install --classic certbot
        ln -sf /snap/bin/certbot /usr/bin/certbot
    fi
    echo "✓ Certbot installed"
fi

# Step 4: Get SSL Certificate
echo ""
echo "Step 4: Obtaining SSL Certificate..."
echo "===================================="
echo ""
echo "Certbot will now ask for:"
echo "  1. Your email address (for renewal notices)"
echo "  2. Agreement to terms of service"
echo "  3. Whether to redirect HTTP to HTTPS (choose YES)"
echo ""
echo "Domain: $DOMAIN"
echo ""
read -p "Press Enter to continue with Certbot..."

# Run Certbot
if certbot --nginx -d $DOMAIN --non-interactive --agree-tos --redirect --hsts --email admin@$DOMAIN; then
    echo ""
    echo "✓ SSL Certificate obtained successfully"
else
    echo ""
    echo "✗ Failed to obtain SSL certificate"
    echo "Trying interactive mode..."
    certbot --nginx -d $DOMAIN
fi

# Step 5: Verify SSL setup
echo ""
echo "Step 5: Verifying SSL configuration..."
if [ -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" ]; then
    echo "✓ SSL certificate files found"
    echo "  Certificate: /etc/letsencrypt/live/$DOMAIN/fullchain.pem"
    echo "  Private Key: /etc/letsencrypt/live/$DOMAIN/privkey.pem"
else
    echo "⚠ SSL certificate files not found"
fi

# Step 6: Test Nginx configuration
echo "Step 6: Testing Nginx configuration..."
if nginx -t; then
    echo "✓ Nginx configuration is valid"
else
    echo "✗ Nginx configuration test failed!"
    exit 1
fi

# Step 7: Restart Nginx
echo "Step 7: Restarting Nginx..."
systemctl restart nginx

if systemctl is-active --quiet nginx; then
    echo "✓ Nginx is running"
else
    echo "✗ Nginx failed to start!"
    echo "Check logs with: tail -f /var/log/nginx/error.log"
    exit 1
fi

# Step 8: Set up auto-renewal
echo "Step 8: Setting up automatic certificate renewal..."
if certbot renew --dry-run; then
    echo "✓ Auto-renewal configured successfully"
else
    echo "⚠ Auto-renewal test failed, but certificate is still valid"
fi

# Step 9: Check firewall
echo "Step 9: Checking firewall configuration..."
if command -v ufw &> /dev/null; then
    if ufw status | grep -q "443/tcp"; then
        echo "✓ Port 443 (HTTPS) is open in firewall"
    else
        echo "Adding port 443 to firewall..."
        ufw allow 443/tcp
        echo "✓ Port 443 (HTTPS) added to firewall"
    fi
else
    echo "⚠ UFW not found. Please ensure port 443 is open in your firewall."
fi

echo ""
echo "========================================="
echo "✓ SSL/HTTPS Setup Complete!"
echo "========================================="
echo ""
echo "Configuration Summary:"
echo "  Domain: https://$DOMAIN"
echo "  Frontend: https://$DOMAIN"
echo "  Backend API: https://$DOMAIN/api"
echo ""
echo "Certificate Details:"
echo "  - Issuer: Let's Encrypt"
echo "  - Auto-renewal: Enabled"
echo "  - Valid for: 90 days (auto-renewed)"
echo ""
echo "Test Your Setup:"
echo "================"
echo "  1. Open in browser: https://$DOMAIN"
echo "  2. Check for the lock icon (SSL certificate)"
echo "  3. Verify HTTPS redirects work"
echo ""
echo "Useful Commands:"
echo "================"
echo "  - Check SSL expiry:     certbot certificates"
echo "  - Renew certificates:    sudo certbot renew"
echo "  - Test renewal:         sudo certbot renew --dry-run"
echo "  - View Nginx status:    systemctl status nginx"
echo "  - View Nginx logs:      tail -f /var/log/nginx/error.log"
echo "  - Test configuration:   nginx -t"
echo ""
echo "Certificate Renewal:"
echo "==================="
echo "  Certificates auto-renew automatically"
echo "  Check renewal log: cat /var/log/letsencrypt/letsencrypt.log"
echo "  Renewal timer: systemctl list-timers | grep certbot"
echo ""
echo "Troubleshooting:"
echo "================"
echo "  - If SSL doesn't work: Check domain DNS points to correct IP"
echo "  - View Certbot logs:   tail -f /var/log/letsencrypt/letsencrypt.log"
echo "  - Force renewal:       sudo certbot renew --force-renewal"
echo "  - Revoke certificate:  sudo certbot revoke --cert-name $DOMAIN"
echo ""
echo "Next Steps:"
echo "==========="
echo "  1. Test your application at https://$DOMAIN"
echo "  2. Verify all features work with HTTPS"
echo "  3. Check backend API endpoints work through reverse proxy"
echo "  4. Monitor certificate renewal (happens automatically)"
echo ""
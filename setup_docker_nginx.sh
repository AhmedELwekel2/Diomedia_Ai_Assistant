#!/bin/bash

# Docker Nginx Setup Script for Shala Mock Exam Platform
# This script sets up Nginx within Docker Compose
# Usage: Upload to VPS and run with: sudo bash setup_docker_nginx.sh

set -e

echo "========================================="
echo "Docker Nginx Setup for Nadeem.diomedea.ai"
echo "========================================="

DOMAIN="Nadeem.diomedea.ai"

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "Please run as root (sudo $0)"
    exit 1
fi

# Step 1: Check if Docker is running
echo "Step 1: Checking Docker status..."
if ! systemctl is-active --quiet docker; then
    echo "✗ Docker is not running. Starting Docker..."
    systemctl start docker
else
    echo "✓ Docker is running"
fi

# Step 2: Check if Docker Compose is available
echo "Step 2: Checking Docker Compose..."
if command -v docker-compose &> /dev/null; then
    DOCKER_COMPOSE="docker-compose"
elif docker compose version &> /dev/null; then
    DOCKER_COMPOSE="docker compose"
else
    echo "✗ Docker Compose not found. Please install Docker Compose."
    exit 1
fi
echo "✓ Docker Compose available: $DOCKER_COMPOSE"

# Step 3: Verify nginx_vps.conf exists
echo "Step 3: Verifying nginx_vps.conf..."
if [ ! -f "nginx_vps.conf" ]; then
    echo "✗ nginx_vps.conf not found!"
    echo "Please ensure you're in the project directory."
    exit 1
fi
echo "✓ nginx_vps.conf found"

# Step 4: Verify nginx_vps.conf has correct domain
echo "Step 4: Verifying domain configuration..."
if grep -q "server_name $DOMAIN" nginx_vps.conf; then
    echo "✓ nginx_vps.conf configured for $DOMAIN"
else
    echo "⚠ nginx_vps.conf may not be configured for $DOMAIN"
    echo "Current server_name:"
    grep "server_name" nginx_vps.conf
fi

# Step 5: Create SSL directory if it doesn't exist
echo "Step 5: Creating SSL directory..."
mkdir -p ssl
echo "✓ SSL directory ready"

# Step 6: Verify docker-compose.vps.yml has nginx service
echo "Step 6: Verifying docker-compose.vps.yml..."
if grep -q "service.*nginx:" docker-compose.vps.yml; then
    echo "✓ nginx service found in docker-compose.vps.yml"
else
    echo "✗ nginx service not found in docker-compose.vps.yml"
    exit 1
fi

# Step 7: Check if frontend and backend services are running
echo "Step 7: Checking if services are running..."
cd shala_projcet-main 2>/dev/null || cd . 2>/dev/null || true

if [ -f "docker-compose.vps.yml" ]; then
    COMPOSE_FILE="docker-compose.vps.yml"
else
    echo "⚠ docker-compose.vps.yml not found, checking for docker-compose.yml..."
    COMPOSE_FILE="docker-compose.yml"
fi

echo "Using: $COMPOSE_FILE"

# Step 8: Deploy services with Nginx
echo ""
echo "Step 8: Deploying services with Nginx..."
echo "===================================="
echo ""

if [ "$COMPOSE_FILE" = "docker-compose.vps.yml" ]; then
    $DOCKER_COMPOSE --file $COMPOSE_FILE up -d --build
else
    $DOCKER_COMPOSE up -d --build
fi

# Step 9: Check if nginx container is running
echo ""
echo "Step 9: Verifying Nginx container..."
if docker ps | grep -q "diomedia-nginx"; then
    echo "✓ Nginx container is running"
else
    echo "⚠ Nginx container may not be running"
    echo "Container status:"
    docker ps -a | grep nginx
fi

# Step 10: Check Nginx logs
echo ""
echo "Step 10: Checking Nginx logs..."
echo "================================"
docker logs diomedia-nginx --tail 20 2>&1 || echo "No logs available yet"

# Step 11: Configure Firewall
echo ""
echo "Step 11: Configuring Firewall..."
if command -v ufw &> /dev/null; then
    ufw allow 80/tcp
    echo "✓ Firewall rule for port 80 added"
    
    ufw allow 443/tcp
    echo "✓ Firewall rule for port 443 added"
else
    echo "⚠ UFW not installed. Skipping firewall configuration."
    echo "Please ensure Ports 80 and 443 are open in your firewall."
fi

# Step 12: Display access information
echo ""
echo "========================================="
echo "✓ Docker Nginx Setup Complete!"
echo "========================================="
echo ""
echo "Configuration Summary:"
echo "  Domain: $DOMAIN"
echo "  Nginx: Running in Docker container"
echo ""
echo "Access Points:"
echo "=============="
echo "  Via Nginx (Recommended):"
echo "    Frontend: http://$DOMAIN"
echo "    Backend API: http://$DOMAIN/api"
echo ""
echo "  Direct Access (for debugging):"
echo "    Frontend: http://165.22.84.74:8099"
echo "    Backend API: http://165.22.84.74:8011"
echo "    pgAdmin: http://165.22.84.74:5566"
echo "    Database: 165.22.84.74:5440"
echo ""
echo "IMPORTANT NEXT STEPS:"
echo "====================="
echo ""
echo "1. CONFIGURE DNS (CRITICAL):"
echo "   You MUST point your domain to your VPS IP:"
echo "   - Go to your domain registrar"
echo "   - Create an A record:"
echo "     Type: A"
echo "     Name: @ (or leave blank)"
echo "     Value: 165.22.84.74"
echo "   - Wait 10-30 minutes for DNS propagation"
echo ""
echo "2. Test locally on VPS:"
echo "   curl http://localhost"
echo ""
echo "3. After DNS propagates, test from browser:"
echo "   http://$DOMAIN"
echo ""
echo "4. For HTTPS (SSL Certificate):"
echo "   Since Nginx is in Docker, SSL setup is different."
echo "   You can use:"
echo "   a) Reverse proxy with system Nginx (setup_reverse_proxy_nadeem.sh)"
echo "   b) SSL certificates in Docker (advanced setup)"
echo ""
echo "Useful Commands:"
echo "================"
echo "  - View Nginx logs:       docker logs -f diomedia-nginx"
echo "  - View all logs:        $DOCKER_COMPOSE logs -f"
echo "  - Restart Nginx:        docker restart diomedia-nginx"
echo "  - Check container status: docker ps"
echo "  - Restart all services:   $DOCKER_COMPOSE restart"
echo ""
echo "Troubleshooting:"
echo "================"
echo "  - If Nginx won't start:  docker logs diomedia-nginx"
echo "  - Check port 80:         netstat -tlnp | grep :80"
echo "  - Test Nginx config:     docker exec diomedia-nginx nginx -t"
echo "  - Restart Nginx:         docker restart diomedia-nginx"
echo ""
echo "Architecture:"
echo "============="
echo "  User Browser → Docker Nginx (port 80) → Frontend/Backend"
echo "                       ↓                         ↓"
echo "                 Nadeem.diomedea.ai      Docker containers"
echo ""
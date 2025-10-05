#!/bin/bash
# Web Server Setup Script
# This script installs and configures Nginx web server

set -e

# Update system packages
echo "Updating system packages..."
apt-get update -y
apt-get upgrade -y

# Install Nginx
echo "Installing Nginx..."
apt-get install -y nginx

# Install additional tools
apt-get install -y curl wget git htop

# Configure Nginx
echo "Configuring Nginx..."
cat > /var/www/html/index.html <<EOF
<!DOCTYPE html>
<html>
<head>
    <title>Welcome to EC2 AutoLauncher</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 50px; }
        h1 { color: #FF9900; }
    </style>
</head>
<body>
    <h1>🚀 EC2 AutoLauncher Success!</h1>
    <p>This instance was automatically deployed using EC2 AutoLauncher.</p>
    <p>Instance ID: <strong>$(ec2-metadata --instance-id | cut -d " " -f 2)</strong></p>
    <p>Availability Zone: <strong>$(ec2-metadata --availability-zone | cut -d " " -f 2)</strong></p>
</body>
</html>
EOF

# Start and enable Nginx
systemctl start nginx
systemctl enable nginx

# Configure firewall
ufw allow 'Nginx Full'
ufw --force enable

echo "Web server setup complete!"

#!/bin/bash
# Quick verification script for all services

set -e

echo "=== Checking Service Dependencies ==="

services=("auth-service" "campaign-service" "tracking-service" "postback-service")

for service in "${services[@]}"; do
    echo ""
    echo "Checking $service..."
    cd "services/$service"

    # Check if pyproject.toml exists
    if [ -f "pyproject.toml" ]; then
        echo "✓ pyproject.toml found"
    else
        echo "✗ pyproject.toml missing"
    fi

    # Check if app directory exists
    if [ -d "app" ]; then
        echo "✓ app directory found"
    else
        echo "✗ app directory missing"
    fi

    # Check if main.py exists
    if [ -f "app/main.py" ]; then
        echo "✓ app/main.py found"
    else
        echo "✗ app/main.py missing"
    fi

    # Check if tests exist
    if [ -d "tests" ]; then
        echo "✓ tests directory found"
    else
        echo "✗ tests directory missing"
    fi

    cd ../..
done

echo ""
echo "=== Service Structure Verification Complete ==="

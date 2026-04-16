#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Setting up Cyprus Energy Market Prices Forecaster..."

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
else
    echo "Virtual environment already exists."
fi

# Install dependencies
echo "Installing dependencies..."
./venv/bin/pip install -q --upgrade pip
./venv/bin/pip install -q -r requirements.txt

# Copy .env from example if .env doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "Edit .env to set INPUT_FILE and other options."
else
    echo ".env already exists."
fi

echo ""
echo "Setup complete. To run the forecaster:"
echo "  source venv/bin/activate"
echo "  python forecaster.py"
echo ""
echo "Or in one line:"
echo "  ./venv/bin/python forecaster.py"

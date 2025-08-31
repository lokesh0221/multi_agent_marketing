#!/bin/bash

# Purple Merit ETL Service Runner for Unix/Linux/macOS
# Usage: ./run_etl.sh [seed|stream] [options]

set -e

echo "Purple Merit ETL Service"
echo "======================="

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed or not in PATH"
    echo "Please install Python 3.8+ and try again"
    exit 1
fi

# Check Python version
python_version=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "ERROR: Python 3.8+ is required, found $python_version"
    exit 1
fi

echo "✅ Python $python_version detected"

# Check if virtual environment exists
if [ ! -f "venv/bin/activate" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to create virtual environment"
        exit 1
    fi
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies if requirements.txt exists
if [ -f "requirements.txt" ]; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to install dependencies"
        exit 1
    fi
fi

# Check command line arguments
if [ $# -eq 0 ]; then
    echo "Usage: ./run_etl.sh [seed|stream] [options]"
    echo ""
    echo "Examples:"
    echo "  ./run_etl.sh seed"
    echo "  ./run_etl.sh seed --data-dir data/sample"
    echo "  ./run_etl.sh stream"
    echo "  ./run_etl.sh stream --watch-dir data/incoming"
    echo ""
    exit 1
fi

# Run the ETL service
echo "Starting ETL service..."
python main_etl.py "$@"

# Check exit status
if [ $? -ne 0 ]; then
    echo ""
    echo "ETL service exited with an error"
    exit 1
fi

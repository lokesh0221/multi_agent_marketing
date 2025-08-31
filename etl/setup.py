#!/usr/bin/env python3
"""
Setup script for Purple Merit ETL Service
"""

import os
import sys
import subprocess
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        print(f"Error output: {e.stderr}")
        return False

def create_directories():
    """Create necessary directories"""
    directories = [
        "data/sample",
        "data/incoming",
        "logs",
        "temp"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"📁 Created directory: {directory}")

def create_sample_data():
    """Create sample CSV files for testing"""
    print("📊 Creating sample data files...")
    
    # Sample campaigns data
    campaigns_data = """campaign_id,name,objective,start_date,end_date,channel_mix,budgets,owner_email,primary_region,target_personas,kpi
CAMP001,Summer Sale 2024,Increase Revenue,2024-06-01,2024-08-31,"{""email"": 0.4, ""social"": 0.3, ""search"": 0.3}","{""total"": 50000, ""daily"": 1000}","john@company.com","North America","{""enterprise"": 0.6, ""sme"": 0.4}","{""target_revenue"": 100000, ""target_conversions"": 500}"
CAMP002,Product Launch,Generate Leads,2024-07-01,2024-09-30,"{""email"": 0.5, ""social"": 0.2, ""search"": 0.3}","{""total"": 30000, ""daily"": 800}","sarah@company.com","Europe","{""enterprise"": 0.7, ""sme"": 0.3}","{""target_leads"": 1000, ""target_engagement"": 0.15}"
CAMP003,Winter Campaign,Boost Engagement,2024-12-01,2024-02-28,"{""email"": 0.3, ""social"": 0.4, ""search"": 0.3}","{""total"": 25000, ""daily"": 600}","mike@company.com","Global","{""enterprise"": 0.5, ""sme"": 0.5}","{""target_engagement"": 0.2, ""target_shares"": 200}""""
    
    # Sample memory data
    memory_data = """session_id,timestamp,user_id,interaction_type,content,context,ttl_seconds
SESS001,2024-01-15T10:30:00,USER001,chat_message,"Hello, I'm interested in your product","{""campaign_id"": ""CAMP001"", ""source"": ""website""}",3600
SESS002,2024-01-15T11:45:00,USER002,form_submission,"Contact form submitted","{""campaign_id"": ""CAMP002"", ""source"": ""email""}",7200
SESS003,2024-01-15T14:20:00,USER003,email_open,"Email opened","{""campaign_id"": ""CAMP001"", ""source"": ""email""}",1800
SESS004,2024-01-15T16:10:00,USER004,social_click,"Social media click","{""campaign_id"": ""CAMP003"", ""source"": ""social""}",5400"""
    
    # Write sample files
    with open("data/sample/campaigns.csv", "w") as f:
        f.write(campaigns_data)
    
    with open("data/sample/memory_short_term.csv", "w") as f:
        f.write(memory_data)
    
    print("✅ Sample data files created")

def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ is required")
        print(f"Current version: {version.major}.{version.minor}.{version.micro}")
        return False
    print(f"✅ Python version {version.major}.{version.minor}.{version.micro} is compatible")
    return True

def install_dependencies():
    """Install Python dependencies"""
    if not run_command("pip install -r requirements.txt", "Installing Python dependencies"):
        return False
    return True

def setup_environment():
    """Setup environment file"""
    env_file = Path(".env")
    env_example = Path("env.example")
    
    if env_file.exists():
        print("⚠️  .env file already exists, skipping...")
        return True
    
    if env_example.exists():
        # Copy example to .env
        with open(env_example, "r") as src:
            with open(env_file, "w") as dst:
                dst.write(src.read())
        print("✅ Created .env file from env.example")
        print("⚠️  Please edit .env file with your actual database credentials")
    else:
        print("❌ env.example file not found")
        return False
    
    return True

def check_dependencies():
    """Check if required system dependencies are available"""
    dependencies = [
        ("python", "Python"),
        ("pip", "Pip"),
    ]
    
    optional_deps = [
        ("psql", "PostgreSQL client"),
        ("redis-cli", "Redis client"),
        ("docker", "Docker"),
    ]
    
    print("🔍 Checking required dependencies...")
    for cmd, name in dependencies:
        if not run_command(f"{cmd} --version", f"Checking {name}"):
            print(f"❌ {name} is required but not found")
            return False
    
    print("🔍 Checking optional dependencies...")
    for cmd, name in optional_deps:
        run_command(f"{cmd} --version", f"Checking {name}")
    
    return True

def main():
    """Main setup function"""
    print("🚀 Setting up Purple Merit ETL Service...")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Check dependencies
    if not check_dependencies():
        print("❌ Some required dependencies are missing")
        print("Please install the missing dependencies and try again")
        sys.exit(1)
    
    # Create directories
    create_directories()
    
    # Setup environment
    if not setup_environment():
        print("❌ Failed to setup environment")
        sys.exit(1)
    
    # Install Python dependencies
    if not install_dependencies():
        print("❌ Failed to install Python dependencies")
        sys.exit(1)
    
    # Create sample data
    create_sample_data()
    
    print("\n" + "=" * 50)
    print("🎉 Setup completed successfully!")
    print("\nNext steps:")
    print("1. Edit .env file with your database credentials")
    print("2. Start your databases (PostgreSQL, Redis, Neo4j, Milvus)")
    print("3. Run: python main_etl.py --mode=seed --data-dir data/sample")
    print("4. For streaming: python main_etl.py --mode=stream --watch-dir data/incoming")
    print("\nFor more information, see the README.md file")

if __name__ == "__main__":
    main()

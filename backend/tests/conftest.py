"""
Shared test fixtures and configuration for pytest.
This file is automatically loaded by pytest.
"""

# ⭐ ADD THESE LINES AT THE TOP ⭐
import sys
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))
# ⭐ END OF NEW LINES ⭐

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
# ... rest of your imports
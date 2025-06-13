# Worker process
import os
import sys

# Add project root to Python path (worker.py is in project root)
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from api.tasks import app

if __name__ == '__main__':
    app.worker_main()


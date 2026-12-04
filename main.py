import logging
import os

logging.basicConfig(level=logging.INFO)

if __name__ == "__main__":
    from app import start_app
    start_app(port=int(os.environ.get("MOONWATCH_PORT", "5000")))
import os
import datetime
import sys
from dotenv import load_dotenv

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

from backend.db import init_db, record_attack

load_dotenv()

class BruteLogger:
    def __init__(self, log_dir="logs"):
        self.log_dir = log_dir
        os.makedirs(self.log_dir, exist_ok=True)
        self.log_file = os.path.join(self.log_dir, "credentials.log")

        # Ensure persistence backend is ready for attack ingestion.
        init_db()

    def log_attempt(self, ip, username, password, service="telnet"):
        timestamp = datetime.datetime.utcnow().isoformat()
        
        # 1. Log to File
        entry = f"{timestamp} {service} {ip} {username} {password}\n"
        try:
            with open(self.log_file, "a") as f:
                f.write(entry)
        except Exception as e:
            print(f"[!] File Log Error: {e}")

        # 2. Log to Database
        try:
            record_attack(ip=ip, attack_type=service, timestamp=datetime.datetime.fromisoformat(timestamp))
        except Exception as e:
            print(f"[!] DB Log Error: {e}")

        print(f"[*] Captive: {entry.strip()}")

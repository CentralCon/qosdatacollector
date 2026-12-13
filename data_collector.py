import json
import os
import subprocess
import time

import psutil

from heartbeat import send_heartbeat


class DataCollector:
    def __init__(self, collection_interval=5, heartbeat_interval=30, log_dir=None,
                 max_log_bytes=5 * 1024 * 1024, backup_count=5):
        if collection_interval < 1:
            raise ValueError("collection_interval must be at least 1 second")
        if heartbeat_interval < 5:
            raise ValueError("heartbeat_interval must be at least 5 seconds")
        if max_log_bytes < 1 or backup_count < 1:
            raise ValueError("log rotation limits must be positive")

        self.collection_interval = collection_interval
        self.heartbeat_interval = heartbeat_interval
        self.metrics = {}
        self.last_heartbeat = 0
        self.node_token = os.environ.get("SEED_NODE_TOKEN", "").strip()
        self.sync_endpoint = os.environ.get("SEED_NODE_SYNC_URL", "").strip()
        self.log_dir = log_dir or os.path.join(
            os.path.dirname(__file__), "storage", "logs"
        )
        self.max_log_bytes = max_log_bytes
        self.backup_count = backup_count

    def collect_data(self):
        self.metrics = {
            "cpu_usage": psutil.cpu_percent(),
            "memory_usage": psutil.virtual_memory().percent,
            "disk_usage": psutil.disk_usage(
                os.environ.get("SystemDrive", "C:") + "\\" if os.name == "nt" else "/"
            ).percent,
            "network_latency": self.ping_latency("8.8.8.8"),
            "running_processes": len(psutil.pids()),
        }

    def ping_latency(self, host):
        flag = "-n" if os.name == "nt" else "-c"
        try:
            result = subprocess.run(
                ["ping", flag, "1", host],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            for line in result.stdout.splitlines():
                lower = line.lower()
                if "time=" in lower:
                    value = lower.split("time=", 1)[1].split()[0].replace("ms", "")
                    if value.startswith("<"):
                        value = value[1:]
                    return float(value)
        except (OSError, subprocess.TimeoutExpired, ValueError):
            return None
        return None

    def _rotate_metric_file(self, file_path):
        if not os.path.exists(file_path) or os.path.getsize(file_path) < self.max_log_bytes:
            return

        oldest = f"{file_path}.{self.backup_count}"
        if os.path.exists(oldest):
            os.remove(oldest)

        for index in range(self.backup_count - 1, 0, -1):
            source = f"{file_path}.{index}"
            destination = f"{file_path}.{index + 1}"
            if os.path.exists(source):
                os.replace(source, destination)

        os.replace(file_path, f"{file_path}.1")

    def store_data(self):
        os.makedirs(self.log_dir, exist_ok=True)
        timestamp = time.time()
        for key, value in self.metrics.items():
            file_path = os.path.join(self.log_dir, f"{key}.json")
            self._rotate_metric_file(file_path)
            with open(file_path, "a", encoding="utf-8") as file:
                json.dump({"timestamp": timestamp, "value": value}, file)
                file.write("\\n")

    def publish_heartbeat(self):
        if not self.node_token or not self.sync_endpoint:
            return False
        now = time.monotonic()
        if now - self.last_heartbeat < self.heartbeat_interval:
            return False
        if send_heartbeat(self.sync_endpoint, self.node_token, self.heartbeat_interval):
            self.last_heartbeat = now
            return True
        return False

    def run(self):
        while True:
            try:
                self.collect_data()
                self.store_data()
                self.publish_heartbeat()
                print(f"Data collected: {self.metrics}")
            except Exception as exc:
                print(f"collector_cycle_failed: {type(exc).__name__}")
            time.sleep(self.collection_interval)


if __name__ == "__main__":
    collector = DataCollector(collection_interval=5, heartbeat_interval=30)
    collector.run()

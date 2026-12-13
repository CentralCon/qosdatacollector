import json
import os
import subprocess
import time

import psutil

from heartbeat import send_heartbeat


class DataCollector:
    def __init__(self, collection_interval=5, heartbeat_interval=30):
        self.collection_interval = collection_interval
        self.heartbeat_interval = max(5, heartbeat_interval)
        self.metrics = {}
        self.last_heartbeat = 0
        self.node_token = os.environ.get("SEED_NODE_TOKEN", "").strip()
        self.sync_endpoint = os.environ.get(
            "SEED_NODE_SYNC_URL",
            "https://dqsvalidacddbrnqlxfe.supabase.co/functions/v1/seed-node-sync",
        )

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

    def store_data(self):
        base_path = os.path.join(os.path.dirname(__file__), "storage", "logs")
        os.makedirs(base_path, exist_ok=True)
        for key, value in self.metrics.items():
            file_path = os.path.join(base_path, f"{key}.json")
            with open(file_path, "a", encoding="utf-8") as file:
                json.dump({"timestamp": time.time(), "value": value}, file)
                file.write("\n")

    def publish_heartbeat(self):
        if not self.node_token:
            return
        now = time.monotonic()
        if now - self.last_heartbeat < self.heartbeat_interval:
            return
        send_heartbeat(self.sync_endpoint, self.node_token, self.heartbeat_interval)
        self.last_heartbeat = now

    def run(self):
        while True:
            self.collect_data()
            self.store_data()
            self.publish_heartbeat()
            print(f"Data collected: {self.metrics}")
            time.sleep(self.collection_interval)


if __name__ == "__main__":
    collector = DataCollector(collection_interval=5, heartbeat_interval=30)
    collector.run()

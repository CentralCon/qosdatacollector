import argparse
import json
import os
import subprocess
import time
import urllib.error
import urllib.request

import psutil

RUNTIME_VERSION = "6.0.0"


def main3_running():
    for proc in psutil.process_iter(["name", "cmdline"]):
        try:
            name = (proc.info.get("name") or "").lower()
            command = " ".join(proc.info.get("cmdline") or []).lower()
            if "main3.py" in command or name in {"main3.exe"}:
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return False


def disk_percent():
    root = os.environ.get("SystemDrive", "C:") + "\\" if os.name == "nt" else "/"
    try:
        return psutil.disk_usage(root).percent
    except OSError:
        return None


def network_latency_ms(host="8.8.8.8"):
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


def collect_metrics():
    metrics = {
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "memory_percent": psutil.virtual_memory().percent,
        "process_count": len(psutil.pids()),
        "uptime_seconds": max(0, int(time.time() - psutil.boot_time())),
    }
    disk = disk_percent()
    latency = network_latency_ms()
    if disk is not None:
        metrics["disk_percent"] = disk
    if latency is not None:
        metrics["network_latency_ms"] = latency
    return metrics


def send_heartbeat(endpoint, token, interval):
    if not endpoint.startswith("https://") or not token:
        print(json.dumps({"ok": False, "error": "https_endpoint_and_token_required"}))
        return False

    runtime_online = main3_running()
    payload = {
        "action": "heartbeat",
        "runtime_version": os.environ.get("SEED_RUNTIME_VERSION", RUNTIME_VERSION),
        "runtime_state": "online" if runtime_online else "degraded",
        "capabilities": {
            "qbit_dialer": runtime_online,
            "local_model": os.environ.get("SEED_LOCAL_MODEL", "unknown"),
            "server_control_plane": os.environ.get("SEED_SERVER_CONTROL_PLANE", "0") == "1",
            "runtime_authority": "main3",
        },
        "metrics": collect_metrics(),
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload, separators=(",", ":")).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-SEED-Node-Token": token,
            "User-Agent": "SEED-QOSDataCollector/1.1",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))
            if response.status not in (200, 201, 202) or result.get("ok") is not True:
                raise RuntimeError("heartbeat_rejected")
            print(json.dumps({
                "ok": True,
                "sync_state": result.get("sync_state"),
                "heartbeat_at": result.get("heartbeat_at"),
            }))
            return True
    except urllib.error.HTTPError as exc:
        detail = exc.read(1024).decode("utf-8", errors="replace")
        print(json.dumps({"ok": False, "http_status": exc.code, "detail": detail}))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"ok": False, "error": type(exc).__name__}))
    return False


def main():
    parser = argparse.ArgumentParser(description="SEED Main3 server heartbeat client")
    parser.add_argument("--once", action="store_true", help="send one heartbeat and exit")
    parser.add_argument("--interval", type=int, default=30, help="heartbeat interval in seconds (5-3600)")
    args = parser.parse_args()
    if not 5 <= args.interval <= 3600:
        parser.error("--interval must be between 5 and 3600 seconds")

    endpoint = os.environ.get("SEED_NODE_SYNC_URL", "").strip()
    token = os.environ.get("SEED_NODE_TOKEN", "").strip()
    if not token:
        parser.error("SEED_NODE_TOKEN is required; provision it through the owner's secure secret store")
    if not endpoint.startswith("https://"):
        parser.error("SEED_NODE_SYNC_URL must be configured with an HTTPS endpoint")

    while True:
        send_heartbeat(endpoint, token, args.interval)
        if args.once:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()

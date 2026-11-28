import subprocess, json, datetime

ROUTERS = {
    "cisco": ("cisco-router-mock", "compiled-configs/cisco/isolate-block-a-from-b.cfg"),
    "arista": ("arista-router-mock", "compiled-configs/arista/isolate-block-a-from-b.cfg")
}

def publish_telemetry(event_dict):
    msg = json.dumps(event_dict)
    subprocess.run(
        ["gcloud", "pubsub", "topics", "publish", "ibn-telemetry-stream", f"--message={msg}"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

def verify_and_heal():
    print("\n[ASSURANCE-LOOP] Starting Closed-Loop State Verification...")
    for vendor, (instance, expected_file) in ROUTERS.items():
        with open(expected_file, "r") as f:
            expected_cfg = f.read().strip()

        res = subprocess.run(
            f"gcloud compute ssh {instance} --zone=us-central1-a --tunnel-through-iap --command=\"sudo cat /etc/ibn-router/running-config.cfg\"",
            shell=True, capture_output=True, text=True
        )
        running_cfg = res.stdout.strip()

        if running_cfg == expected_cfg:
            print(f"[ASSURANCE-LOOP] {instance} ({vendor.upper()}): IN-SYNC (No Intent Drift)")
            publish_telemetry({"timestamp": str(datetime.datetime.utcnow()), "device": instance, "status": "IN_SYNC"})
        else:
            print(f"[DRIFT-ALERT] Drift detected on {instance}! Auto-remediating...")
            subprocess.run(
                f"gcloud compute ssh {instance} --zone=us-central1-a --tunnel-through-iap --command=\"sudo tee /etc/ibn-router/running-config.cfg > /dev/null\" < {expected_file}",
                shell=True, check=True
            )
            print(f"[SELF-HEALED] Restored intended configuration on {instance}!")
            publish_telemetry({"timestamp": str(datetime.datetime.utcnow()), "device": instance, "status": "REMEDIATED"})

if __name__ == "__main__":
    verify_and_heal()

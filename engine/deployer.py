import subprocess

ROUTERS = {
    "cisco": "cisco-router-mock",
    "arista": "arista-router-mock"
}

def push_config(vendor, instance, cfg_file):
    print(f"[GITOPS-DEPLOY] Pushing {cfg_file} to {instance} ({vendor.upper()})...")
    cmd = (
        f"gcloud compute ssh {instance} --zone=us-central1-a --tunnel-through-iap "
        f"--command=\"sudo mkdir -p /etc/ibn-router && sudo tee /etc/ibn-router/running-config.cfg > /dev/null\" < {cfg_file}"
    )
    subprocess.run(cmd, shell=True, check=True)
    print(f"[GITOPS-DEPLOY] Successfully applied config on {instance}!")

if __name__ == "__main__":
    push_config("cisco", ROUTERS["cisco"], "compiled-configs/cisco/isolate-block-a-from-b.cfg")
    push_config("arista", ROUTERS["arista"], "compiled-configs/arista/isolate-block-a-from-b.cfg")

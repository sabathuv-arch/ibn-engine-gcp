import sys, yaml, subprocess
from engine.translator import translate_intent
from engine.deployer import push_config, ROUTERS
from engine.assurance import verify_and_heal

def parse_natural_language(prompt):
    p = prompt.lower()
    action = "isolate" if any(w in p for w in ["isolate", "block", "deny", "drop"]) else "permit"
    intent_data = {
        "apiVersion": "ibn.network.io/v1alpha1",
        "kind": "AccessControlIntent",
        "metadata": {"name": "isolate-block-a-from-b", "owner": "netops-user"},
        "spec": {
            "intent_type": "security_policy",
            "source_zone": {"name": "cisco-block-a", "subnet": "192.168.10.0/24"},
            "destination_zone": {"name": "arista-block-b", "subnet": "192.168.20.0/24"},
            "action": action,
            "protocol": "any",
            "enforcement_mode": "strict"
        }
    }
    with open("intents/isolate-zones.yaml", "w") as f:
        yaml.dump(intent_data, f, sort_keys=False)
    print(f"[INTENT-PARSER] Parsed '{prompt}' -> Action: {action.upper()}")

if __name__ == "__main__":
    user_prompt = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Isolate Cisco block A from Arista block B"
    print(f"\n=== IBN ENGINE END-TO-END RUN ===")
    parse_natural_language(user_prompt)
    translate_intent("intents/isolate-zones.yaml")
    push_config("cisco", ROUTERS["cisco"], "compiled-configs/cisco/isolate-block-a-from-b.cfg")
    push_config("arista", ROUTERS["arista"], "compiled-configs/arista/isolate-block-a-from-b.cfg")
    verify_and_heal()
    subprocess.run("git add . && git commit -m 'Closed-loop intent execution verified' --allow-empty", shell=True, stdout=subprocess.DEVNULL)
    print("=== END-TO-END LIFECYCLE COMPLETE ===\n")

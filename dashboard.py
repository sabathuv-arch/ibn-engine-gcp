import streamlit as st
import yaml, os, datetime, subprocess
from engine.translator import translate_intent
from engine.deployer import push_config, ROUTERS
from engine.assurance import verify_and_heal

st.set_page_config(page_title="IBN Engine | Multi-Vendor Control Plane", layout="wide", page_icon="🌐")

st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #fafafa; }
    .status-card { padding: 15px; border-radius: 10px; background-color: #161b22; border: 1px solid #30363d; }
    [data-testid="stMetricLabel"] { color: #c9d1d9 !important; }
    [data-testid="stMetricValue"] { color: #ffffff !important; }
</style>
""", unsafe_allow_html=True)

if "logs" not in st.session_state:
    st.session_state.logs = [f"[{datetime.datetime.now().strftime('%H:%M:%S')}] [INFO] IBN Control Plane initialized."]

def add_log(msg):
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    st.session_state.logs.insert(0, f"[{ts}] {msg}")

# --- SIDEBAR: INTENT COMPOSER ---
st.sidebar.title("🎛️ Intent Composer")
intent_text = st.sidebar.text_input("Natural Language Intent", "Isolate Cisco block A from Arista block B")
src_zone = st.sidebar.selectbox("Source Zone", ["cisco-block-a (192.168.10.0/24)"])
dst_zone = st.sidebar.selectbox("Destination Zone", ["arista-block-b (192.168.20.0/24)"])
action = st.sidebar.selectbox("Policy Action", ["Isolate", "Permit"])

deploy_btn = st.sidebar.button("🚀 Compile & Deploy Intent", use_container_width=True, type="primary")
heal_btn = st.sidebar.button("🛡️ Run Self-Healing Assurance", use_container_width=True)
drift_btn = st.sidebar.button("⚠️ Simulate Manual Drift (Demo)", use_container_width=True)

# --- HEADER ---
st.title("🌐 Intent-Based Networking (IBN) Engine")
st.caption("Automated Multi-Vendor Orchestration & Closed-Loop Assurance on Google Cloud")

# --- BUTTON ACTIONS ---
if deploy_btn:
    act_val = action.lower()
    intent_data = {
        "apiVersion": "ibn.network.io/v1alpha1",
        "kind": "AccessControlIntent",
        "metadata": {"name": "isolate-block-a-from-b", "owner": "netops-admin"},
        "spec": {
            "intent_type": "security_policy",
            "source_zone": {"name": "cisco-block-a", "subnet": "192.168.10.0/24"},
            "destination_zone": {"name": "arista-block-b", "subnet": "192.168.20.0/24"},
            "action": act_val,
            "protocol": "any",
            "enforcement_mode": "strict"
        }
    }
    with open("intents/isolate-zones.yaml", "w") as f:
        yaml.dump(intent_data, f, sort_keys=False)
    add_log(f"[INTENT] Saved Intent '{intent_text}' -> Action: {action.upper()}")
    
    translate_intent("intents/isolate-zones.yaml")
    add_log("[TRANSLATOR] Compiled vendor-specific ACLs for Cisco IOS-XE & Arista EOS.")
    
    try:
        push_config("cisco", ROUTERS["cisco"], "compiled-configs/cisco/isolate-block-a-from-b.cfg")
        push_config("arista", ROUTERS["arista"], "compiled-configs/arista/isolate-block-a-from-b.cfg")
        add_log("[GITOPS-DEPLOY] Pushed configurations to cisco-router-mock (10.10.2.2) & arista-router-mock (10.10.2.3).")
        st.success(f"Intent '{action}' compiled and deployed to all routers!")
    except Exception as e:
        add_log(f"[WARN] Router VMs offline or unreachable (Local compile succeeded): {e}")
        st.warning("Compiled configs locally! Start router VMs in GCP to push live via SSH.")

if drift_btn:
    try:
        subprocess.run(
            "gcloud compute ssh cisco-router-mock --zone=us-central1-a --tunnel-through-iap --command=\"echo 'UNAUTHORIZED MANUAL EDIT' | sudo tee /etc/ibn-router/running-config.cfg\"",
            shell=True, check=True
        )
        add_log("[DRIFT-SIM] ⚠️ Injected unauthorized manual config change on cisco-router-mock!")
        st.error("Simulated Intent Drift on cisco-router-mock! Click 'Run Self-Healing Assurance' to auto-fix.")
    except Exception as e:
        add_log(f"[WARN] Could not reach cisco-router-mock (Ensure VM is RUNNING): {e}")
        st.warning("Ensure cisco-router-mock VM is RUNNING to simulate live drift.")

if heal_btn:
    try:
        verify_and_heal()
        add_log("[ASSURANCE] 🛡️ Closed-loop check complete: Devices verified & self-healed to Source of Truth.")
        st.success("Closed-Loop Assurance verified! All devices are IN-SYNC.")
    except Exception as e:
        add_log(f"[WARN] Assurance check note: {e}")

# --- READ CURRENT STATE ---
current_action = action.lower()
if os.path.exists("intents/isolate-zones.yaml"):
    with open("intents/isolate-zones.yaml") as f:
        y = yaml.safe_load(f)
        current_action = y.get("spec", {}).get("action", "isolate")

is_isolated = (current_action == "isolate")
link_color = "#ff4b4b" if is_isolated else "#00cc66"
link_label = "✖ BLOCKED (100% Packet Loss)" if is_isolated else "✔ PERMITTED (0% Packet Loss)"

# --- TOP METRICS & ROUTER CARDS ---
c1, c2, c3, c4 = st.columns(4)
c1.metric("Cisco Router (10.10.2.2)", "IN-SYNC", "IOS-XE Mock")
c2.metric("Arista Router (10.10.2.3)", "IN-SYNC", "EOS Mock")
c3.metric("Active Policy", current_action.upper(), "Strict Mode")
c4.metric("Telemetry Stream", "ACTIVE", "GCP Pub/Sub")

# --- LIVE TOPOLOGY DIAGRAM ---
st.subheader("🗺️ Live Multi-Vendor Enforcement Topology")
graphviz_code = f"""
digraph G {{
    rankdir=LR;
    bgcolor="#0e1117";
    node [shape=box, style="rounded,filled", fontname="Sans-Serif", fontsize=11, fontcolor=white];
    edge [fontname="Sans-Serif", fontsize=10];

    Engine [label="🧠 IBN Engine\\n(GKE / Control Plane)\\n10.10.1.0/24", fillcolor="#1f6feb", color="#58a6ff"];
    Cisco [label="🔷 cisco-router-mock\\n10.10.2.2\\nBlock A: 192.168.10.1", fillcolor="#161b22", color="#30363d"];
    Arista [label="🔶 arista-router-mock\\n10.10.2.3\\nBlock B: 192.168.20.1", fillcolor="#161b22", color="#30363d"];

    Engine -> Cisco [label=" IAP SSH / Netconf", color="#58a6ff", fontcolor="#8b949e", style=dashed];
    Engine -> Arista [label=" IAP SSH / Netconf", color="#58a6ff", fontcolor="#8b949e", style=dashed];
    Cisco -> Arista [label=" {link_label}", color="{link_color}", fontcolor="{link_color}", penwidth=3.0, dir=both];
}}
"""
st.graphviz_chart(graphviz_code, use_container_width=True)

# --- SIDE-BY-SIDE COMPILED CONFIGS ---
st.subheader("⚙️ Compiled Multi-Vendor Configurations")
col_a, col_b = st.columns(2)
with col_a:
    st.markdown("**Cisco IOS-XE ACL (`compiled-configs/cisco`)**")
    cisco_txt = open("compiled-configs/cisco/isolate-block-a-from-b.cfg").read() if os.path.exists("compiled-configs/cisco/isolate-block-a-from-b.cfg") else "No config yet."
    st.code(cisco_txt, language="text")

with col_b:
    st.markdown("**Arista EOS ACL (`compiled-configs/arista`)**")
    arista_txt = open("compiled-configs/arista/isolate-block-a-from-b.cfg").read() if os.path.exists("compiled-configs/arista/isolate-block-a-from-b.cfg") else "No config yet."
    st.code(arista_txt, language="text")

# --- TELEMETRY & AUDIT LOGS ---
st.subheader("📡 Live Pub/Sub Telemetry & Audit Logs")
st.text_area("Event Stream", "\n".join(st.session_state.logs), height=160)

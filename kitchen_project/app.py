"""Dark-mode telemetry UI for the distributed MPI kitchen."""

import json
import socket
import threading
import time
import xmlrpc.client

import pandas as pd
import streamlit as st

from menu import HOST, MAX_QUANTITY, MENU, RPC_PORT, STATUS_PORT

st.set_page_config(page_title="Distributed Kitchen · MPI", page_icon="🍳", layout="wide")


class StatusListener:
    """Background thread that reads status lines from the TCP socket."""

    def __init__(self):
        self.state = None
        self.updated = 0.0
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        while True:
            try:
                with socket.create_connection((HOST, STATUS_PORT), timeout=5) as s:
                    with s.makefile("r", encoding="utf-8") as lines:
                        for line in lines:
                            self.state = json.loads(line)
                            self.updated = time.time()
            except (OSError, ValueError):
                pass
            time.sleep(1)

    def online(self):
        return time.time() - self.updated < 3


@st.cache_resource
def get_listener():
    return StatusListener()


def ask_server(function, *args):
    """Call a function on the kitchen server using XML-RPC."""
    try:
        with xmlrpc.client.ServerProxy(f"http://{HOST}:{RPC_PORT}") as server:
            return getattr(server, function)(*args)
    except OSError:
        return False, "Kitchen server is not running. Start it with: python main.py"


def show(result):
    ok, message = result
    (st.success if ok else st.error)(message)


def call_server(function, *args):
    show(ask_server(function, *args))


listener = get_listener()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

:root {
  --bg: #f1f5f9;
  --surface: #ffffff;
  --surface-2: #f8fafc;
  --border: #cbd5e1;
  --text: #0f172a;
  --muted: #475569;
  --accent: #2563eb;
  --accent-dark: #1d4ed8;
  --amber: #d97706;
  --amber-dim: #fef3c7;
  --emerald: #059669;
  --emerald-dim: #d1fae5;
  --red: #dc2626;
  --red-dim: #fee2e2;
}

html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  font-family: "Plus Jakarta Sans", sans-serif;
  background-color: var(--bg) !important;
  color: var(--text) !important;
}

[data-testid="stHeader"] {
  background: transparent !important;
}
[data-testid="stToolbar"] {
  display: none;
}

.block-container {
  max-width: 1480px;
  padding: 1.2rem 2.2rem 3rem 2.2rem;
}

[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] strong,
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label {
  color: var(--text) !important;
  font-size: 16px !important;
}

/* Topbar */
.kds-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 22px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05);
  margin-bottom: 20px;
}
.kds-brand {
  display: flex;
  align-items: center;
  gap: 14px;
}
.kds-logo {
  width: 46px;
  height: 46px;
  border-radius: 12px;
  background: linear-gradient(135deg, #2563eb, #1d4ed8);
  display: grid;
  place-items: center;
  font-size: 22px;
  box-shadow: 0 6px 16px rgba(37, 99, 235, 0.25);
}
.kds-title {
  font-size: 24px;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: #0f172a;
}
.kds-sub {
  font-family: "JetBrains Mono", monospace;
  font-size: 12px;
  font-weight: 700;
  color: var(--accent);
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 999px;
  font-family: "JetBrains Mono", monospace;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  background: var(--emerald-dim);
  color: #065f46;
  border: 1px solid #6ee7b7;
}
.status-badge.offline {
  background: var(--red-dim);
  color: #991b1b;
  border-color: #fca5a5;
}
.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: currentColor;
}

/* Containers */
[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--surface) !important;
  border: 1px solid var(--border) !important;
  border-radius: 16px !important;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
  padding: 8px 10px !important;
}

.panel-heading {
  font-family: "JetBrains Mono", monospace;
  font-size: 13px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--accent);
  margin-bottom: 10px;
}

/* Metrics */
[data-testid="stMetric"] {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 16px 18px;
  box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
}
[data-testid="stMetricLabel"] p {
  font-family: "JetBrains Mono", monospace !important;
  font-size: 13px !important;
  font-weight: 700 !important;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muted) !important;
}
[data-testid="stMetricValue"] {
  font-family: "JetBrains Mono", monospace !important;
  font-size: 34px !important;
  font-weight: 700 !important;
  color: #0f172a !important;
}

/* Chef nodes */
.chef-node {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 16px;
  min-height: 114px;
  box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
}
.chef-node.cooking {
  background: #fffbeb;
  border: 1.5px solid #f59e0b;
}
.chef-node-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}
.chef-rank {
  font-family: "JetBrains Mono", monospace;
  font-size: 14px;
  font-weight: 700;
  color: #0f172a;
}
.chef-pill {
  font-family: "JetBrains Mono", monospace;
  font-size: 11px;
  font-weight: 700;
  padding: 4px 9px;
  border-radius: 6px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  background: var(--emerald-dim);
  color: #065f46;
}
.chef-node.cooking .chef-pill {
  background: var(--amber-dim);
  color: #92400e;
}
.chef-task {
  font-size: 16px;
  font-weight: 700;
  color: #0f172a;
  margin-top: 6px;
}
.chef-idle {
  font-size: 14px;
  color: var(--muted);
  margin-top: 6px;
}

/* Inputs & Buttons */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-baseweb="select"] > div {
  background: var(--surface-2) !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
  color: var(--text) !important;
  font-size: 15px !important;
}
button[kind="secondary"] {
  background: var(--surface-2) !important;
  border: 1px solid var(--border) !important;
  color: var(--text) !important;
  border-radius: 10px !important;
  font-weight: 700 !important;
}
button[kind="secondary"]:hover {
  border-color: var(--accent) !important;
  color: var(--accent) !important;
}
button[kind="primary"] {
  background: linear-gradient(135deg, #2563eb, #1d4ed8) !important;
  border: none !important;
  color: #ffffff !important;
  border-radius: 10px !important;
  font-weight: 700 !important;
}
button[kind="primary"] p,
button[kind="primary"] span {
  color: #ffffff !important;
}

.arch-note {
  background: #eff6ff;
  border-left: 4px solid var(--accent);
  border-radius: 8px;
  padding: 12px 14px;
  font-size: 14px;
  line-height: 1.5;
  color: #1e293b;
  margin-bottom: 12px;
}

[data-testid="stDataFrame"] {
  border: 1px solid var(--border);
  border-radius: 12px;
  overflow: hidden;
  background: var(--surface);
}
</style>
""", unsafe_allow_html=True)

is_online = listener.online()
badge_cls = "status-badge" if is_online else "status-badge offline"
badge_txt = "MPI CLUSTER ONLINE" if is_online else "CLUSTER OFFLINE"

st.markdown(f"""
<div class="kds-topbar">
  <div class="kds-brand">
    <div class="kds-logo">🍳</div>
    <div>
      <div class="kds-title">Distributed Kitchen</div>
      <div class="kds-sub">MPI Worker Pool · XML-RPC · TCP Telemetry</div>
    </div>
  </div>
  <div class="{badge_cls}"><span class="status-dot"></span><span>{badge_txt}</span></div>
</div>
""", unsafe_allow_html=True)

main_col, side_col = st.columns([3.0, 1.05], gap="large")

with side_col:
    with st.container(border=True):
        st.markdown('<div class="panel-heading">Dispatch Order</div>', unsafe_allow_html=True)
        with st.form("order_form", clear_on_submit=True):
            customer = st.text_input("Customer name", placeholder="e.g. Ali")
            dish = st.selectbox("Dish", list(MENU), format_func=lambda d: f"{d} ({MENU[d]}s)")
            quantity = st.number_input("Quantity", 1, MAX_QUANTITY, 1)
            submitted = st.form_submit_button("Place Order", type="primary", use_container_width=True)
        if submitted:
            call_server("place_order", customer, dish, int(quantity))

        st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)
        if st.button("Load 6 Sample Orders", use_container_width=True):
            samples = [("Ali", "Pizza"), ("Sara", "Burger"), ("Ahmed", "Biryani"),
                       ("Hina", "Pasta"), ("Bilal", "Sandwich"), ("Zara", "Fries")]
            last_result = (True, "")
            for name, item in samples:
                last_result = ask_server("place_order", name, item, 1)
                if not last_result[0]:
                    break
            show((True, "Six sample orders dispatched.") if last_result[0] else last_result)

        if st.button("Clear Completed", use_container_width=True):
            call_server("clear_orders")

    with st.container(border=True):
        st.markdown('<div class="panel-heading">Benchmark Suite</div>', unsafe_allow_html=True)
        st.markdown("""
<div class="arch-note">
  Rank 0 dispatches orders to MPI chef ranks via non-blocking probes, while XML-RPC ingests orders and TCP streams live state.
</div>
""", unsafe_allow_html=True)
        if st.button("Run Performance Test", type="primary", use_container_width=True):
            call_server("start_benchmark")

with main_col:
    @st.fragment(run_every=0.5)
    def live_dashboard():
        state = listener.state
        if state is None or not listener.online():
            st.warning("Kitchen server is offline. Run `python main.py` in your terminal to start the MPI cluster.")
            return

        orders = state["orders"]
        counts = {s: sum(o["status"] == s for o in orders) for s in ("Waiting", "Cooking", "Ready")}

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Waiting", counts["Waiting"])
        m2.metric("Cooking", counts["Cooking"])
        m3.metric("Ready", counts["Ready"])
        m4.metric("Last Batch", f"{state['batch_time']}s" if state["batch_time"] else "—")

        st.markdown('<div class="panel-heading" style="margin-top:18px;">Chef Worker Nodes</div>', unsafe_allow_html=True)
        chefs = state["chefs"]
        for start in range(0, len(chefs), 4):
            row = st.columns(4)
            for col, chef in zip(row, chefs[start:start + 4]):
                active = bool(chef["order"])
                node_cls = "chef-node cooking" if active else "chef-node"
                pill_txt = "COOKING" if active else ("TESTING" if state["testing"] else "IDLE")
                body_html = (
                    f'<div class="chef-task">{chef["order"]}</div>'
                    if active else '<div class="chef-idle">Awaiting assignment</div>'
                )
                with col:
                    st.markdown(
                        f'<div class="{node_cls}">'
                        f'<div class="chef-node-top">'
                        f'<span class="chef-rank">RANK {chef["chef"]}</span>'
                        f'<span class="chef-pill">{pill_txt}</span>'
                        f'</div>{body_html}</div>',
                        unsafe_allow_html=True,
                    )

        st.markdown('<div class="panel-heading" style="margin-top:20px;">Order Queue</div>', unsafe_allow_html=True)
        if orders:
            table = pd.DataFrame([{
                "Order": f"#{o['id']}",
                "Customer": o["customer"],
                "Dish": o["dish"],
                "Qty": o["quantity"],
                "Worker": f"Rank {o['chef']}" if o["chef"] else "—",
                "Status": o["status"],
            } for o in reversed(orders)])
            st.dataframe(table, hide_index=True, width="stretch")
        else:
            st.info("Queue is empty. Dispatch an order or load sample orders from the right panel.")

    live_dashboard()

    @st.fragment(run_every=1)
    def performance_panel():
        state = listener.state
        if state is None or not listener.online():
            return
        if state["testing"]:
            n = state["testing_chefs"]
            st.info(f"Running benchmark with {n} chef(s)..." if n else "Preparing benchmark...")
        results = state["results"]
        if not results:
            return

        base = results[0]["seconds"]
        table = pd.DataFrame([{
            "Chefs": str(r["chefs"]),
            "Time (s)": r["seconds"],
            "Speedup": round(base / r["seconds"], 2),
            "Efficiency": f"{round(100 * base / r['seconds'] / r['chefs'])}%",
        } for r in results])

        st.markdown('<div class="panel-heading" style="margin-top:20px;">Scaling & Speedup</div>', unsafe_allow_html=True)
        chart_col, data_col = st.columns([1.25, 1])
        chart_col.bar_chart(table, x="Chefs", y="Time (s)", height=220)
        data_col.dataframe(table, hide_index=True, width="stretch")

    performance_panel()

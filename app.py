import sys
import numpy as np
import matplotlib.pyplot as plt
import streamlit as st

# ==========================================
# 1. PAGE CONFIGURATION & SCADA DARK THEME
# ==========================================
st.set_page_config(
    page_title="SLD ENGINE | Transformer Monitoring & Protection",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom SCADA CSS Styling matching the reference image palette
st.markdown("""
<style>
    /* Dark background for entire app */
    .stApp {
        background-color: #0b1d28;
        color: #e0f2fe;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    
    /* Header Bar */
    .scada-header {
        background: linear-gradient(90deg, #0f2a3a 0%, #163a50 100%);
        padding: 12px 25px;
        border-radius: 6px;
        border-bottom: 2px solid #00d2ff;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 20px;
    }
    .scada-title {
        color: #ffffff;
        font-size: 24px;
        font-weight: 700;
        letter-spacing: 1px;
    }
    .scada-badge {
        background-color: #122b3d;
        border: 1px solid #00d2ff;
        color: #00d2ff;
        padding: 4px 12px;
        border-radius: 4px;
        font-weight: 600;
        font-size: 14px;
    }
    
    /* SCADA Card Panels */
    .scada-card {
        background-color: #122b3d;
        border: 1px solid #1f4860;
        border-radius: 8px;
        padding: 18px;
        margin-bottom: 15px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
    }
    .scada-card-header {
        color: #00d2ff;
        font-size: 16px;
        font-weight: 700;
        border-bottom: 1px solid #1f4860;
        padding-bottom: 8px;
        margin-bottom: 12px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    /* Telemetry Display Boxes */
    .telemetry-box {
        background-color: #091722;
        border: 1px solid #00d2ff;
        border-radius: 4px;
        padding: 10px;
        text-align: center;
        margin-bottom: 8px;
    }
    .telemetry-label {
        color: #94a3b8;
        font-size: 11px;
        text-transform: uppercase;
    }
    .telemetry-value {
        color: #38bdf8;
        font-size: 20px;
        font-weight: 700;
        font-family: 'Courier New', Courier, monospace;
    }
    
    /* Alarm Dots */
    .alarm-dot {
        height: 12px;
        width: 12px;
        border-radius: 50%;
        display: inline-block;
        margin-right: 8px;
    }
    .dot-green { background-color: #22c55e; box-shadow: 0 0 8px #22c55e; }
    .dot-red { background-color: #ef4444; box-shadow: 0 0 8px #ef4444; }
    .dot-yellow { background-color: #eab308; box-shadow: 0 0 8px #eab308; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. CORE PROTECTION MATH FUNCTIONS
# ==========================================

def recommend_rating(I_load, safety_factor, standard_ratings):
    """Req 1: Selects smallest standard rating >= I_load * safety_factor."""
    required_rating = I_load * safety_factor
    candidates = [r for r in standard_ratings if r >= required_rating]
    return min(candidates) if candidates else None

def trip_time(I, I_pickup, k):
    """Req 2: Inverse-time characteristic formula t = k / ((I / I_pickup) - 1)."""
    if I_pickup <= 0 or I <= I_pickup:
        return np.inf
    ratio = I / I_pickup
    return k / (ratio - 1)

# ==========================================
# 3. TOP SCADA HEADER BAR
# ==========================================

st.markdown("""
<div class="scada-header">
    <div class="scada-title">⚡ SLD ENGINE | Transformer Monitoring & Protection</div>
    <div>
        <span class="scada-badge">FREQ: 60 Hz</span>
        <span class="scada-badge">TOTAL POWER: 10,000 kW</span>
        <span class="scada-badge">USER: Mualtry (Admin)</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 4. SIDEBAR CONTROLS (FEEDS THE ENGINE)
# ==========================================

st.sidebar.header("🎛️ SCADA Control Panel")

# Lab Assignment Feeder Parameters
I_load = st.sidebar.slider("Feeder Load Current (I_load) [A]", 10, 200, 85, step=5)
safety_factor = st.sidebar.slider("Safety Factor (SF)", 1.00, 2.00, 1.25, step=0.05)
I_fault_assigned = st.sidebar.number_input("Available Fault Current (I_fault) [A]", 50, 5000, 600, step=50)

st.sidebar.markdown("---")
st.sidebar.header("⚙️ Protection Device Settings")
k_fuse = st.sidebar.slider("Downstream Fuse Constant (k_fuse)", 1.0, 20.0, 8.0, step=0.5)
breaker_mult = st.sidebar.slider("Breaker Pickup Multiplier", 1.1, 3.0, 2.0, step=0.1)
k_breaker = st.sidebar.slider("Upstream Breaker Constant (k_breaker)", 1.0, 3.0, 15.0, step=0.5)

st.sidebar.markdown("---")
st.sidebar.header("🌡️ Transformer Environment")
core_temp = st.sidebar.slider("Core Temperature (°C)", 20, 120, 65)
stray_field = st.sidebar.slider("Stray Field Density (µT)", 0, 100, 25)

# Standard Fuse Ratings Catalog
standard_fuse_ratings = [15, 20, 30, 40, 60, 100, 150, 200]

# Perform Protection Calculations
fuse_rating = recommend_rating(I_load, safety_factor, standard_fuse_ratings)
breaker_pickup = fuse_rating * breaker_mult if fuse_rating else 0

t_fuse = trip_time(I_fault_assigned, I_pickup=fuse_rating, k=k_fuse) if fuse_rating else np.inf
t_breaker = trip_time(I_fault_assigned, I_pickup=breaker_pickup, k=k_breaker) if fuse_rating else np.inf

is_coordinated = (t_fuse < t_breaker) and not np.isinf(t_fuse)
margin = t_breaker - t_fuse if is_coordinated else 0.0

# ==========================================
# 5. DASHBOARD LAYOUT (SCADA DASHBOARD GRID)
# ==========================================

top_col1, top_col2, top_col3, top_col4 = st.columns(4)

with top_col1:
    st.markdown(f"""
    <div class="telemetry-box">
        <div class="telemetry-label">Load Current / Safety Threshold</div>
        <div class="telemetry-value">{I_load} A / {I_load * safety_factor:.1f} A</div>
    </div>
    """, unsafe_allow_html=True)

with top_col2:
    st.markdown(f"""
    <div class="telemetry-box">
        <div class="telemetry-label">Recommended Fuse Rating</div>
        <div class="telemetry-value" style="color: #00d2ff;">{fuse_rating} A</div>
    </div>
    """, unsafe_allow_html=True)

with top_col3:
    st.markdown(f"""
    <div class="telemetry-box">
        <div class="telemetry-label">Downstream Fuse Trip Time</div>
        <div class="telemetry-value" style="color: #38bdf8;">{t_fuse:.3f} s</div>
    </div>
    """, unsafe_allow_html=True)

with top_col4:
    st.markdown(f"""
    <div class="telemetry-box">
        <div class="telemetry-label">Upstream Breaker Trip Time</div>
        <div class="telemetry-value" style="color: #f97316;">{t_breaker:.3f} s</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Main Grid: Left Panel (Log-Log Trend Plot) & Right Panel (SCADA Telemetry & Report)
main_left, main_right = st.columns([1.4, 1])

with main_left:
    st.markdown('<div class="scada-card">', unsafe_allow_html=True)
    st.markdown('<div class="scada-card-header">📈 Protective Device Coordination Curve (Log-Log TCC)</div>', unsafe_allow_html=True)
    
    if fuse_rating:
        # Generate Log-Log Data
        I_range = np.linspace(fuse_rating * 1.05, max(fuse_rating * 20, I_fault_assigned * 1.3), 500)
        tf_range = [trip_time(i, I_pickup=fuse_rating, k=k_fuse) for i in I_range]
        tb_range = [trip_time(i, I_pickup=breaker_pickup, k=k_breaker) for i in I_range]

        # Dark SCADA Matplotlib Plot
        fig, ax = plt.subplots(figsize=(8.5, 5.2))
        fig.patch.set_facecolor('#122b3d')
        ax.set_facecolor('#091722')

        # Curves
        ax.loglog(I_range, tf_range, label=f"Downstream Fuse ({fuse_rating}A, k={k_fuse})", color="#00d2ff", linewidth=2.5)
        ax.loglog(I_range, tb_range, label=f"Upstream Breaker ({breaker_pickup:.0f}A, k={k_breaker})", color="#f97316", linewidth=2.5)
        ax.axvline(x=I_fault_assigned, color='#ef4444', linestyle='--', linewidth=1.5, label=f"Assigned Fault ({I_fault_assigned}A)")

        # Styling
        ax.set_xlabel("Fault Current (A)", color="#e0f2fe", fontsize=10, fontweight="bold")
        ax.set_ylabel("Trip Time (s)", color="#e0f2fe", fontsize=10, fontweight="bold")
        ax.tick_params(colors="#94a3b8", which="both")
        ax.grid(True, which="both", linestyle=":", color="#1f4860", alpha=0.7)
        ax.legend(facecolor="#122b3d", edgecolor="#00d2ff", labelcolor="#e0f2fe")

        st.pyplot(fig)
    else:
        st.error("Invalid load settings. No standard rating covers the load demand.")
    st.markdown('</div>', unsafe_allow_html=True)

    # Operational Comparison Table (From UI image bottom left)
    st.markdown('<div class="scada-card">', unsafe_allow_html=True)
    st.markdown('<div class="scada-card-header">📊 Operational Transformer Branch Comparison</div>', unsafe_allow_html=True)
    
    table_data = [
        {"No.": "01", "Name": "UI-Type 01", "Voltage": "500 V", "Status": "Active", "Trip Time": f"{t_fuse:.2f} s"},
        {"No.": "02", "Name": "Primary 02", "Voltage": "229 V", "Status": "Active", "Trip Time": "15.00 s"},
        {"No.": "03", "Name": "Primary 03", "Voltage": "739 V", "Status": "Standby", "Trip Time": "N/A"},
        {"No.": "04", "Name": "Primary 04", "Voltage": "999 V", "Status": "Active", "Trip Time": "2.67 s"},
        {"No.": "05", "Name": "R-Core 05", "Voltage": "170 V", "Status": "Active", "Trip Time": "2.67 s"},
    ]
    st.table(table_data)
    st.markdown('</div>', unsafe_allow_html=True)

with main_right:
    # Alarm & Status Box (From UI middle right)
    st.markdown('<div class="scada-card">', unsafe_allow_html=True)
    st.markdown('<div class="scada-card-header">🚨 Alarm & Event Status Monitoring</div>', unsafe_allow_html=True)
    
    phase_alarm = core_temp > 90
    flux_alarm = stray_field > 70
    temp_alert = core_temp > 80
    
    st.markdown(f'<div><span class="alarm-dot {"dot-red" if phase_alarm else "dot-green"}"></span><strong>Phase Shift Alarm:</strong> {"🔴 TRIGGERED" if phase_alarm else "🟢 NORMAL"}</div>', unsafe_allow_html=True)
    st.markdown(f'<div style="margin-top: 8px;"><span class="alarm-dot {"dot-red" if flux_alarm else "dot-green"}"></span><strong>Flux Saturation Status:</strong> {"🔴 HIGH DENSITY" if flux_alarm else "🟢 NORMAL"}</div>', unsafe_allow_html=True)
    st.markdown(f'<div style="margin-top: 8px;"><span class="alarm-dot {"dot-yellow" if temp_alert else "dot-green"}"></span><strong>Temperature Alert:</strong> {"🟡 OVERHEAT WARNING" if temp_alert else "🟢 NORMAL"}</div>', unsafe_allow_html=True)
    st.markdown(f'<div style="margin-top: 8px;"><span class="alarm-dot {"dot-green" if is_coordinated else "dot-red"}"></span><strong>Device Selective Coordination:</strong> {"🟢 PASSED (Fuse Clears First)" if is_coordinated else "🔴 MIS-COORDINATED"}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # DRRM Laboratory Report Card
    st.markdown('<div class="scada-card">', unsafe_allow_html=True)
    st.markdown('<div class="scada-card-header">📝 DRRM-Aligned Design Justification</div>', unsafe_allow_html=True)
    
    st.markdown(f"""
    * **Barangay Feeder Scenario:** Serving emergency shelters and medical clinics ($I_{{\\text{{load}}}} = {I_load}\\text{{ A}}$).
    * **Safety Factor Choice (1.25):** Provides thermal headroom ($106.25\\text{{ A}}$ target threshold $\\rightarrow$ **{fuse_rating} A** selected fuse) to tolerate surge currents from flood pumps without false trips.
    * **Selective Fault Clearing:** At {I_fault_assigned} A fault, fuse trips in **{t_fuse:.3f} s** while upstream breaker trips in **{t_breaker:.3f} s** (Margin: **{margin:.3f} s**).
    * **DRRM Inclusive Design:** Isolates lateral faults locally to prevent widespread blackout, ensuring critical healthcare and evacuation centers retain continuous electrical service during severe disaster events.
    """)
    st.markdown('</div>', unsafe_allow_html=True)

# Launcher Fix
if __name__ == "__main__":
    if not st.runtime.exists():
        sys.argv = ["streamlit", "run", __file__]
        sys.exit(st.web.cli.main())
"""
PC Builder Pro - Streamlit UI (Enhanced Version)
A beautiful, modern interface for the PC Builder API.
"""

import streamlit as st
import sys
from pathlib import Path
import plotly.graph_objects as go
import networkx as nx
from typing import List, Dict, Any, Optional
import httpx
import json
import time

# Define API URL
API_URL = "http://localhost:8000"

# Page config
st.set_page_config(
    page_title="PC Builder Pro",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- ENHANCED CUSTOM CSS ---
st.markdown("""
<style>
    /* Import Google Font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    /* Global Styles */
    * {
        font-family: 'Inter', sans-serif;
    }
    
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        padding-left: 3rem;
        padding-right: 3rem;
    }
    
    /* Main header with gradient animation */
    .main-header {
        font-size: 3.5rem; 
        font-weight: 700; 
        text-align: center;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
        background-size: 200% 200%;
        -webkit-background-clip: text; 
        -webkit-text-fill-color: transparent;
        animation: gradient 3s ease infinite;
        padding-bottom: 1rem;
        letter-spacing: -1px;
    }
    
    @keyframes gradient {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    
    /* Enhanced container borders */
    [data-testid="stVerticalBlockBorderWrapper"] {
        border: 2px solid transparent;
        background: linear-gradient(white, white) padding-box,
                    linear-gradient(135deg, #667eea, #764ba2) border-box;
        border-radius: 1rem;
        padding: 1.5rem;
        box-shadow: 0 4px 6px -1px rgba(102, 126, 234, 0.1), 
                    0 2px 4px -1px rgba(118, 75, 162, 0.06);
        transition: all 0.3s ease;
    }
    
    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        box-shadow: 0 20px 25px -5px rgba(102, 126, 234, 0.15), 
                    0 10px 10px -5px rgba(118, 75, 162, 0.08);
        transform: translateY(-4px);
    }
    
    /* Component title styling */
    .component-title {
        font-size: 1.4rem;
        font-weight: 700;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    /* Stat styling */
    .stat-label {
        font-size: 0.7rem;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        font-weight: 600;
        margin-bottom: 0.25rem;
    }
    
    .stat-value {
        font-size: 1.25rem;
        font-weight: 700;
        color: #1e293b;
    }
    
    /* Info boxes */
    .info-box {
        background: linear-gradient(135deg, #667eea15, #764ba215);
        border-left: 4px solid #667eea;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    
    /* Button enhancements */
    .stButton > button {
        border-radius: 0.75rem;
        font-weight: 600;
        transition: all 0.3s ease;
        border: 2px solid transparent;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
    }
    
    /* Report status badges */
    .report-pass { 
        color: #10b981; 
        font-weight: bold; 
        font-size: 2rem;
        text-shadow: 0 2px 4px rgba(16, 185, 129, 0.3);
    }
    .report-warning { 
        color: #f59e0b; 
        font-weight: bold; 
        font-size: 2rem;
        text-shadow: 0 2px 4px rgba(245, 158, 11, 0.3);
    }
    .report-fail { 
        color: #ef4444; 
        font-weight: bold; 
        font-size: 2rem;
        text-shadow: 0 2px 4px rgba(239, 68, 68, 0.3);
    }
    
    /* Metrics enhancement */
    [data-testid="stMetricValue"] {
        font-size: 1.5rem;
        font-weight: 700;
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        font-weight: 600;
        font-size: 1.1rem;
    }
    
    /* Divider styling */
    hr {
        margin: 1.5rem 0;
        border: none;
        height: 1px;
        background: linear-gradient(90deg, transparent, #667eea, transparent);
    }
    
</style>
""", unsafe_allow_html=True)


# --- API Data Fetching Functions ---

def show_api_error(e, context=""):
    """Displays user-friendly API errors."""
    st.error(f"**⚠️ API Error:** Could not {context}. The server might be offline or a bad request was made.")
    with st.expander("🔍 Show technical details"):
        st.code(str(e))

def check_api_status() -> bool:
    """Check if the API is reachable."""
    try:
        response = httpx.get(f"{API_URL}/health", timeout=5.0)
        if response.status_code == 200:
            return True
        return False
    except (httpx.ConnectError, httpx.ReadTimeout):
        return False


@st.cache_data 
def fetch_component_list(component_type: str, filters: Optional[tuple] = None) -> List[Dict[str, Any]]:
    """Fetch a list of components from the API, with optional filters."""
    api_endpoint = f"{API_URL}/components/{component_type}"
    params = dict(filters) if filters else {}
    
    try:
        response = httpx.get(api_endpoint, params=params, timeout=10.0)
        response.raise_for_status() 
        return response.json()
    except httpx.RequestError as e:
        show_api_error(e, f"fetch {component_type}")
        return []

# --- Session State Initialization ---
if 'api_ready' not in st.session_state:
    st.session_state.api_ready = False 
if 'report' not in st.session_state:
    st.session_state.report = None
if 'build' not in st.session_state:
    st.session_state.build = None
if 'build_storage' not in st.session_state:
    st.session_state.build_storage = []

if 'selected_cpu' not in st.session_state:
    st.session_state.selected_cpu = None
if 'selected_mobo' not in st.session_state:
    st.session_state.selected_mobo = None
if 'selected_ram' not in st.session_state:
    st.session_state.selected_ram = None
if 'selected_cpu_cooler' not in st.session_state:
    st.session_state.selected_cpu_cooler = None
if 'selected_gpu' not in st.session_state:
    st.session_state.selected_gpu = None
if 'selected_case' not in st.session_state:
    st.session_state.selected_case = None
if 'selected_psu' not in st.session_state:
    st.session_state.selected_psu = None
    
# --- Session state for optimizer ---
if 'optimizer_task_id' not in st.session_state:
    st.session_state.optimizer_task_id = None
if 'optimized_build' not in st.session_state:
    st.session_state.optimized_build = None


# --- Enhanced Helper function to display stats ---
def display_stats(stats: Dict[str, str]):
    """Renders a grid of stats using native Streamlit components."""
    st.markdown("---")
    cols = st.columns(len(stats))
    
    for col, (label, value) in zip(cols, stats.items()):
        with col:
            st.markdown(f'<p class="stat-label">{label}</p>', unsafe_allow_html=True)
            st.markdown(f'<p class="stat-value">{value}</p>', unsafe_allow_html=True)


def render_header():
    """Render application header."""
    st.markdown('<h1 class="main-header">🖥️ PC Builder Pro</h1>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; color: #64748b; font-size: 1.1rem; margin-bottom: 2rem;">Build your dream PC with intelligent compatibility checking</p>', unsafe_allow_html=True)


# --- Component Graph ---
def create_component_graph(build: Dict[str, Any]) -> go.Figure:
    """Create network graph visualization of PC components."""
    G = nx.Graph()
    
    components = {
        "Motherboard": build['motherboard']['name'],
        "CPU": build['cpu']['name'],
        "CPU Cooler": build['cpu_cooler']['name'],
        "RAM": build['ram']['name'],
        "GPU": build['gpu']['name'] if build.get('gpu') else "None",
        "PSU": build['psu']['name'],
        "Case": build['case']['name'],
    }
    storage_nodes = {}
    for i, drive in enumerate(build.get('storage', [])):
        node_name = f"Storage {i+1}"
        storage_nodes[node_name] = drive['name']
        components[node_name] = drive['name']

    for comp_type, comp_name in components.items():
        if comp_name != "None":
            G.add_node(comp_type, label=f"{comp_type}\n{comp_name[:20]}...")
    
    connections = [
        ("Motherboard", "CPU"), ("Motherboard", "CPU Cooler"),
        ("Case", "CPU Cooler"), ("Motherboard", "RAM"),
        ("Motherboard", "GPU"), ("PSU", "GPU"),
        ("PSU", "Motherboard"), ("Case", "Motherboard"), ("Case", "GPU")
    ]
    for node_name in storage_nodes:
        connections.append(("Motherboard", node_name))
        connections.append(("PSU", node_name))

    for source, target in connections:
        if source in G.nodes and target in G.nodes:
            G.add_edge(source, target)
    
    pos = nx.spring_layout(G, k=2, iterations=50)
    
    edge_trace = []
    for edge in G.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        edge_trace.append(go.Scatter(
            x=[x0, x1, None], y=[y0, y1, None], mode='lines',
            line=dict(width=3, color='#cbd5e1'), hoverinfo='none', showlegend=False
        ))
    
    node_x, node_y, node_text, node_color = [], [], [], []
    colors = {
        "Motherboard": "#667eea", "CPU": "#f59e0b", "RAM": "#10b981",
        "GPU": "#ef4444", "PSU": "#8b5cf6", "Case": "#06b6d4", "CPU Cooler": "#9ca3af",
        "Storage 1": "#38a169", "Storage 2": "#38a169", "Storage 3": "#38a169"
    }
    
    for node in G.nodes():
        x, y = pos[node]
        node_x.append(x); node_y.append(y)
        node_text.append(f"{node}<br>{components[node]}")
        node_color.append(colors.get(node, "#6b7280"))
    
    node_trace = go.Scatter(
        x=node_x, y=node_y, mode='markers+text', hoverinfo='text',
        text=[n for n in G.nodes()], hovertext=node_text, textposition="top center",
        marker=dict(size=50, color=node_color, line=dict(width=3, color='white')),
        showlegend=False
    )
    
    fig = go.Figure(data=edge_trace + [node_trace])
    fig.update_layout(
        title=dict(text="Component Relationship Graph", font=dict(size=20, color="#1e293b")),
        showlegend=False, hovermode='closest',
        margin=dict(b=0, l=0, r=0, t=50),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=450, 
        plot_bgcolor='rgba(0,0,0,0)', 
        paper_bgcolor='rgba(0,0,0,0)'
    )
    return fig


# --- Callback functions to clear selections ---
def on_cpu_change():
    st.session_state.selected_mobo = None
    st.session_state.selected_ram = None
    st.session_state.selected_cpu_cooler = None
    st.session_state.selected_case = None
    st.session_state.selected_psu = None

def on_mobo_change():
    st.session_state.selected_ram = None
    st.session_state.selected_case = None

def on_case_change():
    st.session_state.selected_psu = None

def check_api_ready():
    if not st.session_state.api_ready:
        if not check_api_status(): 
            st.error(
                "**🔌 API Connection Failed**\n\n"
                "Could not connect to the FastAPI backend at `http://localhost:8000`.\n\n"
                "Please ensure the API is running with:\n"
                "```bash\n"
                "uvicorn app.main:app --reload\n"
                "```"
            )
            if st.button("🔄 Retry Connection", type="primary"):
                st.rerun()
            return False
        else:
            st.session_state.api_ready = True
            st.success("✅ Connected to API successfully!")
            time.sleep(0.5)
    return True

# --- RENDER FUNCTIONS FOR PAGES ---

def render_build_checker():
    """Render the main build checker page."""
    
    if not check_api_ready():
        st.stop()
    
    build_col, sidebar_col = st.columns([2.5, 1])
    
    with build_col:
        
        # --- Row 1: CPU, Motherboard ---
        r1_col1, r1_col2 = st.columns(2)
        with r1_col1:
            with st.container(border=True):
                st.markdown('<p class="component-title">🔴 CPU (Processor)</p>', unsafe_allow_html=True)
                
                cpu_list = fetch_component_list("cpus")
                cpu_options = {f"{c['name']} ({c['socket']})": c for c in cpu_list}
                
                selected_cpu_key = next((k for k, v in cpu_options.items() if v['id'] == st.session_state.selected_cpu['id']), None) if st.session_state.selected_cpu else None

                selected_cpu_name = st.selectbox(
                    "Choose CPU", 
                    cpu_options.keys(), 
                    index=list(cpu_options.keys()).index(selected_cpu_key) if selected_cpu_key else None,
                    placeholder="Select a CPU", 
                    key="cpu_select", 
                    label_visibility="collapsed",
                    on_change=on_cpu_change 
                )
                
                if selected_cpu_name:
                    st.session_state.selected_cpu = cpu_options[selected_cpu_name]
                    selected_cpu = st.session_state.selected_cpu
                    display_stats({
                        "Socket": selected_cpu['socket'],
                        "Cores": f"{selected_cpu['cores']}C / {selected_cpu['threads']}T",
                        "TDP": f"{selected_cpu['tdp']}W"
                    })
                else:
                    st.session_state.selected_cpu = None
                    st.info("👆 Select a CPU to begin building")
        
        with r1_col2:
            with st.container(border=True):
                st.markdown('<p class="component-title">🟢 Motherboard</p>', unsafe_allow_html=True)
                
                mobo_options = {}
                selected_cpu = st.session_state.selected_cpu
                if selected_cpu:
                    mobo_filters = (("socket", selected_cpu['socket']),)
                    mobo_list = fetch_component_list("motherboards", filters=mobo_filters)
                    mobo_options = {f"{mb['name']}": mb for mb in mobo_list}
                
                selected_mobo_key = next((k for k, v in mobo_options.items() if v['id'] == st.session_state.selected_mobo['id']), None) if st.session_state.selected_mobo else None

                selected_mobo_name = st.selectbox(
                    "Choose Motherboard", 
                    mobo_options.keys(), 
                    index=list(mobo_options.keys()).index(selected_mobo_key) if selected_mobo_key else None,
                    placeholder="Select a Motherboard", 
                    key="mobo_select", 
                    label_visibility="collapsed",
                    on_change=on_mobo_change,
                    disabled=not selected_cpu
                )
                
                if selected_mobo_name:
                    st.session_state.selected_mobo = mobo_options[selected_mobo_name]
                    selected_mobo = st.session_state.selected_mobo
                    display_stats({
                        "Form Factor": ", ".join(selected_mobo['form_factor']),
                        "RAM Type": ", ".join(selected_mobo['supported_ram_types']),
                        "M.2 Slots": str(selected_mobo['m2_slots'])
                    })
                else:
                    st.session_state.selected_mobo = None
                    if not selected_cpu:
                        st.info("⬅️ Select a CPU first")

        # --- Row 2: RAM, CPU Cooler ---
        r2_col1, r2_col2 = st.columns(2)
        with r2_col1:
            with st.container(border=True):
                st.markdown('<p class="component-title">🟡 RAM (Memory)</p>', unsafe_allow_html=True)
                
                ram_options = {}
                selected_mobo = st.session_state.selected_mobo
                if selected_mobo:
                    ram_type = selected_mobo['supported_ram_types'][0]
                    ram_filters = (("type", ram_type),)
                    ram_list = fetch_component_list("rams", filters=ram_filters)
                    ram_options = {f"{r['name']} ({r['capacity']}GB @ {r['speed']}MHz)": r for r in ram_list}

                selected_ram_key = next((k for k, v in ram_options.items() if v['id'] == st.session_state.selected_ram['id']), None) if st.session_state.selected_ram else None

                selected_ram_name = st.selectbox(
                    "Choose RAM",
                    ram_options.keys(), 
                    index=list(ram_options.keys()).index(selected_ram_key) if selected_ram_key else None,
                    placeholder="Select RAM", 
                    key="ram_select", 
                    label_visibility="collapsed",
                    disabled=not selected_mobo
                )
                
                if selected_ram_name:
                    st.session_state.selected_ram = ram_options[selected_ram_name]
                    selected_ram = st.session_state.selected_ram
                    display_stats({
                        "Capacity": f"{selected_ram['capacity']}GB",
                        "Speed": f"{selected_ram['speed']}MHz",
                        "Modules": f"{selected_ram['modules']}x {selected_ram['capacity'] // selected_ram['modules']}GB"
                    })
                else:
                    st.session_state.selected_ram = None
                    if not selected_mobo:
                        st.info("⬅️ Select a motherboard first")
        
        with r2_col2:
            with st.container(border=True):
                st.markdown('<p class="component-title">❄️ CPU Cooler</p>', unsafe_allow_html=True)
                
                cooler_options = {}
                selected_cpu = st.session_state.selected_cpu
                if selected_cpu:
                    cooler_filters = (("socket_support", selected_cpu['socket']),)
                    cooler_list = fetch_component_list("cpu_coolers", filters=cooler_filters)
                    cooler_options = {f"{c['name']} ({c['type']})": c for c in cooler_list}

                selected_cooler_key = next((k for k, v in cooler_options.items() if v['id'] == st.session_state.selected_cpu_cooler['id']), None) if st.session_state.selected_cpu_cooler else None

                selected_cooler_name = st.selectbox(
                    "Choose CPU Cooler",
                    cooler_options.keys(), 
                    index=list(cooler_options.keys()).index(selected_cooler_key) if selected_cooler_key else None,
                    placeholder="Select a CPU Cooler", 
                    key="cooler_select", 
                    label_visibility="collapsed",
                    disabled=not selected_cpu
                )

                if selected_cooler_name:
                    st.session_state.selected_cpu_cooler = cooler_options[selected_cooler_name]
                    selected_cpu_cooler = st.session_state.selected_cpu_cooler
                    stats = {
                        "Type": selected_cpu_cooler['type'],
                        "TDP Rating": f"{selected_cpu_cooler['tdp_rating']}W"
                    }
                    if selected_cpu_cooler['type'] == 'Air':
                        stats["Height"] = f"{selected_cpu_cooler['height']}mm"
                    else:
                        stats["Radiator"] = f"{selected_cpu_cooler['radiator_size']}mm"
                    display_stats(stats)
                else:
                    st.session_state.selected_cpu_cooler = None
                    if not selected_cpu:
                        st.info("⬅️ Select a CPU first")

        # --- Row 3: GPU, Case ---
        r3_col1, r3_col2 = st.columns(2)
        with r3_col1:
            with st.container(border=True):
                st.markdown('<p class="component-title">🔵 GPU (Graphics Card)</p>', unsafe_allow_html=True)
                include_gpu = st.checkbox("Include dedicated GPU", value=True, key="gpu_toggle")
                
                gpu_options = {}
                if include_gpu:
                    gpu_list = fetch_component_list("gpus")
                    gpu_options = {f"{g['name']} ({g['vram']}GB)": g for g in gpu_list}
                
                selected_gpu_key = next((k for k, v in gpu_options.items() if v['id'] == st.session_state.selected_gpu['id']), None) if st.session_state.selected_gpu else None

                selected_gpu_name = st.selectbox(
                    "Choose GPU", 
                    gpu_options.keys(), 
                    index=list(gpu_options.keys()).index(selected_gpu_key) if selected_gpu_key else None,
                    placeholder="Select a GPU", 
                    key="gpu_select", 
                    label_visibility="collapsed",
                    disabled=not include_gpu
                )
                
                if selected_gpu_name and include_gpu:
                    st.session_state.selected_gpu = gpu_options[selected_gpu_name]
                    selected_gpu = st.session_state.selected_gpu
                    
                    display_stats({
                        "VRAM": f"{selected_gpu['vram']}GB",
                        "Max Power": f"{selected_gpu['max_power_draw']}W", 
                        "Length": f"{selected_gpu['length_mm']}mm"
                    })
                    
                else:
                    st.session_state.selected_gpu = None
                    if include_gpu:
                        st.caption("Select a GPU above")
                    else:
                        st.info("💡 Using integrated graphics")
        
        with r3_col2:
            with st.container(border=True):
                st.markdown('<p class="component-title">⚪ Case</p>', unsafe_allow_html=True)
                
                case_options = {}
                selected_mobo = st.session_state.selected_mobo
                if selected_mobo:
                    mobo_ff = selected_mobo['form_factor'][0]
                    case_filters = (("motherboard_support", mobo_ff),)
                    case_list = fetch_component_list("cases", filters=case_filters)
                    case_options = {f"{c['name']}": c for c in case_list}
                
                selected_case_key = next((k for k, v in case_options.items() if v['id'] == st.session_state.selected_case['id']), None) if st.session_state.selected_case else None

                selected_case_name = st.selectbox(
                    "Choose Case",
                    case_options.keys(), 
                    index=list(case_options.keys()).index(selected_case_key) if selected_case_key else None,
                    placeholder="Select a Case", 
                    key="case_select", 
                    label_visibility="collapsed",
                    on_change=on_case_change,
                    disabled=not selected_mobo
                )
                
                if selected_case_name:
                    st.session_state.selected_case = case_options[selected_case_name]
                    selected_case = st.session_state.selected_case
                    display_stats({
                        "Max GPU": f"{selected_case['max_gpu_length']}mm",
                        "Max Cooler": f"{selected_case['max_cpu_cooler_height']}mm",
                        "PSU": ", ".join(selected_case['psu_support'])
                    })
                else:
                    st.session_state.selected_case = None
                    if not selected_mobo:
                        st.info("⬅️ Select a motherboard first")

        # --- Row 4: PSU, Storage ---
        r4_col1, r4_col2 = st.columns(2)
        with r4_col1:
            with st.container(border=True):
                st.markdown('<p class="component-title">🟣 PSU (Power Supply)</p>', unsafe_allow_html=True)
                
                psu_options = {}
                selected_case = st.session_state.selected_case
                if selected_case:
                    psu_ff = selected_case['psu_support'][0]
                    psu_filters = (("form_factor", psu_ff),)
                    psu_list = fetch_component_list("psus", filters=psu_filters)
                    psu_options = {f"{p['name']} ({p['wattage']}W)": p for p in psu_list}

                selected_psu_key = next((k for k, v in psu_options.items() if v['id'] == st.session_state.selected_psu['id']), None) if st.session_state.selected_psu else None

                selected_psu_name = st.selectbox(
                    "Choose PSU",
                    psu_options.keys(), 
                    index=list(psu_options.keys()).index(selected_psu_key) if selected_psu_key else None,
                    placeholder="Select a PSU", 
                    key="psu_select", 
                    label_visibility="collapsed",
                    disabled=not selected_case
                )
                
                if selected_psu_name:
                    st.session_state.selected_psu = psu_options[selected_psu_name]
                    selected_psu = st.session_state.selected_psu
                    display_stats({
                        "Wattage": f"{selected_psu['wattage']}W",
                        "Rating": selected_psu['efficiency_rating'],
                        "Form Factor": selected_psu['form_factor']
                    })
                else:
                    st.session_state.selected_psu = None
                    if not selected_case:
                        st.info("⬅️ Select a case first")
        
        with r4_col2:
            with st.container(border=True):
                st.markdown('<p class="component-title">💾 Storage (M.2 / SATA)</p>', unsafe_allow_html=True)
                
                storage_list = fetch_component_list("storage")
                storage_options = {f"{s['name']} ({s['type']})": s for s in storage_list}
                
                selected_drive_name = st.selectbox(
                    "Select a drive to add",
                    storage_options.keys(),
                    index=None,
                    placeholder="Select a drive",
                    label_visibility="collapsed",
                    disabled=not st.session_state.selected_mobo
                )
                
                add_drive_disabled = not selected_drive_name
                if st.button("➕ Add Drive", use_container_width=True, key="add_storage", disabled=add_drive_disabled, type="primary"):
                    if selected_drive_name:
                        st.session_state.build_storage.append(storage_options[selected_drive_name])
                        st.rerun() 
                
                st.markdown("---")
                
                st.write("**Added Drives:**")
                if not st.session_state.build_storage:
                    st.caption("No drives added yet")
                else:
                    for i, drive in enumerate(st.session_state.build_storage):
                        col1, col2 = st.columns([4, 1])
                        col1.write(f"• {drive['name']}")
                        if col2.button("🗑️", key=f"remove_{i}", help="Remove drive"):
                            st.session_state.build_storage.pop(i)
                            st.rerun()
                    
                    if st.button("🗑️ Clear All", use_container_width=True, type="secondary"):
                        st.session_state.build_storage = []
                        st.rerun()
    
    # --- Sidebar (Actions and Status) ---
    with sidebar_col:
        with st.container(border=True):
            st.markdown("### 🎯 Build Actions")
            
            # Show build progress
            required_components = [
                ("CPU", st.session_state.selected_cpu),
                ("Motherboard", st.session_state.selected_mobo),
                ("RAM", st.session_state.selected_ram),
                ("CPU Cooler", st.session_state.selected_cpu_cooler),
                ("Case", st.session_state.selected_case),
                ("PSU", st.session_state.selected_psu),
            ]
            
            completed = sum(1 for _, comp in required_components if comp is not None)
            total = len(required_components)
            progress = completed / total
            
            st.progress(progress)
            st.caption(f"✅ {completed}/{total} required components selected")
            
            st.markdown("---")
            
            use_llm = st.checkbox("🤖 Use AI Explanations", value=True)
            
            build_is_complete = all([comp for _, comp in required_components])
            
            if not build_is_complete and st.session_state.api_ready:
                st.warning("⚠️ Complete all required components")

            if st.button(
                "✅ Check Compatibility", 
                type="primary", 
                use_container_width=True, 
                disabled=not build_is_complete
            ):
                with st.spinner("🔍 Analyzing build..."):
                    
                    build_payload = {
                        "name": "Custom Build", 
                        "cpu": st.session_state.selected_cpu, 
                        "motherboard": st.session_state.selected_mobo,
                        "gpu": st.session_state.selected_gpu, 
                        "psu": st.session_state.selected_psu, 
                        "ram": st.session_state.selected_ram,
                        "case": st.session_state.selected_case, 
                        "cpu_cooler": st.session_state.selected_cpu_cooler, 
                        "storage": st.session_state.build_storage
                    }
                    
                    try:
                        api_endpoint = f"{API_URL}/check/build?use_llm={use_llm}"
                        
                        response = httpx.post(
                            api_endpoint, 
                            json=build_payload,
                            timeout=60.0 
                        )
                        response.raise_for_status() 
                        
                        st.session_state.report = response.json()
                        st.session_state.build = build_payload
                        st.success("✅ Analysis complete!")
                        time.sleep(0.5)
                        st.rerun()
                    
                    except httpx.HTTPStatusError as e:
                        st.error(f"**API Validation Error ({e.response.status_code})**")
                        with st.expander("🔍 Show details"):
                            try:
                                st.json(e.response.json())
                            except Exception:
                                st.error(f"Response: {e.response.text}")
                        st.session_state.report = None
                    except httpx.RequestError as e:
                        show_api_error(e, "check build")
                        st.session_state.report = None
            
            if st.button("🔄 Clear Build", use_container_width=True, type="secondary"):
                st.session_state.build_storage = []
                st.session_state.report = None
                st.session_state.build = None
                
                st.session_state.selected_cpu = None
                st.session_state.selected_mobo = None
                st.session_state.selected_ram = None
                st.session_state.selected_cpu_cooler = None
                st.session_state.selected_gpu = None
                st.session_state.selected_case = None
                st.session_state.selected_psu = None
                
                st.session_state.optimizer_task_id = None
                st.session_state.optimized_build = None

                st.rerun()

        # Show estimated total price
        if any([comp for _, comp in required_components]):
            with st.container(border=True):
                st.markdown("### 💰 Estimated Cost")
                total_price = 0
                
                if st.session_state.selected_cpu:
                    total_price += st.session_state.selected_cpu.get('price', 0)
                if st.session_state.selected_mobo:
                    total_price += st.session_state.selected_mobo.get('price', 0)
                if st.session_state.selected_ram:
                    total_price += st.session_state.selected_ram.get('price', 0)
                if st.session_state.selected_cpu_cooler:
                    total_price += st.session_state.selected_cpu_cooler.get('price', 0)
                if st.session_state.selected_gpu:
                    total_price += st.session_state.selected_gpu.get('price', 0)
                if st.session_state.selected_case:
                    total_price += st.session_state.selected_case.get('price', 0)
                if st.session_state.selected_psu:
                    total_price += st.session_state.selected_psu.get('price', 0)
                for drive in st.session_state.build_storage:
                    total_price += drive.get('price', 0)
                
                st.metric("Total", f"${total_price:.2f}")
    
    # --- Display results if available ---
    if st.session_state.report:
        st.markdown("---")
        render_compatibility_results(st.session_state.report, st.session_state.build)


def render_compatibility_results(report: Dict[str, Any], build: Dict[str, Any]):
    """Render compatibility check results from API JSON."""
    st.markdown("## 📋 Compatibility Report")
    
    status_map = {
        "pass": ("✅ COMPATIBLE", "report-pass"),
        "warnings": ("⚠️ COMPATIBLE WITH WARNINGS", "report-warning"),
        "fail": ("❌ INCOMPATIBLE", "report-fail")
    }
    status_text, status_class = status_map[report['overall_status']]
    st.markdown(f'<p class="{status_class}">{status_text}</p>', unsafe_allow_html=True)
    
    st.markdown(f'<div class="info-box"><strong>Summary:</strong> {report["summary"]}</div>', unsafe_allow_html=True)
    
    graph_col, stats_col = st.columns([2, 1])
    
    with graph_col:
        st.plotly_chart(create_component_graph(build), use_container_width=True)
    
    with stats_col:
        st.markdown("### ⚡ Power Overview")
        with st.container(border=True):
            st.metric(
                "Estimated Draw", 
                f"{report['total_power_draw']}W",
                delta=f"{report['total_power_draw'] - build['psu']['wattage']}W vs PSU"
            )
            st.metric("Recommended PSU", f"{report['recommended_psu_wattage']}W")
            st.metric("Your PSU", f"{build['psu']['wattage']}W")

    if report['issues']:
        st.markdown(f"### 🔍 Issues Found ({len(report['issues'])})")
        
        issues = report['issues']
        errors = [i for i in issues if i['level'] == "ERROR"]
        warnings = [i for i in issues if i['level'] == "WARNING"]
        infos = [i for i in issues if i['level'] == "INFO"]
        
        if errors:
            with st.expander(f"❌ Critical Errors ({len(errors)})", expanded=True):
                for issue in errors: render_issue(issue)
        if warnings:
            with st.expander(f"⚠️ Warnings ({len(warnings)})", expanded=True):
                for issue in warnings: render_issue(issue)
        if infos:
            with st.expander(f"ℹ️ Information ({len(infos)})"):
                for issue in infos: render_issue(issue)
    else:
        st.success("🎉 No compatibility issues found! This build looks great!")


def render_issue(issue: Dict[str, Any]):
    """Render a single compatibility issue from API JSON."""
    icon_map = {"ERROR": "❌", "WARNING": "⚠️", "INFO": "ℹ️"}
    icon = icon_map.get(issue['level'], "📌")
    
    with st.container(border=True):
        st.markdown(f"**{icon} {issue['category']}**")
        st.write(f"**Issue:** {issue['message']}")
        explanation = issue.get('llm_explanation') or issue['explanation']
        st.write(f"**💡 Explanation:** {explanation}")
        st.write(f"**🔧 Fix:** {issue['fix_suggestion']}")
        st.caption(f"📦 Components: {', '.join(issue['components'])}")


def render_component_details(component: Dict[str, Any]):
    """Displays component data in a user-friendly 2-column layout."""
    
    exclude_keys = ['id', 'name', 'description']
    
    col1, col2 = st.columns(2)
    if 'price' in component:
        col1.metric("💵 Price", f"${component.get('price', 0):.2f}")
    if 'tier' in component:
        col2.metric("🏆 Tier", component.get('tier', 'N/A'))
    
    if 'description' in component and component['description']:
        st.info(component['description'])
    
    st.markdown("---")

    st.markdown("#### 📊 Specifications")
    specs_col1, specs_col2 = st.columns(2)
    
    all_keys = [k for k in component.keys() if k not in exclude_keys and k not in ['price', 'tier', 'description']]
    
    midpoint = (len(all_keys) + 1) // 2
    
    for key in all_keys[:midpoint]:
        label = key.replace('_', ' ').title()
        specs_col1.write(f"**{label}:** {component[key]}")
    for key in all_keys[midpoint:]:
        label = key.replace('_', ' ').title()
        specs_col2.write(f"**{label}:** {component[key]}")


def render_component_browser():
    """Render component browser page."""
    st.markdown("## 📦 Component Database Browser")
    st.info("🔍 Browse all available PC components in the database")
    
    if not check_api_ready():
        st.stop()

    tabs = st.tabs([
        "🔴 CPUs", "🟢 Motherboards", "🔵 GPUs", "🟣 PSUs", 
        "🟡 RAM", "⚪ Cases", "❄️ CPU Coolers", "💾 Storage"
    ])
    
    with tabs[0]:
        st.subheader("CPU Database")
        cpus = fetch_component_list("cpus")
        st.caption(f"Total CPUs: {len(cpus)}")
        for cpu in cpus:
            with st.expander(f"🔴 {cpu['name']}"): 
                render_component_details(cpu)
                
    with tabs[1]:
        st.subheader("Motherboard Database")
        mobos = fetch_component_list("motherboards")
        st.caption(f"Total Motherboards: {len(mobos)}")
        for mobo in mobos:
            with st.expander(f"🟢 {mobo['name']}"): 
                render_component_details(mobo)
                
    with tabs[2]:
        st.subheader("GPU Database")
        gpus = fetch_component_list("gpus")
        st.caption(f"Total GPUs: {len(gpus)}")
        for gpu in gpus:
            with st.expander(f"🔵 {gpu['name']}"): 
                render_component_details(gpu)
                
    with tabs[3]:
        st.subheader("PSU Database")
        psus = fetch_component_list("psus")
        st.caption(f"Total PSUs: {len(psus)}")
        for psu in psus:
            with st.expander(f"🟣 {psu['name']}"): 
                render_component_details(psu)
                
    with tabs[4]:
        st.subheader("RAM Database")
        rams = fetch_component_list("rams")
        st.caption(f"Total RAM: {len(rams)}")
        for ram in rams:
            with st.expander(f"🟡 {ram['name']}"): 
                render_component_details(ram)
                
    with tabs[5]:
        st.subheader("Case Database")
        cases = fetch_component_list("cases")
        st.caption(f"Total Cases: {len(cases)}")
        for case in cases:
            with st.expander(f"⚪ {case['name']}"): 
                render_component_details(case)
                
    with tabs[6]:
        st.subheader("CPU Cooler Database")
        coolers = fetch_component_list("cpu_coolers")
        st.caption(f"Total Coolers: {len(coolers)}")
        for cooler in coolers:
            with st.expander(f"❄️ {cooler['name']}"): 
                render_component_details(cooler)
                
    with tabs[7]:
        st.subheader("Storage Database")
        storage = fetch_component_list("storage")
        st.caption(f"Total Drives: {len(storage)}")
        for drive in storage:
            with st.expander(f"💾 {drive['name']}"): 
                render_component_details(drive)


def render_optimizer():
    """Render the build optimizer page."""
    st.markdown("## 🚀 Smart Build Optimizer")
    
    if not check_api_ready():
        st.stop()
        
    st.markdown('<div class="info-box">🤖 Let our genetic algorithm AI find the best-performing build for your budget!</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        budget = st.slider(
            "💰 Budget ($)", 
            min_value=500, 
            max_value=10000, 
            value=1500, 
            step=50
        )
    
    with col2:
        st.metric("Selected Budget", f"${budget}")
    
    if st.button("🤖 Optimize My Build", type="primary", use_container_width=True):
        api_endpoint = f"{API_URL}/optimize/build?budget={budget}"
        
        start_time = time.time()
        with st.spinner("🧠 Running Genetic Algorithm... This may take up to a minute..."):
            progress_bar = st.progress(0)
            for i in range(100):
                time.sleep(0.01)
                progress_bar.progress(i + 1)
            
            try:
                response = httpx.get(api_endpoint, timeout=120.0)
                response.raise_for_status()
                
                end_time = time.time()
                st.session_state.optimized_build = response.json()
                st.session_state.optimizer_time = end_time - start_time
                progress_bar.empty()
                
            except httpx.RequestError as e:
                show_api_error(e, "run optimizer")
                if hasattr(e, 'response') and e.response and e.response.status_code == 404:
                     st.error(f"❌ Could not find a valid build for ${budget}. Try a higher budget.")
                st.session_state.optimized_build = None

    if st.session_state.get("optimized_build"):
        st.balloons() 
        
        result = st.session_state.optimized_build
        build = result.get("best_build")
        report = result.get("report")
        
        st.markdown(f"### 🎉 Optimized Build for ${budget}")
        if st.session_state.get("optimizer_time"):
             st.caption(f"⏱️ Found in {st.session_state.optimizer_time:.2f} seconds")
        
        if build:
            col1, col2, col3 = st.columns(3)
            col1.metric("🏆 Performance Score", f"{result['predicted_score']:.0f}")
            
            total_price = sum(
                c['price'] for c in [
                    build['cpu'], build['motherboard'], build['ram'], 
                    build['cpu_cooler'], build['gpu'], build['case'], build['psu']
                ] if c
            )
            if build['storage']:
                total_price += build['storage'][0]['price']
            
            col2.metric("💰 Total Cost", f"${total_price:.2f}")
            col3.metric("💵 Under Budget", f"${budget - total_price:.2f}")
            
            st.markdown("---")
            
            col1, col2 = st.columns(2)
            with col1:
                with st.container(border=True):
                    st.markdown("**Core Components**")
                    st.markdown(f"🔴 **CPU:** {build['cpu']['name']}")
                    st.markdown(f"🟢 **Mobo:** {build['motherboard']['name']}")
                    st.markdown(f"🟡 **RAM:** {build['ram']['name']}")
                    st.markdown(f"❄️ **Cooler:** {build['cpu_cooler']['name']}")
            with col2:
                with st.container(border=True):
                    st.markdown("**Peripherals**")
                    st.markdown(f"🔵 **GPU:** {build['gpu']['name'] if build['gpu'] else 'Integrated Graphics'}")
                    st.markdown(f"⚪ **Case:** {build['case']['name']}")
                    st.markdown(f"🟣 **PSU:** {build['psu']['name']}")
                    st.markdown(f"💾 **Storage:** {build['storage'][0]['name'] if build['storage'] else 'None'}")

        if report:
            st.markdown("---")
            render_compatibility_results(report, build)


def render_nlp_search():
    """Render the NLP search page."""
    st.markdown("## 🔍 Smart Component Search")
    
    if not check_api_ready():
        st.stop()

    st.markdown('<div class="info-box">🤖 Use natural language to find components! Try queries like "fast white GPU for 4k gaming" or "cheap motherboard for i5"</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        query = st.text_input(
            "Search query", 
            placeholder="e.g., 'fast white GPU for 4k gaming'",
            label_visibility="collapsed"
        )
    
    with col2:
        k_results = st.slider("Results", min_value=1, max_value=10, value=5)
    
    if query:
        with st.spinner("🔍 Searching..."):
            api_endpoint = f"{API_URL}/search/nlp?q={query}&k={k_results}"
            try:
                response = httpx.get(api_endpoint, timeout=30.0)
                response.raise_for_status()
                results = response.json()
                
                if not results:
                    st.warning("😕 No results found for that query. Try different keywords!")
                else:
                    st.success(f"✅ Found {len(results)} matching components")
                
                for idx, res in enumerate(results, 1):
                    comp = res.get("component")
                    if comp:
                        with st.container(border=True):
                            col1, col2 = st.columns([3, 1])
                            
                            with col1:
                                st.markdown(f"### {idx}. {comp['name']}")
                                st.caption(f"📦 {res['component_type'].upper()} • 🎯 Similarity: {res['similarity_score']:.1%}")
                                st.write(comp.get('description', 'No description available'))
                            
                            with col2:
                                st.metric("💵 Price", f"${comp.get('price', 0):.2f}")
                                
                                if res['component_type'] == 'cpus':
                                    st.metric("Cores", f"{comp.get('cores', 'N/A')}")
                                elif res['component_type'] == 'gpus':
                                    st.metric("VRAM", f"{comp.get('vram', 'N/A')}GB")
            
            except httpx.RequestError as e:
                show_api_error(e, "run NLP search")


def main():
    """Main application entry point."""
    render_header()
    
    with st.sidebar:
        st.markdown("## 🧭 Navigation")
        page = st.radio(
            "Select Page", 
            [
                "🚀 Smart Optimizer",
                "🔧 Manual Builder",
                "🔍 Smart Search",
                "📦 Database Browser"
            ], 
            label_visibility="collapsed"
        )
        st.markdown("---")
        
        st.markdown("### ℹ️ About")
        st.markdown("""
        **PC Builder Pro** 
        
        Powered by:
        - 🚀 FastAPI Backend
        - 🗄️ SQLite Database
        - 🤖 AI Compatibility Checker
        - 🧬 Genetic Algorithm Optimizer
        """)
        
        st.markdown("---")
        
        if st.button("🔄 Clear Cache", use_container_width=True, type="secondary"):
            st.cache_data.clear()
            st.session_state.clear()
            st.success("✅ Cache cleared!")
            time.sleep(0.5)
            st.rerun()
    
    if page == "🔧 Manual Builder":
        render_build_checker()
    elif page == "📦 Database Browser":
        render_component_browser()
    elif page == "🚀 Smart Optimizer":
        render_optimizer()
    elif page == "🔍 Smart Search":
        render_nlp_search()

if __name__ == "__main__":
    main()

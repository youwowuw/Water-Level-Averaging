import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from scipy.signal import butter, filtfilt

# ==========================================
# 1. KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(page_title="Water Level Averaging", layout="wide")

# ==========================================
# 2. TOGGLE TEMA (LIGHT/DARK) & CUSTOM CSS
# ==========================================
# Toggle diletakkan di sidebar paling atas
st.sidebar.markdown("### 🌓 Pengaturan Tema")
dark_mode = st.sidebar.toggle("Mode Gelap (Dark Mode)", value=False)

# Menyesuaikan warna berdasarkan toggle
if dark_mode:
    bg_main = "#0e1117"
    bg_card = "#262730"
    text_color = "#ffffff"
    border_color = "#333333"
    header_gradient = "linear-gradient(135deg, #1f4068 0%, #1b1b2f 100%)"
    empty_border = "#444444"
else:
    bg_main = "#f4f9f9"
    bg_card = "#ffffff"
    text_color = "#000000"
    border_color = "#e1e8ed"
    header_gradient = "linear-gradient(135deg, #0077b6 0%, #00b4d8 100%)"
    empty_border = "#90e0ef"

# Injeksi CSS dinamis
st.markdown(f"""
<style>
    .stApp {{
        background-color: {bg_main};
    }}
    div[data-testid="metric-container"] {{
        background-color: {bg_card};
        border: 1px solid {border_color};
        padding: 15px 20px;
        border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        border-left: 5px solid #0077b6;
        color: {text_color};
    }}
    .main-header {{
        background: {header_gradient};
        padding: 20px;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin-bottom: 25px;
        box-shadow: 0 4px 10px rgba(0,0,0,0.2);
    }}
    .stTabs [data-baseweb="tab"] {{
        background-color: {bg_card};
        border-radius: 8px 8px 0px 0px;
        padding: 10px 20px;
        color: {text_color};
    }}
</style>
""", unsafe_allow_html=True)

# Header Utama
st.markdown("""
    <div class="main-header">
        <h1 style='margin:0;'>Water Level Averaging</h1>
        <p style='margin:0; font-size: 1.1em;'>Platform Analisis & Filtrasi Data Water Level</p>
    </div>
""", unsafe_allow_html=True)

# ==========================================
# 3. AREA UNGGAH DATA (DI TENGAH)
# ==========================================
# Memindahkan st.file_uploader ke halaman utama agar user langsung drop di tengah
st.markdown(f"<h3 style='text-align: center; color: {text_color};'>Seret & Lepas file kamu di bawah ini!</h3>", unsafe_allow_html=True)
uploaded_file = st.file_uploader("", type=['csv', 'txt'])
st.markdown("---")

# ==========================================
# 4. SIDEBAR: KONTROL PARAMETER
# ==========================================
with st.sidebar:
    st.header("Parameter Filter Noise")
    batas_minimal = st.number_input("Batas Minimal Air Wajar", value=100.0, step=10.0)
    window_size = st.slider("Window Size (Menit)", min_value=5, max_value=60, value=15, step=1)
    batas_toleransi = st.slider("Toleransi Loncatan", min_value=10.0, max_value=100.0, value=40.0, step=5.0)

# ==========================================
# 5. PROSES DATA & DASHBOARD UTAMA
# ==========================================
if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file)
        
        if 'timestamp' not in df.columns or 'water_level' not in df.columns:
            st.error("Error: File CSV harus memiliki kolom 'timestamp' dan 'water_level'.")
            st.stop()

        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df = df.dropna(subset=['timestamp', 'water_level']).sort_values('timestamp').copy()

        df['water_level_clean'] = df['water_level']
        df.loc[df['water_level_clean'] < batas_minimal, 'water_level_clean'] = None
        
        rolling_median = df['water_level_clean'].rolling(window=window_size, center=True, min_periods=1).median()
        selisih = (df['water_level_clean'] - rolling_median).abs()
        df.loc[selisih > batas_toleransi, 'water_level_clean'] = None
        
        df['water_level_clean'] = df['water_level_clean'].interpolate(method='linear')
        df.set_index('timestamp', inplace=True)

        total_data = len(df)
        data_noise = (df['water_level'] != df['water_level_clean']).sum()
        persentase_bersih = 100 - (data_noise / total_data * 100) if total_data > 0 else 0

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Baris Data", f"{total_data:,}")
        col2.metric("Data Mentah Valid", f"{df['water_level'].count():,}")
        col3.metric("Anomali (Noise) Dihapus", f"{data_noise:,}")
        col4.metric("Kualitas Data Bersih", f"{persentase_bersih:.1f}%")
        st.markdown("<br>", unsafe_allow_html=True)

        tab1, tab2, tab3, tab4 = st.tabs([
            "Raw vs Cleaned", "Time Averaging", "Moving Average", "Low-Pass Filter"
        ])

        # Menggunakan template gelap atau terang bawaan plotly sesuai toggle
        plotly_template = "plotly_dark" if dark_mode else "plotly_white"
        layout_base = dict(
            xaxis_title="Waktu (Timestamp)",
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=20, r=20, t=40, b=20),
            height=500,
            template=plotly_template
        )

        # MENGEMBALIKAN WARNA ASLI (MERAH, BIRU, HITAM, HIJAU, ORANYE)
        with tab1:
            st.markdown("#### Perbandingan Data Mentah dan Data Bersih")
            fig1 = go.Figure()
            fig1.add_trace(go.Scatter(x=df.index, y=df['water_level'], mode='lines', name='Data Asli (Noise)', line=dict(color='red', width=1, dash='dot'), opacity=0.5))
            fig1.add_trace(go.Scatter(x=df.index, y=df['water_level_clean'], mode='lines', name='Data Bersih', line=dict(color='blue', width=2)))
            fig1.update_layout(**layout_base, yaxis_title="Water Level")
            st.plotly_chart(fig1, use_container_width=True)

        with tab2:
            st.markdown("#### Averaging Water Level")
            df_1h = df['water_level_clean'].resample('1h').mean()
            df_3h = df['water_level_clean'].resample('3h').mean()
            df_12h = df['water_level_clean'].resample('12h').mean()
            df_24h = df['water_level_clean'].resample('24h').mean()
            
            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(x=df_1h.index, y=df_1h, mode='lines', name='1 Jam', line=dict(color='lightblue')))
            fig2.add_trace(go.Scatter(x=df_3h.index, y=df_3h, mode='lines', name='3 Jam', line=dict(color='orange')))
            fig2.add_trace(go.Scatter(x=df_12h.index, y=df_12h, mode='lines', name='12 Jam', line=dict(color='green', width=2)))
            fig2.add_trace(go.Scatter(x=df_24h.index, y=df_24h, mode='lines', name='24 Jam', line=dict(color='yellow', width=3)))
            fig2.update_layout(**layout_base, yaxis_title="Rata-rata Water Level")
            st.plotly_chart(fig2, use_container_width=True)

        with tab3:
            st.markdown("#### Moving Average Water Level")
            ma_1h = df['water_level_clean'].rolling(window=60, center=True, min_periods=1).mean()
            ma_3h = df['water_level_clean'].rolling(window=180, center=True, min_periods=1).mean()
            ma_12h = df['water_level_clean'].rolling(window=720, center=True, min_periods=1).mean()
            ma_25h = df['water_level_clean'].rolling(window=1500, center=True, min_periods=1).mean()

            fig3 = go.Figure()
            fig3.add_trace(go.Scatter(x=df.index, y=ma_1h, mode='lines', name='MA 1 Jam', line=dict(color='lightblue')))
            fig3.add_trace(go.Scatter(x=df.index, y=ma_3h, mode='lines', name='MA 3 Jam', line=dict(color='orange')))
            fig3.add_trace(go.Scatter(x=df.index, y=ma_12h, mode='lines', name='MA 12 Jam', line=dict(color='green', width=2)))
            fig3.add_trace(go.Scatter(x=df.index, y=ma_25h, mode='lines', name='MA 25 Jam', line=dict(color='yellow', width=3)))
            fig3.update_layout(**layout_base, yaxis_title="Water Level")
            st.plotly_chart(fig3, use_container_width=True)

        with tab4:
            st.markdown("#### Low-Pass Filter Water Level")
            def lowpass_filter(data, cutoff_period_minutes, fs=1.0, order=4):
                nyq = 0.5 * fs
                cutoff_freq = 1.0 / cutoff_period_minutes 
                normal_cutoff = cutoff_freq / nyq
                if normal_cutoff >= 1.0: return data
                b, a = butter(order, normal_cutoff, btype='low', analog=False)
                return filtfilt(b, a, data)

            data_sinyal = df['water_level_clean'].bfill().ffill().values
            lpf_1h = lowpass_filter(data_sinyal, cutoff_period_minutes=60)
            lpf_3h = lowpass_filter(data_sinyal, cutoff_period_minutes=180)
            lpf_12h = lowpass_filter(data_sinyal, cutoff_period_minutes=720)
            lpf_25h = lowpass_filter(data_sinyal, cutoff_period_minutes=1500)

            fig4 = go.Figure()
            fig4.add_trace(go.Scatter(x=df.index, y=lpf_1h, mode='lines', name='LPF 1 Jam', line=dict(color='lightblue')))
            fig4.add_trace(go.Scatter(x=df.index, y=lpf_3h, mode='lines', name='LPF 3 Jam', line=dict(color='orange')))
            fig4.add_trace(go.Scatter(x=df.index, y=lpf_12h, mode='lines', name='LPF 12 Jam', line=dict(color='green', width=2)))
            fig4.add_trace(go.Scatter(x=df.index, y=lpf_25h, mode='lines', name='LPF 25 Jam', line=dict(color='yellow', width=3)))
            fig4.update_layout(**layout_base, yaxis_title="Water Level")
            st.plotly_chart(fig4, use_container_width=True)

        st.markdown("---")
        csv_export = df[['water_level', 'water_level_clean']].to_csv().encode('utf-8')
        st.download_button(label="Unduh Data Bersih (CSV)", data=csv_export, file_name='water_level_cleaned.csv', mime='text/csv')

    except Exception as e:
        st.error(f"Terjadi Kesalahan: {e}")
        
# ==========================================
# CARA MENJALANKAN DASHBOARD DI TERMINAL:
# streamlit run Dashboard_WaterLevel.py
# ==========================================
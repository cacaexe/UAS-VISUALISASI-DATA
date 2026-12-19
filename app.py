from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ====== ISI IDENTITAS ======
NAMA = "ZAH ARYATI SALSABILA"
NIM = "23090250014"
KELAS = "3A / SAINS DATA"
LINK_UNDUH = "https://www.openintro.org/"
LINK_BTS = "https://www.transtats.bts.gov/ot_delay/ot_delaycause1.asp"
# ===========================

MAROON = "#800000"
PALET = ["#800000", "#B5485A", "#D98A94", "#5C0A14", "#C9A24B", "#8C8C8C"]
PENYEBAB = {
    "carrier_delay": "Maskapai",
    "weather_delay": "Cuaca",
    "nas_delay": "Sistem Penerbangan Nasional (NAS)",
    "security_delay": "Keamanan",
    "late_aircraft_delay": "Pesawat Datang Terlambat",
}

st.set_page_config(page_title="Dashboard Keterlambatan Penerbangan AS", layout="wide")

# Deteksi tema aktif (terang/gelap) 
try:
    TEMA = st.context.theme.type
except Exception:
    TEMA = "light"
if TEMA == "dark":
    KPI_BG, KPI_LABEL, KPI_VALUE, HEAD = "#3A1218", "#F5E6E8", "#FF9AA8", "#FF9AA8"
else:
    KPI_BG, KPI_LABEL, KPI_VALUE, HEAD = "#F7EBED", "#2B2B2B", MAROON, MAROON

st.markdown(
    f"""
    <style>
    h2, h3 {{ color: {HEAD}; }}
    div[data-testid="stMetric"] {{
        background: {KPI_BG}; border-left: 6px solid {MAROON};
        padding: 12px 16px; border-radius: 6px;
    }}
    div[data-testid="stMetric"] * {{ color: {KPI_LABEL} !important; }}
    div[data-testid="stMetricValue"] * {{ color: {KPI_VALUE} !important; }}
    .banner {{
        background: {MAROON}; color: white; padding: 22px 28px;
        border-radius: 8px; margin-bottom: 8px;
    }}
    .banner h1 {{ color: white; margin: 0; font-size: 1.9rem; }}
    .banner p {{ margin: 4px 0 0 0; opacity: .9; }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data() -> pd.DataFrame:
    path = Path(__file__).parent / "airline_delay_clean.csv"
    return pd.read_csv(path)


df_all = load_data()
n_baris = f"{len(df_all):,}".replace(",", ".")

# ---------- Header ----------
st.markdown(
    f"""<div class="banner"><h1>Dashboard Keterlambatan Penerbangan Amerika Serikat</h1>
    <p>Perbandingan Desember 2019 vs Desember 2020 | Dibuat oleh: {NAMA} | NIM: {NIM} | Kelas: {KELAS}</p></div>""",
    unsafe_allow_html=True,
)

with st.expander("Deskripsi singkat dataset dan sumber", expanded=True):
    st.markdown(
        f"""
Dataset berisi statistik kedatangan penerbangan domestik Amerika Serikat per maskapai dan per bandara
untuk bulan Desember 2019 dan Desember 2020. Setelah pembersihan terdapat **{n_baris} baris** dan
**{df_all.shape[1]} kolom**, mencakup **{df_all['carrier_name'].nunique()} maskapai** dan
**{df_all['airport'].nunique()} bandara**. Variabel numerik meliputi jumlah penerbangan, penerbangan
terlambat (15 menit atau lebih), dibatalkan, dialihkan, serta menit keterlambatan per penyebab. Variabel
kategorikal meliputi periode, maskapai, dan bandara. Karena semua data berbulan Desember, perbandingan yang
tersedia adalah antartahun.

**Sumber data asli:** Bureau of Transportation Statistics (BTS), Departemen Transportasi AS,
[Airline On-Time Statistics and Delay Causes]({LINK_BTS}).
\n**Sumber unduhan dataset:** {LINK_UNDUH}
"""
    )

# ---------- Filter ----------
st.sidebar.header("Filter")
periode = st.sidebar.multiselect(
    "Periode", sorted(df_all["periode"].unique()), default=sorted(df_all["periode"].unique())
)
maskapai = st.sidebar.multiselect(
    "Maskapai", sorted(df_all["carrier_name"].unique()), default=sorted(df_all["carrier_name"].unique())
)
min_flights = st.sidebar.slider(
    "Minimal total penerbangan per bandara (grafik 4)", 0, 10000, 2000, step=500
)
st.sidebar.caption(
    "Filter memengaruhi angka dan grafik. Teks interpretasi di bawah tiap grafik "
    "dihitung dari seluruh data tanpa filter."
)

df = df_all[df_all["periode"].isin(periode) & df_all["carrier_name"].isin(maskapai)]
if df.empty:
    st.warning("Tidak ada data untuk kombinasi filter ini. Ubah filter di sidebar.")
    st.stop()

# ---------- KPI ----------
tot = df["arr_flights"].sum()
late = df["arr_del15"].sum()
canc = df["arr_cancelled"].sum()
mins = df["arr_delay"].sum()
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Penerbangan", f"{tot:,.0f}".replace(",", "."))
k2.metric("Penerbangan Terlambat", f"{late / tot * 100:.1f}%")
k3.metric("Rata-rata Menit per Keterlambatan", f"{mins / late:.1f} menit" if late else "-")
k4.metric("Penerbangan Dibatalkan", f"{canc / tot * 100:.2f}%")

# data format panjang untuk penyebab
long = df[["periode"] + list(PENYEBAB)].melt(
    id_vars="periode", var_name="penyebab", value_name="menit_delay"
)
long["penyebab"] = long["penyebab"].map(PENYEBAB)
long = long.groupby(["periode", "penyebab"], as_index=False)["menit_delay"].sum()


def hiasi(fig, judul, **kw):
    fig.update_layout(
        title=dict(text=judul, font=dict(color=MAROON, size=16)),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=10, r=10, t=60, b=10),
        legend_title_text=kw.get("legend", ""),
    )
    return fig


# =============== Grafik 1: Donut ===============
st.header("1. Komposisi Penyebab Keterlambatan")
c1, c2 = st.columns([1, 1])
with c1:
    g1 = long.groupby("penyebab", as_index=False)["menit_delay"].sum()
    fig1 = px.pie(g1, names="penyebab", values="menit_delay", hole=0.5, color_discrete_sequence=PALET)
    fig1.update_traces(textinfo="percent", hovertemplate="%{label}: %{value:,} menit<extra></extra>")
    st.plotly_chart(hiasi(fig1, "Komposisi Penyebab Keterlambatan (menit)", legend="Penyebab"), width="stretch")
with c2:
    st.markdown(
        """
**Interpretasi.** Grafik donut ini bertujuan menunjukkan faktor apa yang paling banyak menyumbang menit
keterlambatan. Variabel yang dipakai adalah penyebab (maskapai, cuaca, NAS, keamanan, pesawat datang terlambat)
dan total menit keterlambatan. Donut dipilih karena kelima penyebab adalah bagian dari satu total sehingga
proporsinya mudah dibandingkan. Pada seluruh data, pesawat datang terlambat menyumbang sekitar 37,7%, disusul
maskapai 34,3% dan sistem penerbangan nasional 22,5%, sedangkan cuaca hanya 5,3% dan keamanan di bawah 0,2%.
Polanya menunjukkan sebagian besar keterlambatan bersumber dari faktor operasional yang bisa dikelola, bukan
cuaca. Rekomendasinya, maskapai perlu memperbaiki penjadwalan rotasi pesawat dan perawatan, bukan hanya
mengandalkan mitigasi cuaca.
"""
    )

# =============== Grafik 2: 100% stacked column ===============
st.header("2. Pergeseran Penyebab Keterlambatan Antarperiode")
c1, c2 = st.columns([1, 1])
with c1:
    fig2 = px.bar(
        long, x="periode", y="menit_delay", color="penyebab", barmode="stack",
        color_discrete_sequence=PALET, labels={"menit_delay": "Proporsi (%)", "periode": "Periode"},
    )
    fig2.update_layout(barnorm="percent")
    fig2.update_traces(hovertemplate="%{x}<br>%{y:.1f}%<extra></extra>")
    fig2.update_yaxes(ticksuffix="%")
    st.plotly_chart(hiasi(fig2, "Proporsi Penyebab Keterlambatan: Des 2019 vs Des 2020", legend="Penyebab"), width="stretch")
with c2:
    st.markdown(
        """
**Interpretasi.** Grafik kolom bertumpuk 100% ini bertujuan membandingkan komposisi penyebab antara dua
periode tanpa terpengaruh perbedaan jumlah penerbangan. Variabel yang dipakai adalah periode, penyebab, dan menit
keterlambatan. Jenis grafik ini dipilih karena yang dibandingkan adalah proporsi, bukan volume. Pada Desember 2019
penyebab terbesar adalah pesawat datang terlambat (41,7%), sedangkan pada Desember 2020 bergeser ke faktor maskapai
(44,6%) dan pesawat datang terlambat turun menjadi 24,4%. Porsi cuaca naik dari 4,5% menjadi 8,0%. Pergeseran ini
wajar karena lalu lintas yang jauh lebih sepi mengurangi efek berantai antarpenerbangan. Implikasinya, saat volume
rendah, masalah internal maskapai menjadi faktor dominan yang perlu dibenahi.
"""
    )

# =============== Grafik 3: Bar per maskapai ===============
st.header("3. Persentase Keterlambatan per Maskapai")
c1, c2 = st.columns([1, 1])
with c1:
    g3 = df.groupby("carrier_name", as_index=False)[["arr_flights", "arr_del15"]].sum()
    g3["persen"] = g3["arr_del15"] / g3["arr_flights"] * 100
    g3 = g3.sort_values("persen")
    fig3 = px.bar(
        g3, x="persen", y="carrier_name", orientation="h", text=g3["persen"].round(1).astype(str) + "%",
        color_discrete_sequence=[MAROON], labels={"persen": "Penerbangan terlambat (%)", "carrier_name": "Maskapai"},
    )
    fig3.update_traces(textposition="outside")
    fig3.update_layout(height=520)
    st.plotly_chart(hiasi(fig3, "Persentase Penerbangan Terlambat per Maskapai"), width="stretch")
with c2:
    st.markdown(
        """
**Interpretasi.** Grafik batang horizontal ini bertujuan membandingkan ketepatan waktu antarmaskapai. Variabel yang
digunakan adalah nama maskapai dan persentase terlambat (penerbangan terlambat 15 menit atau lebih dibagi total
penerbangan). Batang horizontal dipilih karena nama maskapai panjang dan perbandingan peringkat lebih mudah dibaca.
Pada seluruh data, JetBlue Airways tertinggi dengan 28,6%, diikuti ExpressJet 24,0%, sedangkan Hawaiian Airlines
terendah dengan 9,9% dan Delta 14,4%. Selisih hampir tiga kali lipat antara maskapai terburuk dan terbaik
menunjukkan perbedaan kinerja operasional yang nyata. Rekomendasinya, penumpang yang mengutamakan ketepatan waktu
dapat mempertimbangkan maskapai berpersentase rendah, dan maskapai di urutan atas perlu mengevaluasi jadwal serta
rute padatnya.
"""
    )

# =============== Grafik 4: Scatter bandara ===============
st.header("4. Volume Penerbangan vs Keterlambatan per Bandara")
c1, c2 = st.columns([1, 1])
with c1:
    g4 = df.groupby(["airport", "airport_name"], as_index=False)[["arr_flights", "arr_del15", "arr_delay"]].sum()
    g4["persen"] = g4["arr_del15"] / g4["arr_flights"] * 100
    g4 = g4[g4["arr_flights"] >= min_flights]
    if g4.empty:
        st.info("Tidak ada bandara yang memenuhi batas minimal penerbangan. Turunkan slider di sidebar.")
    else:
        fig4 = px.scatter(
            g4, x="arr_flights", y="persen", size="arr_delay", hover_name="airport_name", text="airport",
            color_discrete_sequence=[MAROON], size_max=45,
            labels={"arr_flights": "Total penerbangan", "persen": "Penerbangan terlambat (%)", "arr_delay": "Total menit delay"},
        )
        fig4.update_traces(textposition="top center", marker=dict(opacity=0.7, line=dict(width=1, color="white")))
        fig4.update_layout(height=520)
        st.plotly_chart(hiasi(fig4, "Volume Penerbangan vs Persentase Terlambat per Bandara"), width="stretch")
with c2:
    st.markdown(
        """
**Interpretasi.** Diagram sebar ini bertujuan menguji apakah bandara yang lebih sibuk pasti lebih sering terlambat.
Variabelnya adalah total penerbangan (sumbu X), persentase terlambat (sumbu Y), dan total menit keterlambatan
(ukuran titik). Scatter dipilih karena paling cocok untuk melihat hubungan dua variabel numerik dan mendeteksi
outlier. Hasilnya, hubungan keduanya tidak jelas: Atlanta sebagai bandara tersibuk (55.438 penerbangan) justru hanya
11,8% terlambat, sedangkan Newark (27,7%), San Francisco (25,6%), dan Boston (25,2%) berada di atas dengan volume
lebih kecil. Anomali ini menunjukkan keterlambatan lebih dipengaruhi kapasitas landasan, cuaca regional, dan
kepadatan wilayah udara daripada volume semata. Implikasinya, perbaikan perlu difokuskan pada bandara di koridor
timur laut dan pesisir barat.
"""
    )

# =============== Grafik 5: Clustered column ===============
st.header("5. Penerbangan Total vs Terlambat per Periode")
c1, c2 = st.columns([1, 1])
with c1:
    g5 = df.groupby("periode", as_index=False)[["arr_flights", "arr_del15"]].sum()
    g5["persen"] = g5["arr_del15"] / g5["arr_flights"] * 100
    fig5 = go.Figure()
    fig5.add_bar(x=g5["periode"], y=g5["arr_flights"], name="Total penerbangan", marker_color=MAROON)
    fig5.add_bar(
        x=g5["periode"], y=g5["arr_del15"], name="Penerbangan terlambat", marker_color="#D98A94",
        text=[f"{p:.1f}% terlambat" for p in g5["persen"]], textposition="outside",
    )
    fig5.update_layout(barmode="group", yaxis_title="Jumlah penerbangan", xaxis_title="Periode")
    st.plotly_chart(hiasi(fig5, "Total Penerbangan dan Penerbangan Terlambat per Periode", legend="Ukuran"), width="stretch")
with c2:
    st.markdown(
        """
**Interpretasi.** Grafik kolom berkelompok ini bertujuan melihat bagaimana perubahan volume berkaitan dengan jumlah
keterlambatan. Variabelnya adalah periode, total penerbangan, dan penerbangan terlambat. Kolom berkelompok dipilih
agar dua ukuran dapat dibandingkan berdampingan pada tiap periode. Pada seluruh data, total penerbangan turun dari
625.763 menjadi 371.357 (sekitar 40,7% lebih sedikit), sementara penerbangan terlambat turun lebih tajam, dari
126.945 menjadi 43.532, sehingga tingkat keterlambatan menurun dari 20,3% ke 11,7%. Rata-rata keterlambatan per
penerbangan terlambat juga turun dari sekitar 67,6 ke 58,8 menit. Namun persentase pembatalan justru naik dari 0,93%
ke 1,04%. Implikasinya, lalu lintas yang lebih lengang memperbaiki ketepatan waktu, tetapi stabilitas jadwal tetap
perlu dijaga.
"""
    )

# ---------- Kesimpulan ----------
st.header("Ringkasan Analisis dan Kesimpulan")
st.markdown(
    """
**Ringkasan.** Dari sekitar 997 ribu penerbangan pada dua periode, tingkat keterlambatan turun tajam dari 20,3%
(Des 2019) menjadi 11,7% (Des 2020) seiring turunnya volume sekitar 40,7%. Penyebab terbesar keterlambatan adalah
pesawat datang terlambat dan faktor maskapai, sedangkan cuaca hanya sekitar 5%. Kinerja antarmaskapai dan antarbandara
sangat bervariasi: JetBlue dan Newark berada di sisi terburuk, Hawaiian Airlines dan Atlanta di sisi terbaik.

**Kesimpulan.**
1. Keterlambatan didominasi faktor operasional yang dapat dikendalikan.
2. Kepadatan lalu lintas berpengaruh pada ketepatan waktu, tetapi bukan satu-satunya faktor karena Atlanta tetap tepat
   waktu pada volume tertinggi.
3. Maskapai dan bandara tertentu konsisten berkinerja lebih buruk sehingga layak diprioritaskan untuk evaluasi.

**Keterbatasan.** Data hanya mencakup bulan Desember 2019 dan Desember 2020 dipengaruhi kondisi pandemi,
sehingga hasil tidak bisa digeneralisasi ke seluruh tahun.
"""
)
st.caption(f"Sumber data: BTS ({LINK_BTS}). Dashboard oleh {NAMA} ({NIM}).")
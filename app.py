import streamlit as st
import sqlite3
import pandas as pd

# 1. Konfigurasi Database Lokal
DB_NAME = "gudang_opname.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS barang (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                kategori TEXT NOT NULL,
                stok_sistem INTEGER NOT NULL,
                stok_fisik INTEGER DEFAULT 0,
                selisih INTEGER DEFAULT 0,
                keterangan TEXT DEFAULT ''
            )
        ''')
        conn.commit()

init_db()
KATEGORI_LIST = ["Safety", "Teknik", "Elektrik", "Chemical"]

# 2. Pengaturan Tampilan Aplikasi (Dioptimalkan untuk HP)
st.set_page_config(
    page_title="Warehouse Opname System", 
    page_icon="📦", 
    layout="wide",
    initial_sidebar_state="collapsed" # UX HP: Menyembunyikan sidebar otomatis agar layar utama luas
)

# Kustomisasi CSS untuk HP (Tombol & Input lebih besar agar mudah ditekan jari)
st.markdown("""
    <style>
    .main { background-color: #f8f9fa; }
    .stButton>button { width: 100%; border-radius: 10px; font-weight: bold; height: 50px; font-size: 16px; }
    div[data-testid="stMetricValue"] { font-size: 24px; font-weight: bold; }
    input { height: 45px !important; font-size: 16px !important; }
    </style>
""", unsafe_allow_html=True)

# Sidebar Navigasi
st.sidebar.title("Navigasi Gudang")
st.sidebar.markdown("---")
menu = st.sidebar.radio(
    "PILIH MENU:", 
    ["🏠 Dashboard & Laporan", "➕ Input Barang Baru", "🔍 Stock Opname Kategori"]
)
st.sidebar.markdown("---")
st.sidebar.caption("Sistem Manajemen Stok Gudang v2.0")

# --- MENU 1: DASHBOARD & LAPORAN ---
if menu == "🏠 Dashboard & Laporan":
    st.markdown("# 📊 Dashboard & Laporan")
    st.markdown("---")
    
    with sqlite3.connect(DB_NAME) as conn:
        df = pd.read_sql_query("SELECT id, nama, kategori, stok_sistem, stok_fisik, selisih, keterangan FROM barang", conn)
    
    if df.empty:
        st.info("💡 Database masih kosong. Silakan tambahkan barang terlebih dahulu di menu **Input Barang Baru** (Buka garis tiga di pojok kiri atas).")
    else:
        # Metrik yang adaptif untuk layar HP (Vertikal jika di HP)
        total_item = len(df)
        total_selisih = len(df[df['selisih'] != 0])
        stok_klop = total_item - total_selisih
        
        c1, c2, c3 = st.columns([1, 1, 1])
        with c1:
            st.metric(label="Total Barang", value=f"{total_item} Pcs")
        with c2:
            st.metric(label="Stok Sesuai", value=f"{stok_klop} Pcs")
        with c3:
            st.metric(label="Stok Selisih", value=f"{total_selisih} Pcs")
            
        st.markdown("### 📋 Semua Daftar Barang")
        cari_global = st.text_input("🔍 Cari barang cepat:", placeholder="Ketik nama barang...")
        if cari_global.strip() != "":
            df_tampil = df[df['nama'].str.contains(cari_global, case=False) | df['kategori'].str.contains(cari_global, case=False)]
        else:
            df_tampil = df
            
        st.dataframe(df_tampil, use_container_width=True, hide_index=True)
        
        st.markdown("### ⚠️ Deteksi Selisih Stok")
        df_selisih = df[df['selisih'] != 0]
        if not df_selisih.empty:
            st.warning(f"Ditemukan {len(df_selisih)} item selisih!")
            st.dataframe(df_selisih[['nama', 'kategori', 'stok_sistem', 'stok_fisik', 'selisih']], use_container_width=True, hide_index=True)
        else:
            st.success("🎉 Semua stok sesuai.")
            
        st.markdown("---")
        st.markdown("### 🗑 Manajemen Hapus Data")
        list_hapus = [f"{row['id']} - {row['nama']} ({row['kategori']})" for index, row in df.iterrows()]
        barang_pilihan_hapus = st.selectbox("Pilih barang untuk dihapus:", list_hapus)
        
        if st.button("Hapus Barang Pilihan", type="primary"):
            id_hapus = int(barang_pilihan_hapus.split(" - ")[0])
            with sqlite3.connect(DB_NAME) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM barang WHERE id = ?", (id_hapus,))
                conn.commit()
            st.success("Barang berhasil dihapus!")
            st.rerun()

# --- MENU 2: INPUT BARANG BARU ---
elif menu == "➕ Input Barang Baru":
    st.markdown("# ➕ Tambah Barang Baru")
    st.markdown("---")
    
    with st.container(border=True):
        with st.form("form_tambah", clear_on_submit=True):
            nama = st.text_input("Nama Barang / Alat", placeholder="Contoh: Helm Safety")
            kategori = st.selectbox("Kategori:", KATEGORI_LIST)
            stok_sistem = st.number_input("Stok Awal Komputer", min_value=0, value=0, step=1)
            
            st.markdown("<br>", unsafe_allow_html=True)
            submit = st.form_submit_button("💾 Simpan Data Barang")
            
            if submit:
                if nama.strip() != "":
                    with sqlite3.connect(DB_NAME) as conn:
                        cursor = conn.cursor()
                        cursor.execute(
                            "INSERT INTO barang (nama, kategori, stok_sistem, stok_fisik, selisih, keterangan) VALUES (?, ?, ?, ?, ?, ?)",
                            (nama.strip(), kategori, stok_sistem, stok_sistem, 0, "")
                        )
                        conn.commit()
                    st.success(f"✅ Sukses mendaftarkan barang baru!")
                else:
                    st.error("❌ Nama barang wajib diisi.")

# --- MENU 3: STOCK OPNAME PER KATEGORI ---
elif menu == "🔍 Stock Opname Kategori":
    st.markdown("# 🔍 Form Opname Lapangan")
    st.markdown("---")
    
    kat_pilihan = st.selectbox("Pilih Kategori Rak:", KATEGORI_LIST)
    cari_opname = st.text_input("🎯 Cari nama barang spesifik:", placeholder="Ketik nama barang...")
    
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        if cari_opname.strip() != "":
            cursor.execute(
                "SELECT id, nama, stok_sistem, stok_fisik, keterangan FROM barang WHERE kategori = ? AND nama LIKE ?", 
                (kat_pilihan, f"%{cari_opname.strip()}%")
            )
        else:
            cursor.execute("SELECT id, nama, stok_sistem, stok_fisik, keterangan FROM barang WHERE kategori = ?", (kat_pilihan,))
        rows = cursor.fetchall()
    
    if not rows:
        st.info(f"ℹ️ Tidak ditemukan data di kategori {kat_pilihan}.")
    else:
        st.subheader("Ketuk barang di bawah untuk mengisi:")
        for row in rows:
            id_brg, nama_brg, s_sistem, s_fisik, ket = row
            status_stok = "✅" if (int(s_fisik) - s_sistem) == 0 else "⚠️"
            
            with st.expander(f"{status_stok} {nama_brg} (Sis: {s_sistem} | Fis: {s_fisik})"):
                with st.form(f"form_opname_{id_brg}"):
                    fisik_input = st.number_input("Jumlah Fisik Riil:", min_value=0, value=int(s_fisik), step=1, key=f"fisik_{id_brg}")
                    ket_input = st.text_input("Catatan Lapangan:", value=str(ket) if ket else "", key=f"ket_{id_brg}")
                    
                    st.markdown("<br>", unsafe_allow_html=True)
                    simpan_opname = st.form_submit_button("🔄 Kirim Hasil Opname")
                    
                    if simpan_opname:
                        selisih_baru = fisik_input - s_sistem
                        with sqlite3.connect(DB_NAME) as conn:
                            cursor = conn.cursor()
                            cursor.execute(
                                "UPDATE barang SET stok_fisik = ?, selisih = ?, keterangan = ? WHERE id = ?",
                                (fisik_input, selisih_baru, ket_input, id_brg)
                            )
                            conn.commit()
                        st.success("Data disimpan!")
                        st.rerun()

st.markdown("<br><hr><center style='color:#888; font-size:12px;'>Warehouse Opname System v2.0</center>", unsafe_allow_html=True)
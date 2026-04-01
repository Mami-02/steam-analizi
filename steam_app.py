import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import requests
from bs4 import BeautifulSoup
import os

# --- 1. BEĞENİLME DURUMU İÇİN BEAUTIFULSOUP ---
def steam_begeni_kazima():
    url = "https://store.steampowered.com/search/?filter=topsellers"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    try:
        response = requests.get(url, headers=headers, timeout=12)
        soup = BeautifulSoup(response.text, 'html.parser')
        liste = []
        rows = soup.find_all('a', class_='search_result_row')
        
        for row in rows[:15]:
            isim = row.find('span', class_='title').text
            # Beğeni durumunu tooltip içinden çekiyoruz
            review_div = row.find('span', class_='search_review_summary')
            puan = review_div['data-tooltip-html'].split('<br>')[0] if review_div and 'data-tooltip-html' in review_div.attrs else "Yorum Yok"
            
            liste.append({"Oyun Adı": isim, "Beğenilme Durumu": puan})
        return pd.DataFrame(liste)
    except:
        return pd.DataFrame()

# --- 2. AYARLAR VE VERİ ---
st.set_page_config(page_title="Steam Pazar Analizi", layout="wide")
csv_yolu = 'steam_data_2026.csv'

if not os.path.exists(csv_yolu):
    st.error(f"'{csv_yolu}' dosyası bulunamadı!")
    st.stop()

df = pd.read_csv(csv_yolu)
df.columns = df.columns.str.strip()

# Tarih Sütunu Ayarla
t_col = next((c for c in ['Release_Date', 'Date', 'Tarih'] if c in df.columns), None)
if t_col:
    df['Release_Date'] = pd.to_datetime(df[t_col])
else:
    df['Release_Date'] = pd.date_range(start='2024-01-01', periods=len(df), freq='D')

# --- 3. SOL MENÜ (FİLTRELER) ---
st.sidebar.header("🔍 Analiz Ayarları")

# Zaman Periyodu
periyot = st.sidebar.selectbox("Analiz Periyodu:", ["Yıllık", "Aylık", "Haftalık"])
p_map = {"Yıllık": "YE", "Aylık": "ME", "Haftalık": "W"}

# Tür Seçimi
if 'Genre' in df.columns:
    secilen_turler = st.sidebar.multiselect("Türler:", df['Genre'].unique(), default=df['Genre'].unique())
    df_f = df[df['Genre'].isin(secilen_turler)].copy()
else:
    df_f = df.copy()

# --- 4. ANA EKRAN ---
st.title("🛡️ Steam 2026 Pazar İstihbarat Paneli")
tab1, tab2 = st.tabs(["📊 Arşiv Analizi (Grafik + Liste)", "📡 Canlı Beğeni Durumları (BS4)"])

with tab1:
    if not df_f.empty:
        # GRAFİK (Üstte)
        st.subheader("Popülerlik Grafiği (Zirve Oyuncu)")
        chart_data = df_f.nlargest(15, 'Peak_Players')
        fig, ax = plt.subplots(figsize=(10, 7))
        sns.barplot(x='Peak_Players', y='Game_Name', data=chart_data, palette='magma', ax=ax)
        st.pyplot(fig)

        # ZAMAN BAZLI ANALİZ TABLOSU (Ortada)
        st.subheader(f"📅 {periyot} Bazlı Pazar Özeti")
        df_temp = df_f.set_index('Release_Date')
        ozet = df_temp.resample(p_map[periyot]).agg({'Game_Name': 'count', 'Peak_Players': 'mean'}).fillna(0)
        ozet.columns = ['Yeni Oyun Sayısı', 'Ort. Oyuncu']
        st.dataframe(ozet.T, use_container_width=True) # Tabloyu yan çevirip şık gösterdik

        # LİSTE (En Altta)
        st.subheader("📋 Detaylı Oyun Listesi")
        st.dataframe(df_f, use_container_width=True)
    else:
        st.warning("Veri bulunamadı.")

with tab2:
    st.subheader("Steam Mağazasından Canlı Beğeni Analizi")
    st.info("Bu bölüm BeautifulSoup ile Steam'in gerçek mağaza verilerini tarar.")
    if st.button("ŞİMDİ BEĞENİ DURUMLARINI KAZI"):
        with st.spinner('Steam verileri alınıyor...'):
            canli_df = steam_begeni_kazima()
            if not canli_df.empty:
                st.balloons()
                st.success(f"🔥 Şu Anki Lider: {canli_df.iloc[0, 0]}")
                st.table(canli_df)
            else:
                st.error("Steam bağlantısı reddedildi.")

st.sidebar.write("---")
st.sidebar.write(f"Geliştirici: Muhammet")
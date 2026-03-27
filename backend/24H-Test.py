import requests
import pandas as pd
import numpy as np
import joblib
import tensorflow as tf
import matplotlib.pyplot as plt
import ta
from sklearn.metrics import mean_absolute_error

# 1. Model ve Scaler Yukleme
print("Model (24h) ve Scaler yukleniyor...")
model = tf.keras.models.load_model('coin_brain_24h.h5', compile=False)
scaler_x = joblib.load('scaler_pro_24h.pkl')

# 2. Veri Cekme
API_KEY = "965ee0e655bb14cafbb34f31079e1e72b66336e705e2d7f6dc2603418e997c8f"
print("Test verileri indiriliyor (Son 1000 saat)...")
url = f"https://min-api.cryptocompare.com/data/v2/histohour?fsym=BTC&tsym=USD&limit=1000&api_key={API_KEY}"
raw_data = requests.get(url).json().get("Data", {}).get("Data", [])
df = pd.DataFrame(raw_data)

# 3. Veri Hazirligi ve Feature Engineering
print("Destek/Direnc ve indikatorler test icin hazirlaniyor...")
df['RSI'] = ta.momentum.RSIIndicator(df['close'], window=14).rsi()
df['MACD'] = ta.trend.MACD(df['close']).macd()

df['Res_24h'] = df['high'].rolling(window=24).max()
df['Sup_24h'] = df['low'].rolling(window=24).min()
df['Res_168h'] = df['high'].rolling(window=168).max()
df['Sup_168h'] = df['low'].rolling(window=168).min()

df['Dist_Res_24h'] = (df['Res_24h'] - df['close']) / df['close']
df['Dist_Sup_24h'] = (df['close'] - df['Sup_24h']) / df['close']

df['ATR'] = ta.volatility.AverageTrueRange(df['high'], df['low'], df['close'], window=14).average_true_range()
df['ADX'] = ta.trend.ADXIndicator(df['high'], df['low'], df['close'], window=14).adx()

df = df.dropna()

features = [
    'close', 'volumeto', 'RSI', 'MACD', 'ATR', 'ADX',
    'Dist_Res_24h', 'Dist_Sup_24h', 'Res_168h', 'Sup_168h',
    'high', 'low', 'open'
]

X_raw = df[features].values
prices_actual = df['close'].values

# 4. Tahmin Dongusu
print("Test basladi: Gecmis veriler uzerinden 24 saat sonrasi tahmin ediliyor...")
X_scaled = scaler_x.transform(X_raw)

PENCERE = 168 
TEST_SIZE = 100 
TARGET_OFFSET = 24

start_index = len(X_scaled) - TEST_SIZE - TARGET_OFFSET

# GRAFIK ICIN DUZELTME:
# Cizgilerin tam olarak ayni noktadan baslamasi icin testin yapildigi
# ilk anki gercek fiyati listelerin baslangic noktasi yapiyoruz.
ilk_gercek_fiyat = prices_actual[start_index - 1]

tahmin_fiyatlar = [ilk_gercek_fiyat]
gercek_fiyatlar = [ilk_gercek_fiyat]

for i in range(start_index, len(X_scaled) - TARGET_OFFSET):
    pencere_verisi = X_scaled[i-PENCERE:i]
    X_input = np.array([pencere_verisi])
    
    predicted_return = model.predict(X_input, verbose=0)[0][0]
    
    su_anki_fiyat = prices_actual[i-1]
    
    tahmin_fiyat_24h = su_anki_fiyat * (1 + predicted_return)
    gercek_fiyat_24h = prices_actual[i - 1 + TARGET_OFFSET]
    
    tahmin_fiyatlar.append(tahmin_fiyat_24h)
    gercek_fiyatlar.append(gercek_fiyat_24h)

# 5. Sonuclar
# Sapma hesaplanirken, grafigin baslangic noktasini (ilk fiyati) dahil etmiyoruz
mae = mean_absolute_error(gercek_fiyatlar[1:], tahmin_fiyatlar[1:])
print("\n" + "="*45)
print("24 SAATLIK MODEL TEST SONUCLARI")
print(f"Ortalama Dolar Sapmasi: ${mae:.2f}")
print(f"Hata Orani: %{(mae/np.mean(gercek_fiyatlar[1:]))*100:.4f}")
print("="*45 + "\n")

# 6. Gorsellestirme
plt.figure(figsize=(12,6))
plt.plot(gercek_fiyatlar, color='blue', label='Gercek Fiyat', linewidth=2)
plt.plot(tahmin_fiyatlar, color='red', label='Model Tahmini', linestyle='--')

# Baslangic noktasini grafikte ayrica belirtelim
plt.plot(0, ilk_gercek_fiyat, marker='o', color='black', label='Verilen Ilk Fiyat (Baslangic)')

plt.title('Bitcoin: 24 Saatlik Tahmin ve Gerceklesme Testi')
plt.ylabel('Fiyat ($)')
plt.legend()
plt.grid(True, alpha=0.3)
plt.show()
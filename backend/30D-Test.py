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
scaler_x = joblib.load('scaler_30d.pkl') # Dosya adin pro_24h kaldiysa bunu degistirme

# 2. Veri Cekme
API_KEY = "API-ANAHTARI"
print("Test verileri indiriliyor (Son 2000 saat)...")
url = f"https://min-api.cryptocompare.com/data/v2/histohour?fsym=BTC&tsym=USD&limit=2000&api_key={API_KEY}"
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

# 4. KÖR TAHMİN DÖNGÜSÜ (Blind Prediction)
print("Test basladi: Sadece baslangic degeri verilerek KOR TAHMIN yapiliyor...")
X_scaled = scaler_x.transform(X_raw)

PENCERE = 168 
TARGET_OFFSET = 24
TEST_SIZE = 720 # 30 gun

start_index = len(X_scaled) - TEST_SIZE - TARGET_OFFSET

# Zincirleme hesaplama icin bos listeler (Test boyutu + Offset kadar)
tahmin_fiyat_serisi = np.zeros(TEST_SIZE + TARGET_OFFSET)
gercek_fiyat_serisi = np.zeros(TEST_SIZE + TARGET_OFFSET)

# Senin istedigin: SADECE BASLANGIC DEGERINI VERIYORUZ
# Ilk 24 saatin baz fiyatini gercek fiyattan alip motoru atesliyoruz
for step in range(TARGET_OFFSET):
    tahmin_fiyat_serisi[step] = prices_actual[start_index - 1 + step]
    gercek_fiyat_serisi[step] = prices_actual[start_index - 1 + step]

for step in range(TEST_SIZE):
    i = start_index + step
    pencere_verisi = X_scaled[i-PENCERE:i]
    X_input = np.array([pencere_verisi])
    
    # Model sadece "% kac degisecek" tahmini yapiyor
    predicted_return = model.predict(X_input, verbose=0)[0][0]
    
    # KOR TAHMININ KALBI: Gercek fiyat yerine KENDI urettigi eski tahmini baz aliyor!
    su_anki_baz_fiyat = tahmin_fiyat_serisi[step]
    
    # Kendi urettigi fiyatin uzerine tahmini ekliyor
    tahmin_fiyat_24h = su_anki_baz_fiyat * (1 + predicted_return)
    gercek_fiyat_24h = prices_actual[i - 1 + TARGET_OFFSET]
    
    # Sonuclari 24 saat sonrasinin hucresine kaydediyor
    tahmin_fiyat_serisi[step + TARGET_OFFSET] = tahmin_fiyat_24h
    gercek_fiyat_serisi[step + TARGET_OFFSET] = gercek_fiyat_24h

# 5. Sonuclar (Ilk 24 saatlik hazirlik asamasini hesaba katmiyoruz)
mae = mean_absolute_error(gercek_fiyat_serisi[TARGET_OFFSET:], tahmin_fiyat_serisi[TARGET_OFFSET:])
print("\n" + "="*45)
print("KOR TAHMIN (BLIND TEST) - 1 AYLIK SONUCLAR")
print(f"Ortalama Dolar Sapmasi: ${mae:.2f}")
print(f"Hata Orani: %{(mae/np.mean(gercek_fiyat_serisi[TARGET_OFFSET:]))*100:.4f}")
print("="*45 + "\n")

# 6. Gorsellestirme
plt.figure(figsize=(14,7))

# Grafigi temiz gostermek icin ilk 24 saati kesip aliyoruz
plt.plot(gercek_fiyat_serisi[TARGET_OFFSET:], color='blue', label='Gercek Fiyat', linewidth=1.5)
plt.plot(tahmin_fiyat_serisi[TARGET_OFFSET:], color='red', label='Kor Model Tahmini (Kendi urettigi fiyatlar uzerinden)', linestyle='--', alpha=0.8)

plt.title('Bitcoin: Tamamen Kor Fiyat Tahmini (30 Gunluk)')
plt.ylabel('Fiyat ($)')
plt.legend()
plt.grid(True, alpha=0.3)
plt.show()
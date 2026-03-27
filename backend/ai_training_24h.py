import requests
import pandas as pd
import numpy as np
import ta
import joblib
import time
from sklearn.preprocessing import StandardScaler
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, Input, Bidirectional
from tensorflow.keras.optimizers import Adam
import matplotlib.pyplot as plt

# ==========================================
# 1. VERİ HASADI (30.000 SAAT)
# ==========================================
API_KEY = "API-ANAHTARI"
COIN = "BTC"
TOTAL_HOURS = 30000 
all_data = []
last_timestamp = None

print(f"🚀 Pro Trader Modeli için veri toplama başladı...")

for i in range(TOTAL_HOURS // 2000):
    to_ts = f"&toTs={last_timestamp}" if last_timestamp else ""
    url = f"https://min-api.cryptocompare.com/data/v2/histohour?fsym={COIN}&tsym=USD&limit=2000{to_ts}&api_key={API_KEY}"
    response = requests.get(url).json()
    data_chunk = response.get("Data", {}).get("Data", [])
    if not data_chunk: break
    all_data = data_chunk + all_data
    last_timestamp = data_chunk[0]['time']
    print(f"📥 {len(all_data)} saat toplandı...")
    time.sleep(0.2)

df = pd.DataFrame(all_data)

# ==========================================
# 2. GELİŞMİŞ FEATURE ENGINEERING (Destek, Direnç, Formasyon)
# ==========================================
print("🛠️ Destek/Direnç ve Formasyonel veriler işleniyor...")

# A. TEMEL İNDİKATÖRLER (Eksik olanlar eklendi!)
df['RSI'] = ta.momentum.RSIIndicator(df['close'], window=14).rsi()
df['MACD'] = ta.trend.MACD(df['close']).macd()

# B. DESTEK & DİRENÇ (Yakın seviyeler)
df['Res_24h'] = df['high'].rolling(window=24).max()
df['Sup_24h'] = df['low'].rolling(window=24).min()
df['Res_168h'] = df['high'].rolling(window=168).max()
df['Sup_168h'] = df['low'].rolling(window=168).min()

# Fiyata olan uzaklıklar
df['Dist_Res_24h'] = (df['Res_24h'] - df['close']) / df['close']
df['Dist_Sup_24h'] = (df['close'] - df['Sup_24h']) / df['close']

# C. VOLATİLİTE VE TREND (Formasyon yakalamak için)
df['ATR'] = ta.volatility.AverageTrueRange(df['high'], df['low'], df['close'], window=14).average_true_range()
df['ADX'] = ta.trend.ADXIndicator(df['high'], df['low'], df['close'], window=14).adx()

# D. HEDEF: 24 Saat Sonraki Değişim (Direct Forecasting)
TARGET_OFFSET = 24
df['Target_Return'] = df['close'].pct_change(TARGET_OFFSET).shift(-TARGET_OFFSET)

df = df.dropna()

# Yeni Özellik Listesi (Toplam 13 Özellik)
features = [
    'close', 'volumeto', 'RSI', 'MACD', 'ATR', 'ADX',
    'Dist_Res_24h', 'Dist_Sup_24h', 'Res_168h', 'Sup_168h',
    'high', 'low', 'open'
]

X_data = df[features].values
y_data = df['Target_Return'].values

# ==========================================
# 3. ÖLÇEKLENDİRME VE PENCERELEME
# ==========================================
scaler_x = StandardScaler()
X_scaled = scaler_x.fit_transform(X_data)
joblib.dump(scaler_x, 'scaler_pro_24h.pkl')

PENCERE = 168 # 1 haftalık hafıza
X_final, y_final = [], []

for i in range(PENCERE, len(X_scaled) - TARGET_OFFSET):
    X_final.append(X_scaled[i-PENCERE:i])
    y_final.append(y_data[i])

X_final, y_final = np.array(X_final), np.array(y_final)

split = int(len(X_final) * 0.9)
X_train, X_test = X_final[:split], X_final[split:]
y_train, y_test = y_final[:split], y_final[split:]

# ==========================================
# 4. MODEL MİMARİSİ
# ==========================================
print("🧠 Pro Trader Brain inşa ediliyor...")
model = Sequential([
    Input(shape=(X_train.shape[1], X_train.shape[2])),
    Bidirectional(LSTM(units=128, return_sequences=True)),
    Dropout(0.3),
    Bidirectional(LSTM(units=64, return_sequences=False)),
    Dropout(0.3),
    Dense(units=32, activation='relu'),
    Dense(units=1)
])

model.compile(optimizer=Adam(learning_rate=0.0005), loss='mse')

# ==========================================
# 5. EĞİTİM
# ==========================================
print("🚀 Pro Trader Modeli Eğitimi Başladı...")
history = model.fit(
    X_train, y_train, 
    epochs=50, 
    batch_size=64, 
    validation_data=(X_test, y_test),
    verbose=1
)

model.save("coin_brain_24h.h5")
print("\n🏆 Pro Model 'coin_brain_24h.h5' olarak kaydedildi!")
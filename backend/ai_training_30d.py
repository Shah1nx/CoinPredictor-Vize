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

# 1. Veri Hasadi (30.000 Saat)
API_KEY = "API-ANAHTARI"
COIN = "BTC"
TOTAL_HOURS = 30000 
all_data = []
last_timestamp = None

print("30 Gunluk Model icin veri toplama basladi...")

for i in range(TOTAL_HOURS // 2000):
    to_ts = f"&toTs={last_timestamp}" if last_timestamp else ""
    url = f"https://min-api.cryptocompare.com/data/v2/histohour?fsym={COIN}&tsym=USD&limit=2000{to_ts}&api_key={API_KEY}"
    response = requests.get(url).json()
    data_chunk = response.get("Data", {}).get("Data", [])
    if not data_chunk: break
    all_data = data_chunk + all_data
    last_timestamp = data_chunk[0]['time']
    print(f"{len(all_data)} saat toplandi...")
    time.sleep(0.2)

df = pd.DataFrame(all_data)

# 2. Gelismis Feature Engineering (Uzun Vade Destek/Direnc)
print("Aylik Destek/Direnc ve formasyon verileri isleniyor...")

df['RSI'] = ta.momentum.RSIIndicator(df['close'], window=14).rsi()
df['MACD'] = ta.trend.MACD(df['close']).macd()

# 1 Aylik (720h) ve 3 Aylik (2160h) ana destek ve direnc duvarlari
df['Res_720h'] = df['high'].rolling(window=720).max()
df['Sup_720h'] = df['low'].rolling(window=720).min()
df['Res_2160h'] = df['high'].rolling(window=2160).max()
df['Sup_2160h'] = df['low'].rolling(window=2160).min()

df['Dist_Res_720h'] = (df['Res_720h'] - df['close']) / df['close']
df['Dist_Sup_720h'] = (df['close'] - df['Sup_720h']) / df['close']

df['ATR'] = ta.volatility.AverageTrueRange(df['high'], df['low'], df['close'], window=14).average_true_range()
df['ADX'] = ta.trend.ADXIndicator(df['high'], df['low'], df['close'], window=14).adx()

# Hedef: Tam 30 Gun (720 Saat) Sonrasi
TARGET_OFFSET = 720
df['Target_Return'] = df['close'].pct_change(TARGET_OFFSET).shift(-TARGET_OFFSET)

df = df.dropna()

features = [
    'close', 'volumeto', 'RSI', 'MACD', 'ATR', 'ADX',
    'Dist_Res_720h', 'Dist_Sup_720h', 'Res_2160h', 'Sup_2160h',
    'high', 'low', 'open'
]

X_data = df[features].values
y_data = df['Target_Return'].values

# 3. Olceklendirme ve Pencereleme
scaler_x = StandardScaler()
X_scaled = scaler_x.fit_transform(X_data)
joblib.dump(scaler_x, 'scaler_30d.pkl')

PENCERE = 720 # Modelin gecmise bakis acisi da 30 gun olmali
X_final, y_final = [], []

for i in range(PENCERE, len(X_scaled) - TARGET_OFFSET):
    X_final.append(X_scaled[i-PENCERE:i])
    y_final.append(y_data[i])

X_final, y_final = np.array(X_final), np.array(y_final)

split = int(len(X_final) * 0.9)
X_train, X_test = X_final[:split], X_final[split:]
y_train, y_test = y_final[:split], y_final[split:]

# 4. Model Mimarisi
print("30 Gunluk Beyin insa ediliyor...")
model = Sequential([
    Input(shape=(X_train.shape[1], X_train.shape[2])),
    Bidirectional(LSTM(units=128, return_sequences=True)),
    Dropout(0.3),
    Bidirectional(LSTM(units=64, return_sequences=False)),
    Dropout(0.3),
    Dense(units=32, activation='relu'),
    Dense(units=1)
])

# Uzun vadeli trendleri ogrenirken hata yapmamasi icin ogrenme oranini biraz yavaslattik
model.compile(optimizer=Adam(learning_rate=0.0003), loss='mse')

# 5. Egitim
print("30 Gunluk Model egitimi basladi...")
history = model.fit(
    X_train, y_train, 
    epochs=50, 
    batch_size=32, # Uzun pencere yuzunden RAM sismesin diye 64'ten 32'ye dusuruldu
    validation_data=(X_test, y_test),
    verbose=1
)

model.save("coin_brain_30d.h5")
print("\nModel 'coin_brain_30d.h5' olarak kaydedildi!")
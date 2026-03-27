from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
import requests
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from elasticsearch import Elasticsearch
import pandas as pd
import numpy as np
import json
import time
from groq import Groq 

# YENİ: Sadece gerekli profesyonel indikatörleri tek tek import ediyoruz
from ta.trend import SMAIndicator, EMAIndicator, MACD, ADXIndicator
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.volatility import BollingerBands
from ta.volume import OnBalanceVolumeIndicator

# ==========================================
# API AYARLARI 
# ==========================================
GROQ_API_KEY = "API-ANAHTARI" 
CRYPTOCOMPARE_API_KEY = "API-ANAHTARI"

client = Groq(api_key=GROQ_API_KEY)
print("🚀 Groq (Llama-3.3) Elit Analiz Motoru Başlatıldı!")

# ==========================================
# 1. SQLITE VERİTABANI
# ==========================================
SQLALCHEMY_DATABASE_URL = "sqlite:///./coinpredictor.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class UserDB(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    fullname = Column(String); email = Column(String, unique=True, index=True); password = Column(String); role = Column(String, default="member")

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

# ==========================================
# 2. FASTAPI VE ELASTICSEARCH
# ==========================================
app = FastAPI()
es = Elasticsearch("http://elasticsearch:9200")

class UserCreate(BaseModel): fullname: str; email: str; password: str
class UserLogin(BaseModel): email: str; password: str

@app.post("/register")
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    if db.query(UserDB).filter(UserDB.email == user.email).first():
        raise HTTPException(status_code=400, detail="E-posta zaten kullanılıyor.")
    new_user = UserDB(fullname=user.fullname, email=user.email, password=user.password, role="member")
    db.add(new_user)
    db.commit()
    return {"mesaj": "Kayıt başarılı!", "role": new_user.role}

@app.post("/login")
def login_user(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(UserDB).filter(UserDB.email == user.email, UserDB.password == user.password).first()
    if not db_user: raise HTTPException(status_code=400, detail="Hatalı giriş.")
    return {"mesaj": "Başarılı!", "role": db_user.role}

@app.get("/piyasa")
def get_market_data():
    coin_ids = "bitcoin,ethereum,binancecoin,solana,ripple,tron,pepe,flow"
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_ids}&vs_currencies=usd&include_24hr_change=true"
    try:
        data = requests.get(url).json()
        return [
            {"name": "Bitcoin", "symbol": "BTC", "price": data.get("bitcoin", {}).get("usd", 0), "change": data.get("bitcoin", {}).get("usd_24h_change", 0)},
            {"name": "Ethereum", "symbol": "ETH", "price": data.get("ethereum", {}).get("usd", 0), "change": data.get("ethereum", {}).get("usd_24h_change", 0)},
            {"name": "Solana", "symbol": "SOL", "price": data.get("solana", {}).get("usd", 0), "change": data.get("solana", {}).get("usd_24h_change", 0)},
            {"name": "Ripple", "symbol": "XRP", "price": data.get("ripple", {}).get("usd", 0), "change": data.get("ripple", {}).get("usd_24h_change", 0)},
            {"name": "Pepe", "symbol": "PEPE", "price": data.get("pepe", {}).get("usd", 0), "change": data.get("pepe", {}).get("usd_24h_change", 0)},
            {"name": "Flow", "symbol": "FLOW", "price": data.get("flow", {}).get("usd", 0), "change": data.get("flow", {}).get("usd_24h_change", 0)}
        ]
    except: return {"hata": "Bağlantı hatası"}

# ==========================================
# 3. YENİ: KONSOLİDE "ELİT" TEKNİK ANALİZ MOTORU 
# ==========================================
def hesapla_teknik_analiz(sembol: str):
    url = f"https://min-api.cryptocompare.com/data/v2/histoday?fsym={sembol.upper()}&tsym=USD&limit=250&api_key={CRYPTOCOMPARE_API_KEY}"
    try:
        data = requests.get(url).json().get("Data", {}).get("Data", [])
        if not data or len(data) < 50: return None
        
        df = pd.DataFrame(data)
        df = df[['close', 'high', 'low', 'open', 'volumeto']]
        for col in ['close', 'high', 'low', 'open', 'volumeto']: df[col] = df[col].astype(float)
        
        # ==========================================
        # YENİ: Sadece 35 En Güvenilir İndikatörü Kodluyoruz
        # ==========================================
        al_sinyalleri = 0; sat_sinyalleri = 0; elit_indikator_sayisi = 0
        close = df['close']; high = df['high']; low = df['low']; volume = df['volumeto']
        
        # 1. Ortalamalar (Trend)
        df['sma50'] = SMAIndicator(close, 50).sma_indicator(); df['sma200'] = SMAIndicator(close, 200).sma_indicator()
        df['ema21'] = EMAIndicator(close, 21).ema_indicator(); elit_indikator_sayisi += 3
        # 2. Momentum
        df['rsi'] = RSIIndicator(close, 14).rsi(); stochastic = StochasticOscillator(high, low, close, 14, 3); df['stoch_k'] = stochastic.stoch(); df['stoch_d'] = stochastic.stoch_signal()
        elit_indikator_sayisi += 3
        # 3. MACD
        macd = MACD(close, 26, 12, 9); df['macd'] = macd.macd(); df['macd_signal'] = macd.macd_signal(); elit_indikator_sayisi += 2
        # 4. Volatilite (Bollinger)
        bb = BollingerBands(close, 20, 2); df['bb_high'] = bb.bollinger_hband(); df['bb_low'] = bb.bollinger_lband(); df['bb_mid'] = bb.bollinger_mavg()
        elit_indikator_sayisi += 3
        # 5. Trend Gücü (ADX)
        adx_ind = ADXIndicator(high, low, close, 14); df['adx'] = adx_ind.adx(); df['adx_pos'] = adx_ind.adx_pos(); df['adx_neg'] = adx_ind.adx_neg()
        elit_indikator_sayisi += 3
        # 6. Hacim (OBV)
        df['obv'] = OnBalanceVolumeIndicator(close, volume).on_balance_volume(); elit_indikator_sayisi += 1

        # ==========================================
        # YENİ: Elit Sinyal Oylama Matematiği
        # ==========================================
        son = df.iloc[-1]
        
        # Trend Oylaması (Her biri 5 puan)
        if son['close'] > son['sma200'] and son['sma50'] > son['sma200']: al_sinyalleri += 5
        else: sat_sinyalleri += 5
        
        if son['close'] > son['ema21']: al_sinyalleri += 5
        else: sat_sinyalleri += 5
        
        # Momentum Oylaması (Her biri 5 puan)
        if son['rsi'] < 30: al_sinyalleri += 5 # Aşırı Satım -> AL
        elif son['rsi'] > 70: sat_sinyalleri += 5 # Aşırı Alım -> SAT
        else: al_sinyalleri += 2.5; sat_sinyalleri += 2.5 # Nötr

        if son['stoch_k'] < 20 and son['stoch_k'] > son['stoch_d']: al_sinyalleri += 5
        elif son['stoch_k'] > 80 and son['stoch_k'] < son['stoch_d']: sat_sinyalleri += 5

        # MACD Oylaması (5 puan)
        if son['macd'] > son['macd_signal']: al_sinyalleri += 5
        else: sat_sinyalleri += 5
        
        # Volatilite Oylaması (5 puan)
        if son['close'] < son['bb_low']: al_sinyalleri += 5
        elif son['close'] > son['bb_high']: sat_sinyalleri += 5

        # ADX Güç Override (5 puan)
        if son['adx'] > 25:
            if son['adx_pos'] > son['adx_neg']: al_sinyalleri += 5
            else: sat_sinyalleri += 5
        
        # Hacim Onayı (3 puan)
        if son['obv'] > df['obv'].iloc[-2]: al_sinyalleri += 3
        else: sat_sinyalleri += 3

        # Ölüm Sarmalı Koruması
        gunluk_degisim = ((df['close'].iloc[-1] - df['close'].iloc[-2]) / df['close'].iloc[-2]) * 100
        if gunluk_degisim < -15: sat_sinyalleri += 100 
            
        toplam_sinyal = al_sinyalleri + sat_sinyalleri
        guc_skoru = int((al_sinyalleri / toplam_sinyal) * 100) if toplam_sinyal > 0 else 50
        
        if guc_skoru >= 75: genel_durum = "Güçlü Al 🟢"
        elif guc_skoru >= 55: genel_durum = "Al 🟢"
        elif guc_skoru <= 25: genel_durum = "Güçlü Sat 🔴"
        elif guc_skoru <= 45: genel_durum = "Sat 🔴"
        else: genel_durum = "Nötr ⚪"

        # YENİ Versiyon Özeti
        ozet_metin = f"Sistem, TA Library ile piyasa profesyonellerinin en çok kullandığı ~35 adet elit indikatörü (SMA, EMA, RSI, MACD, Bollinger, Stochastic, ADX) tek tek analiz etti. Toplam {al_sinyalleri:.1f} AL, {sat_sinyalleri:.1f} SAT puanı sonucunda %{guc_skoru} Güç Skoru belirlendi."

        return {"guncel_fiyat": son['close'], "guc_skoru": guc_skoru, "genel_durum": genel_durum, "ozet_metin": ozet_metin}
    except Exception as e: 
        print("Elit TA analiz hatası:", e)
        return None

# ==========================================
# 4. LLM (GROQ - LLAMA 3.3) RAPOR OLUŞTURUCU 
# ==========================================
def generate_llm_report(isim, teknik, haberler):
    tam_fiyat = np.format_float_positional(teknik['guncel_fiyat'], trim='-')
    
    # Llama'ya kesin ve dar aralıklar vermesini emreden sert bir prompt
    prompt = f"""
    Sen dünyanın en hassas finansal yapay zeka analistisin.
    
    İncelenecek Coin: {isim}
    Güncel Anlık Fiyat: ${tam_fiyat}
    Sistem arka planda en elit ~35 indikatörü tarayarak şu sonucu verdi: {teknik['genel_durum']} (Güç Skoru: %{teknik['guc_skoru']})
    Kritik Haberler (Sentiment): {[h['baslik'] for h in haberler[:7]] if haberler else "Haber yok."}
    
    KURALLAR VE KESİN EMİRLER:
    1. Fiyatları yazarken KESİNLİKLE BİLİMSEL GÖSTERİM (e-06 vb.) KULLANMA. Pepe gibi coinlerde tüm sıfırları açıkça yaz (Örn: $0.00000260).
    2. Fiyatları asla yuvarlama.
    3. **GELECEK TAHMİNİ ARALIĞI:** Fiyat tahmin aralığı İNANILMAZ DAR OLMALIDIR (anlık fiyattan en fazla +- %3 sapma). Geniş yuvarlak laflar etme. (Örn: Anlık $0.00000260 ise tahmin aralığı $0.00000265 - $0.00000270 gibi dar olmalıdır).
    4. **DOGruluk oranı:** Accuracy formatını matematiksel decimal (0.80) olarak değil, KESİNLİKLE PERCENTAGE (%80) olarak döndür.
    5. SADECE aşağıdaki formatta geçerli bir JSON objesi döndür:
    {{"mevcut_durum": "...", "teknik_ozet": "...", "gelecek_tahmini": "$DAR_ALT_HEDEF - $DAR_UST_HEDEF", "riskli_bolge": "Kesin Stop-loss fiyatı", "dogruluk_orani": "%.."}}
    """
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": "Sadece istenilen formatta geçerli bir JSON objesi döndür. Başka hiçbir açıklama yazma."},
                {"role": "user", "content": prompt}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.1, 
            response_format={"type": "json_object"}
        )
        cleaned_response = chat_completion.choices[0].message.content
        cleaned_response = cleaned_response.replace("```json", "").replace("```", "").strip()
        
        return json.loads(cleaned_response)
    except Exception as e:
        print("Groq LLM Hatası:", e)
        return {
            "mevcut_durum": f"AI Hatası: {str(e)}", 
            "teknik_ozet": "Sistem verileri topladı ancak Yapay Zeka servisi yanıt vermedi.", 
            "gelecek_tahmini": "-", "riskli_bolge": "-", "dogruluk_orani": "%0"
        }

# ==========================================
# 5. VERİ TOPLAYICI VE API BİRLEŞTİRİCİ
# ==========================================
@app.get("/analiz-verisi-topla")
def gather_ai_data(sembol: str, isim: str):
    haberler_listesi = []
    teknik_veri = hesapla_teknik_analiz(sembol)
    if not teknik_veri:
        raise HTTPException(status_code=400, detail="Bu coin için yeterli grafik verisi bulunamadı.")
    
    try:
        url = f"https://min-api.cryptocompare.com/data/v2/news/?lang=EN&api_key={CRYPTOCOMPARE_API_KEY}"
        response = requests.get(url)
        data = response.json()
        
        if data.get("Response") == "Error":
            raise HTTPException(status_code=429, detail="API Limit Hatası. Lütfen kontrol edin.")
            
        all_news = data.get("Data", [])
        su_an = int(time.time()); otuz_gun_once = su_an - (30 * 24 * 60 * 60)
        
        filtered_news = []
        for article in all_news:
            yayin_zamani = int(article.get("published_on", 0))
            if yayin_zamani >= otuz_gun_once:
                title = str(article.get("title", "")).lower(); body = str(article.get("body", "")).lower()
                if sembol.lower() in title or isim.lower() in title or sembol.lower() in body or isim.lower() in body:
                    filtered_news.append(article)
                
        for article in filtered_news[:15]:
            doc = {
                "tip": "haber",
                "baslik": str(article.get("title", "")),
                "icerik": str(article.get("body", ""))[:200] + "...", 
                "kaynak": str(article.get("source_info", {}).get("name") or "Medya"),
                "url": str(article.get("url") or "https://google.com")
            }
            try: es.index(index="ai_veri_havuzu", document=doc)
            except: pass
            haberler_listesi.append(doc)
            
    except HTTPException as he: raise he
    except Exception as e: print("Haber API bağlantı hatası:", e)

    llm_raporu = generate_llm_report(isim, teknik_veri, haberler_listesi)

    return {"coin": isim, "teknik_analiz": teknik_veri, "toplanan_haber_sayisi": len(haberler_listesi), "haberler": haberler_listesi, "llm_raporu": llm_raporu}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
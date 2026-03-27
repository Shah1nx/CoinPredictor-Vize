# 1. Temel imaj olarak güncel ve hafif bir Python sürümü seçiyoruz
FROM python:3.9-slim

# 2. Konteyner içindeki çalışma dizinini belirliyoruz
WORKDIR /app

# 3. Sistem paketlerini güncelliyoruz (Yapay zeka kütüphaneleri için bazı temel araçlar gerekir)
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 4. Kütüphane listesini konteynerin içine kopyalıyoruz
COPY requirements.txt .

# 5. Gerekli tüm Python kütüphanelerini yüklüyoruz
RUN pip install --no-cache-dir -r requirements.txt

# 6. Kalan tüm dosyalarımızı (kodlarımızı) içeri aktarıyoruz
COPY . .

# 7. Konteyner başladığında çalışacak komut
CMD ["python", "main.py"]
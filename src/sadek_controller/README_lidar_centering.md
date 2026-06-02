# Geliştirilmiş Lidar Ortalama Nodu

Bu geliştirilmiş lidar ortalama nodu, robotun koridorlarda ve dar geçitlerde otomatik olarak ortalanmasını sağlar. Orijinal noda göre önemli iyileştirmeler içerir.

## 🚀 Özellikler

### 🔧 PID Kontrolcü
- **Lateral Kontrol**: Sol-sağ duvarlar arasında ortalama için PID kontrolcü
- **Heading Kontrol**: Yön düzeltmesi için ayrı PID kontrolcü
- **Anti-windup**: Integral windup koruması
- **Dinamik parametre ayarlama**: Runtime'da PID kazançları değiştirilebilir

### 🛡️ Güvenlik Özellikleri
- **Acil Durum Durdurma**: Çok yakın engeller için otomatik durdurma
- **Scan Timeout Kontrolü**: Laser scan verisi gelmezse güvenli durdurma
- **Minimum Hız Koruması**: Çok yavaş hareket için alt sınır
- **Güvenlik Durumu Yayınlama**: `/~/safety_status` topic'i ile güvenlik bilgisi

### 📊 İzleme ve Debug
- **Hata Yayınlama**: Lateral ve heading hataları ayrı topic'lerde
- **Detaylı Loglama**: Her önemli olay için bilgilendirici loglar
- **Parametre Açıklamaları**: Her parametre için detaylı açıklama ve değer aralıkları

### ⚡ Performans İyileştirmeleri
- **Komut Yumuşatma**: Ani hareket değişikliklerini önleme
- **Geliştirilmiş Sektör Hesaplama**: Wrap-around durumları için daha iyi indeks hesaplama
- **Gürültü Filtreleme**: Trimmed mean ile daha güvenilir mesafe hesaplama

## 📋 Parametreler

### Hız Parametreleri
- `forward_speed`: İleri hız (m/s) - Varsayılan: 0.3
- `min_speed`: Minimum hız (m/s) - Varsayılan: 0.05

### Lateral Kontrol PID
- `kp_lateral`: Oransal kazanç - Varsayılan: 1.0
- `ki_lateral`: İntegral kazanç - Varsayılan: 0.1
- `kd_lateral`: Türevsel kazanç - Varsayılan: 0.05

### Heading Kontrol PID
- `kp_heading`: Oransal kazanç - Varsayılan: 1.2
- `ki_heading`: İntegral kazanç - Varsayılan: 0.05
- `kd_heading`: Türevsel kazanç - Varsayılan: 0.02

### Güvenlik Parametreleri
- `min_range`: Minimum geçerli mesafe (m) - Varsayılan: 0.05
- `max_range`: Maksimum geçerli mesafe (m) - Varsayılan: 10.0
- `emergency_stop_distance`: Acil durum durdurma mesafesi (m) - Varsayılan: 0.3

### Sektör Parametreleri
- `side_sector_deg`: Yan sektör yarı genişliği (derece) - Varsayılan: 40.0
- `front_sector_deg`: Ön sektör yarı genişliği (derece) - Varsayılan: 30.0

### Mesafe Eşikleri
- `front_stop_distance`: Önde durma mesafesi (m) - Varsayılan: 0.6
- `front_slow_distance`: Önde yavaşlama mesafesi (m) - Varsayılan: 1.0
- `side_clearance`: İstenen yan mesafe (m) - Varsayılan: 0.6

### Performans Parametreleri
- `max_angular_speed`: Maksimum açısal hız (rad/s) - Varsayılan: 1.2
- `smoothing_factor`: Komut yumuşatma faktörü (0-1) - Varsayılan: 0.7

## 🎯 Kullanım

### Launch ile Çalıştırma
```bash
# Temel kullanım
ros2 launch sadek_controller lidar_centering.launch.py

# Özel parametrelerle
ros2 launch sadek_controller lidar_centering.launch.py \
    scan_topic:=/my_scan \
    cmd_vel_topic:=/my_cmd_vel \
    forward_speed:=0.5
```

### Manuel Çalıştırma
```bash
# Parametre dosyası ile
ros2 run sadek_controller lidar_centering \
    --ros-args \
    --params-file src/sadek_controller/config/lidar_centering_params.yaml

# Tek tek parametre ile
ros2 run sadek_controller lidar_centering \
    --ros-args \
    -p forward_speed:=0.4 \
    -p kp_lateral:=1.5
```

## 📡 Topic'ler

### Subscriptions
- `/scan` (sensor_msgs/LaserScan): Laser tarama verisi

### Publications
- `/cmd_vel` (geometry_msgs/Twist): Hareket komutları
- `~/lateral_error` (std_msgs/Float32): Yan hata değeri
- `~/heading_error` (std_msgs/Float32): Yön hata değeri
- `~/safety_status` (std_msgs/Bool): Güvenlik durumu

## 🔧 PID Ayarı

### Lateral Kontrol Ayarı
1. **P (Proportional)**: Başlangıçta 1.0 ile başlayın
   - Çok düşük: Yavaş tepki
   - Çok yüksek: Salınım, titreme
2. **I (Integral)**: 0.1 ile başlayın
   - Kalıcı hataları düzeltir
   - Çok yüksek: Aşırı tepki
3. **D (Derivative)**: 0.05 ile başlayın
   - Salınımları azaltır
   - Çok yüksek: Gürültüye duyarlılık

### Heading Kontrol Ayarı
- Genellikle lateral kontrolcüden daha düşük değerler kullanın
- `kp_heading` < `kp_lateral` olmalı

## 🚨 Güvenlik Özellikleri

### Acil Durum Durdurma
- Ön sektörde 0.3m'den yakın engel tespit edilirse otomatik durdurma
- Robot tamamen durur ve güvenlik durumu `false` olarak yayınlanır

### Scan Timeout
- 0.5 saniye boyunca laser scan verisi gelmezse güvenli durdurma
- Bu, laser sensör arızası veya bağlantı kopması durumlarında koruma sağlar

### Hız Sınırları
- Minimum hız koruması ile çok yavaş hareket önlenir
- Maksimum açısal hız sınırı ile ani dönüşler kontrol edilir

## 📊 İzleme ve Debug

### Hata Değerlerini İzleme
```bash
# Lateral hata
ros2 topic echo /lidar_centering_node/lateral_error

# Heading hata
ros2 topic echo /lidar_centering_node/heading_error

# Güvenlik durumu
ros2 topic echo /lidar_centering_node/safety_status
```

### Log Seviyesi Ayarlama
```bash
# Debug logları için
ros2 run sadek_controller lidar_centering \
    --ros-args \
    --log-level lidar_centering_node:=debug
```

## 🔍 Sorun Giderme

### Robot Salınım Yapıyor
- `kp_lateral` ve `kp_heading` değerlerini azaltın
- `kd_lateral` ve `kd_heading` değerlerini artırın
- `smoothing_factor` değerini artırın

### Robot Çok Yavaş Tepki Veriyor
- `kp_lateral` ve `kp_heading` değerlerini artırın
- `smoothing_factor` değerini azaltın

### Acil Durum Durdurma Çok Sık Tetikleniyor
- `emergency_stop_distance` değerini artırın
- `front_stop_distance` değerini artırın

### Yan Duvarlardan Çok Uzak Kalıyor
- `side_clearance` değerini azaltın
- `kp_lateral` değerini artırın

## 📈 Performans İpuçları

1. **Sektör Genişlikleri**: Çok dar sektörler gürültüye duyarlı, çok geniş sektörler tepkiyi yavaşlatır
2. **PID Ayarı**: Önce P, sonra D, en son I parametresini ayarlayın
3. **Hız Ayarı**: Yüksek hızlarda daha agresif PID değerleri gerekebilir
4. **Yumuşatma**: `smoothing_factor` değeri 0.7 civarında optimal performans sağlar

## 🔄 Güncellemeler

### v2.0 (Mevcut)
- PID kontrolcü eklendi
- Güvenlik özellikleri geliştirildi
- İzleme ve debug özellikleri eklendi
- Parametre açıklamaları ve değer aralıkları eklendi
- Komut yumuşatma eklendi

### v1.0 (Orijinal)
- Temel P kontrolcü
- Basit güvenlik kontrolleri
- Temel sektör hesaplama




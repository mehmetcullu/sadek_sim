# RF2O Laser Odometry with Robot Body Filtering

Bu paket, lidar'ın aracın kendisini görmesini engelleyerek daha doğru odometry çıktısı almak için geliştirilmiştir.

## Problem

Lidar sensörü, aracın kendi gövdesini (robot body) gördüğünde yanlış odometry hesaplamaları yapabilir. Bu durum:
- Yanlış pozisyon tahminleri
- Kararsız hareket
- Düşük kaliteli odometry çıktısı

## Çözüm

### 1. Built-in Filtering (Önerilen)

`rf2o_laser_odometry_simple.launch.py` dosyasını kullanarak:

```bash
ros2 launch rf2o_laser_odometry rf2o_laser_odometry_simple.launch.py
```

**Parametreler:**
- `min_range`: 0.5m - Robot gövdesini filtrelemek için minimum mesafe
- `max_range`: 30.0m - Maksimum mesafe
- `filter_robot_body`: true - Robot gövde filtrelemesini etkinleştir
- `robot_radius`: 0.3m - Robot yarıçapı

### 2. External Laser Filter

`rf2o_laser_odometry.launch.py` dosyasını kullanarak (laser_filters paketi gerekli):

```bash
ros2 launch rf2o_laser_odometry rf2o_laser_odometry.launch.py
```

## Konfigürasyon

### Robot Boyutlarına Göre Ayarlama

Aracınızın boyutlarına göre parametreleri ayarlayın:

```yaml
# Küçük robot (örn: TurtleBot)
min_range: 0.3
robot_radius: 0.2

# Orta boy robot (örn: SADEK)
min_range: 0.5
robot_radius: 0.3

# Büyük robot
min_range: 0.8
robot_radius: 0.5
```

### Açı Filtreleme

Lidar'ın görüş açısını sınırlayabilirsiniz:

```yaml
min_angle: -2.0  # -115 derece
max_angle: 2.0   # 115 derece
```

## Test Etme

1. Launch dosyasını çalıştırın
2. `/scan` ve `/scan_filtered` topic'lerini karşılaştırın
3. RViz'de laser scan'i görselleştirin
4. Odometry çıktısının kalitesini kontrol edin

## Sorun Giderme

### Filtreleme Çok Agresif
- `min_range` değerini azaltın
- `robot_radius` değerini azaltın

### Filtreleme Yetersiz
- `min_range` değerini artırın
- `robot_radius` değerini artırın

### Performans Sorunları
- `freq` değerini düşürün (örn: 5.0 Hz)
- Filtreleme parametrelerini optimize edin




# SADEK Tank Drive Güncellemesi

## Değişiklik Özeti

Arduino kodunuzdaki yeni 6 motorlu tank drive yapısına göre ROS2 serial controller güncellendi.

## Yeni Motor Yapısı

### Arduino Tarafı
- **6 DC Motor**: m1-m6 (3 sol, 3 sağ)
- **Steering tekerleği yok** - sadece tank drive
- **Yeni pin yapısı**: m1_dir/pwm formatında
- **Dönüş mantığı**: Sol/sağ motorlar farklı hızlarda

### Motor Dağılımı
```
Sol Taraf:     Sağ Taraf:
m1 (ön)        m4 (ön)
m2 (orta)      m5 (orta)  
m3 (arka)      m6 (arka)
```

## ROS2 Değişiklikleri

### 1. Parametreler
- `enable_steering`: False (tank drive için)
- `tank_turn_ratio`: 0.5 (dönüş hassasiyeti)

### 2. Yeni Fonksiyonlar
- `calculate_tank_drive_speeds()`: Tank drive hesaplaması
- `velocity_to_pwm()`: Velocity'den PWM'e çevirme
- `send_tank_drive_command()`: Yeni komut formatı

### 3. Komut Protokolü
**Eski**: `STEER:angle,SPEED:speed`
**Yeni**: `TANK:left_pwm,right_pwm`

## Arduino Değişiklikleri

### 1. Yeni Fonksiyon
- `applyTankDrive(leftPWM, rightPWM)`: 6 motoru kontrol eder

### 2. Komut Parsing
- `TANK:` komutlarını parse eder
- Sol/sağ PWM değerlerini ayrı ayrı işler

### 3. Motor Kontrolü
```cpp
// Sol taraf (m1, m2, m3)
if (leftPWM > 0) {
    digitalWrite(m1_dir, HIGH); analogWrite(m1_pwm, leftPWM);
    digitalWrite(m2_dir, HIGH); analogWrite(m2_pwm, leftPWM);
    digitalWrite(m3_dir, HIGH); analogWrite(m3_pwm, leftPWM);
}

// Sağ taraf (m4, m5, m6)
if (rightPWM > 0) {
    digitalWrite(m4_dir, HIGH); analogWrite(m4_pwm, rightPWM);
    digitalWrite(m5_dir, HIGH); analogWrite(m5_pwm, rightPWM);
    digitalWrite(m6_dir, HIGH); analogWrite(m6_pwm, rightPWM);
}
```

## Test Etme

1. **Arduino'yu yükle**: Güncellenmiş kodu Arduino'ya yükleyin
2. **ROS2'yi başlat**: `ros2 run sadek_serial_control sadek_serial_controller`
3. **Test komutu**: `ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.5}, angular: {z: 0.2}}"`

## Beklenen Davranış

- **İleri**: Sol ve sağ motorlar aynı hızda ileri
- **Geri**: Sol ve sağ motorlar aynı hızda geri  
- **Sağa dönüş**: Sol motor hızlı, sağ motor yavaş
- **Sola dönüş**: Sağ motor hızlı, sol motor yavaş
- **Dur**: Tüm motorlar durur

## Debug

Serial monitörde şu mesajları göreceksiniz:
- `TANK_ACK: LEFT=120, RIGHT=100`
- `STATUS: left_pwm=120, right_pwm=100, m1=120, m2=120, m3=120, m4=100, m5=100, m6=100`


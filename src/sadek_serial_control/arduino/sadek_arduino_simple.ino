// İKA BASIT TANK DRIVE KONTROLÜ
// 6 Motor: 3 Sol + 3 Sağ, Sadece İleri Giden Motorlar

// ---------------- DC MOTOR PINLERİ ----------------
#define m1_dir 12
#define m1_pwm 11

#define m2_dir 10
#define m2_pwm 9

#define m3_dir 46
#define m3_pwm 7

#define m4_dir 6
#define m4_pwm 5

#define m5_dir 4
#define m5_pwm 3

#define m6_dir 45
#define m6_pwm 44

// ---------------- RC KANAL PINLERİ ----------------
#define CH2 A2   // ileri/geri (DC)
#define CH1 A1   // sağ/sol (Tank Drive)
#define CH7 A7
#define CH6 A6 

//taret
#define fire 41

// ---------------- DEĞİŞKENLER ----------------
int ileri, donus, atis, frenKomutu;
int mevcutPWM = 0;
int hedefPWM = 0;
const int rampaHizi = 5;

// ROS2 Serial Kontrol
String serialCommand = "";
bool serialCommandComplete = false;
int leftPWM = 0;
int rightPWM = 0;
bool serialControlActive = false;
unsigned long lastSerialTime = 0;
const unsigned long SERIAL_TIMEOUT = 1000; // 1 saniye

void setup() {
  Serial.begin(115200);

  // DC motor pin modları
  pinMode(m1_dir, OUTPUT); pinMode(m1_pwm, OUTPUT);
  pinMode(m2_dir, OUTPUT); pinMode(m2_pwm, OUTPUT);
  pinMode(m3_dir, OUTPUT); pinMode(m3_pwm, OUTPUT);
  pinMode(m4_dir, OUTPUT); pinMode(m4_pwm, OUTPUT);
  pinMode(m5_dir, OUTPUT); pinMode(m5_pwm, OUTPUT);
  pinMode(m6_dir, OUTPUT); pinMode(m6_pwm, OUTPUT);
  
  // RC ve ateş pinleri
  pinMode(CH2, INPUT);
  pinMode(CH1, INPUT);
  pinMode(CH7, INPUT);
  pinMode(CH6, INPUT);
  pinMode(fire, OUTPUT);
  
  Serial.println("SADEK Tank Drive Ready");
  Serial.println("Commands: TANK:left,right or STATUS");
}

void loop() {
  // Serial komut kontrolü
  checkSerialCommands();
  
  // Kontrol modu seçimi
  if (serialControlActive && (millis() - lastSerialTime < SERIAL_TIMEOUT)) {
    // ROS2 Serial Kontrolü
    tankDrive(leftPWM, rightPWM);
  } else {
    // Serial timeout - RC kontrole geçiş
    if (serialControlActive) {
      // İlk geçişte motorları durdur
      leftPWM = 0;
      rightPWM = 0;
      tankDrive(0, 0);
      serialControlActive = false;
      Serial.println("TIMEOUT: RC kontrole geçiliyor");
    }
    // RC Kontrolü
    handleRCControl();
  }
  
  delay(20);
}

void checkSerialCommands() {
  // Serial veri kontrolü
  while (Serial.available()) {
    char inChar = (char)Serial.read();
    if (inChar == '\n') {
      parseCommand(serialCommand);
      serialCommand = "";
    } else {
      serialCommand += inChar;
    }
  }
}

void parseCommand(String command) {
  command.trim();
  
  if (command.startsWith("TANK:")) {
    // TANK:left,right formatı
    int commaIndex = command.indexOf(',');
    if (commaIndex > 0) {
      leftPWM = command.substring(5, commaIndex).toInt();
      rightPWM = command.substring(commaIndex + 1).toInt();
      
      // PWM sınırları
      leftPWM = constrain(leftPWM, -150, 150);
      rightPWM = constrain(rightPWM, -150, 150);
      
      serialControlActive = true;
      lastSerialTime = millis();
      
      Serial.print("TANK_OK:"); 
      Serial.print(leftPWM); 
      Serial.print(","); 
      Serial.println(rightPWM);
      
      // İlk serial komutta RC'den geçiş mesajı
      static bool firstSerialCommand = true;
      if (firstSerialCommand) {
        Serial.println("SERIAL: ROS2 kontrole geçildi");
        firstSerialCommand = false;
      }
    }
  } 
  else if (command == "STATUS") {
    Serial.print("STATUS:left="); Serial.print(leftPWM);
    Serial.print(",right="); Serial.print(rightPWM);
    Serial.print(",mode="); Serial.print(serialControlActive ? "SERIAL" : "RC");
    Serial.println();
  }
}

void handleRCControl() {
  // İlk RC kontrole geçişte mesaj
  static bool firstRCControl = true;
  if (firstRCControl) {
    Serial.println("RC: Manuel kontrole geçildi");
    firstRCControl = false;
  }
  
  // RC okumaları
  ileri = pulseIn(CH2, HIGH, 25000);
  donus = pulseIn(CH1, HIGH, 25000);
  atis = pulseIn(CH7, HIGH, 25000);
  
  // Ateş kontrolü
  digitalWrite(fire, (atis > 1500) ? HIGH : LOW);
  
  // PWM hedef belirleme
  if (ileri < 1330 && ileri > 0) {
    hedefPWM = constrain(map(ileri, 1380, 970, 0, 150), 0, 150);
  } else if (ileri > 1430) {
    hedefPWM = constrain(map(ileri, 1430, 1900, 0, 150), 0, 150);
  } else {
    hedefPWM = 0;
  }
  
  // PWM rampası
  if (mevcutPWM < hedefPWM) {
    mevcutPWM += rampaHizi;
    if (mevcutPWM > hedefPWM) mevcutPWM = hedefPWM;
  } else if (mevcutPWM > hedefPWM) {
    mevcutPWM -= rampaHizi;
    if (mevcutPWM < hedefPWM) mevcutPWM = hedefPWM;
  }
  
  // Tank Drive RC kontrolü
  if (donus > 1500 || donus < 1350) {
    // Dönüş modu - tank drive
    if (donus > 1500) {
      // Sağa dön: sol ileri, sağ geri
      tankDrive(mevcutPWM, -mevcutPWM);
    } else {
      // Sola dön: sol geri, sağ ileri  
      tankDrive(-mevcutPWM, mevcutPWM);
    }
  } else {
    // Düz hareket
    if (ileri < 1300 && ileri > 0) {
      tankDrive(mevcutPWM, mevcutPWM); // İleri
    } else if (ileri > 1430) {
      tankDrive(-mevcutPWM, -mevcutPWM); // Geri
    } else {
      tankDrive(0, 0); // Dur
    }
  }
}

void tankDrive(int left, int right) {
  // Sol taraf motorları (m1, m2, m3)
  setMotors(left, m1_dir, m1_pwm, m2_dir, m2_pwm, m3_dir, m3_pwm);
  
  // Sağ taraf motorları (m4, m5, m6)  
  setMotors(right, m4_dir, m4_pwm, m5_dir, m5_pwm, m6_dir, m6_pwm);
}

void setMotors(int pwmValue, int dir1, int pwm1, int dir2, int pwm2, int dir3, int pwm3) {
  if (pwmValue > 0) {
    // İleri
    digitalWrite(dir1, HIGH); analogWrite(pwm1, pwmValue);
    digitalWrite(dir2, HIGH); analogWrite(pwm2, pwmValue);
    digitalWrite(dir3, HIGH); analogWrite(pwm3, pwmValue);
  } else if (pwmValue < 0) {
    // Geri
    int absPWM = abs(pwmValue);
    digitalWrite(dir1, LOW); analogWrite(pwm1, absPWM);
    digitalWrite(dir2, LOW); analogWrite(pwm2, absPWM);
    digitalWrite(dir3, LOW); analogWrite(pwm3, absPWM);
  } else {
    // Dur
    digitalWrite(dir1, LOW); analogWrite(pwm1, 0);
    digitalWrite(dir2, LOW); analogWrite(pwm2, 0);
    digitalWrite(dir3, LOW); analogWrite(pwm3, 0);
  }
}

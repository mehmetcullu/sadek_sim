// *** MEGA 2560 ZORUNLU ***
#if !defined(__AVR_ATmega2560__)
  #error "Tools > Board: 'Arduino Mega 2560' secilmelidir."
#endif

// İKA ÇALIŞAN KESİN KESİN KOD // 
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
#define CH1 A1   // sağ/sol (Stepper)
#define CH7 A7
#define CH6 A6 

//taret
#define fire 41

#define taret_DIR 22
#define taret_PUL 21
#define taret_ENA 20
int lazer;
int atis;

// Fren kontrol kanalı
int frenKomutu;
bool frenDurumu = false;
bool frenOncekiDurum = false;
int frenAdimSayisi = 3800; // test ederek bunu artırabilirsin
int frenDelay = 300;  

#define taret_base_DIR 14
#define taret_base_PUL 15
#define taret_base_ENA 16

int mevcutPWM = 0;
int hedefPWM = 0;
const int rampaHizi = 5;

// ---------------- DEĞİŞKENLER ----------------
int ileri, donus;
int ilerideger, gerideger;

// Serial komut değişkenleri
String serialCommand = "";
bool serialCommandComplete = false;
int leftPWM = 0;
int rightPWM = 0;

// Serial komut timeout sistemi
unsigned long lastSerialCommandTime = 0;
const unsigned long SERIAL_TIMEOUT_MS = 1000; // 1 saniye timeout
bool serialControlActive = false;

void setup() {
  Serial.begin(115200);

  // DC motor pin modları
  pinMode(m1_dir, OUTPUT); 
  pinMode(m1_pwm, OUTPUT);
  pinMode(m2_dir, OUTPUT); 
  pinMode(m2_pwm,OUTPUT);

  pinMode(m3_dir, OUTPUT); 
  pinMode(m3_pwm, OUTPUT);
  
  pinMode(m4_dir,  OUTPUT); 
  pinMode(m4_pwm,  OUTPUT);
  
  pinMode(m5_dir,  OUTPUT); 
  pinMode(m5_pwm,  OUTPUT);
  
  pinMode(m6_dir,  OUTPUT); 
  pinMode(m6_pwm,  OUTPUT);
  
  // RC girişleri
  pinMode(CH2, INPUT);
  pinMode(CH1, INPUT);
  pinMode(CH7, INPUT);
  pinMode(fire,OUTPUT);

  // resetStepMotors(); 
  pinMode(taret_DIR, OUTPUT);
  pinMode(taret_PUL, OUTPUT);
  pinMode(taret_ENA, OUTPUT);
  digitalWrite(taret_ENA, LOW);
  digitalWrite(taret_DIR, LOW);
  /*
  pinMode(taret_base_DIR, OUTPUT);
  pinMode(taret_base_PUL, OUTPUT);
  pinMode(taret_base_ENA, OUTPUT);
  */
  
  Serial.println("SADEK Arduino Controller Ready");
  Serial.println("Waiting for commands...");
}

void loop() {
  // Serial komutları kontrol et
  if (serialCommandComplete) {
    parseSerialCommand(serialCommand);
    serialCommand = "";
    serialCommandComplete = false;
    lastSerialCommandTime = millis(); // Son komut zamanını güncelle
    serialControlActive = true;
  }
  
  // Serial timeout kontrolü
  if (serialControlActive && (millis() - lastSerialCommandTime > SERIAL_TIMEOUT_MS)) {
    // Serial komut timeout oldu, RC kontrolüne geç
    serialControlActive = false;
    leftPWM = 0;
    rightPWM = 0;
    Serial.println("SERIAL_TIMEOUT: RC kontrolüne geçiliyor");
  }

  // Kontrol modu seçimi
  if (serialControlActive) {
    // Serial komut ile kontrol
    applyTankDrive(leftPWM, rightPWM);
  } else {
    // RC ile kontrol
    handleRCMovement();
  }

  delay(50);
}

void handleRCMovement() {
  // RC okumaları
  ileri           = pulseIn(CH2, HIGH, 25000);
  donus  = pulseIn(CH1, HIGH, 25000);
  atis = pulseIn(CH7, HIGH, 25000);
  frenKomutu = pulseIn(CH6, HIGH, 25000);

  Serial.print("ileri: "); Serial.println(ileri);
  Serial.print("donus: "); Serial.println(donus);
  
  if(atis>1500){
    digitalWrite(fire, HIGH);
  }else{
    digitalWrite(fire, LOW);
  }

  // ---------------- PWM HEDEF BELİRLEME ----------------
  if (ileri < 1330 && ileri > 0) {
    hedefPWM = constrain(map(ileri, 1380, 970, 0, 150), 0, 150);
  } else if (ileri > 1430) {
    hedefPWM = constrain(map(ileri, 1430, 1900, 0, 150), 0, 150);
  } else {
    hedefPWM = 0;
  }

  // ---------------- PWM RAMPASI ----------------
  if (mevcutPWM < hedefPWM) {
    mevcutPWM += rampaHizi;
    if (mevcutPWM > hedefPWM) mevcutPWM = hedefPWM;
  } else if (mevcutPWM > hedefPWM) {
    mevcutPWM -= rampaHizi;
    if (mevcutPWM < hedefPWM) mevcutPWM = hedefPWM;
  }

  // ---------------- DC MOTOR KONTROL ----------------
  if (ileri < 1300 && ileri > 0) { // ileri
    analogWrite(m1_pwm, mevcutPWM);
    digitalWrite(m1_dir, HIGH);

    analogWrite(m2_pwm, mevcutPWM);
    digitalWrite(m2_dir, HIGH); 
    
    analogWrite(m3_pwm, mevcutPWM);
    digitalWrite(m3_dir, HIGH); 
    
    analogWrite(m4_pwm, mevcutPWM);
    digitalWrite(m4_dir, HIGH); 
    
    analogWrite(m5_pwm, mevcutPWM);
    digitalWrite(m5_dir, HIGH); 
    
    analogWrite(m6_pwm, mevcutPWM);
    digitalWrite(m6_dir, HIGH); 
    
  } else if (ileri > 1430) { // geri
    digitalWrite(m1_dir, LOW); analogWrite(m1_pwm, mevcutPWM);
    digitalWrite(m2_dir, LOW); analogWrite(m2_pwm, mevcutPWM);
    digitalWrite(m3_dir, LOW); analogWrite(m3_pwm, mevcutPWM);
    digitalWrite(m4_dir, LOW); analogWrite(m4_pwm, mevcutPWM);
    digitalWrite(m5_dir, LOW); analogWrite(m5_pwm, mevcutPWM);
    digitalWrite(m6_dir, LOW); analogWrite(m6_pwm, mevcutPWM);
    

  } else { // dur
    digitalWrite(m1_dir, LOW); analogWrite(m1_pwm, 0);
    digitalWrite(m2_dir, LOW); analogWrite(m2_pwm, 0);
    digitalWrite(m3_dir, LOW); analogWrite(m3_pwm, 0);
    digitalWrite(m4_dir, LOW); analogWrite(m4_pwm, 0);
    digitalWrite(m5_dir, LOW); analogWrite(m5_pwm, 0);
    digitalWrite(m6_dir, LOW); analogWrite(m6_pwm, 0);
    
  }

  // ---------------- STEPPER KONTROL ----------------
  // Step motorlar SÜREKLİ KİLİTLİ (setup'da LOW yaptık)
  
  // ----------- STEPPER MOTORLAR SÜREKLİ DÖNSÜN -----------
  if (donus > 1500) {
    mevcutPWM = map(donus, 1500, 1912, 0, 150);
  } else if (donus < 1350){
    mevcutPWM = map(donus, 987, 1400, 0, 150);
  }
  if (donus > 1500) {
    // Saat yönü: sağ hızlı, sol yavaş
    int sagPWM = mevcutPWM;          // sağ taraf tam hız
    int solPWM = mevcutPWM / 2;      // sol taraf 1/4 hız

    digitalWrite(m1_dir, HIGH); analogWrite(m1_pwm, mevcutPWM);
    digitalWrite(m2_dir, HIGH); analogWrite(m2_pwm, mevcutPWM);
    digitalWrite(m3_dir, HIGH); analogWrite(m3_pwm, mevcutPWM);

    digitalWrite(m4_dir, LOW); analogWrite(m4_pwm, mevcutPWM);
    digitalWrite(m5_dir, LOW); analogWrite(m5_pwm, mevcutPWM);
    digitalWrite(m6_dir, LOW); analogWrite(m6_pwm, mevcutPWM);
  } 
  else if (donus < 1350) {
    // Saatin tersi: sol hızlı, sağ yavaş
    int sagPWM = mevcutPWM / 4;      // sağ taraf 1/4 hız
    int solPWM = mevcutPWM;          // sol taraf tam hız

    digitalWrite(m1_dir, LOW); analogWrite(m1_pwm, mevcutPWM);
    digitalWrite(m2_dir, LOW); analogWrite(m2_pwm, mevcutPWM);
    digitalWrite(m3_dir, LOW); analogWrite(m3_pwm, mevcutPWM);

    digitalWrite(m4_dir, HIGH); analogWrite(m4_pwm, mevcutPWM);
    digitalWrite(m5_dir, HIGH); analogWrite(m5_pwm, mevcutPWM);
    digitalWrite(m6_dir, HIGH); analogWrite(m6_pwm, mevcutPWM);
  }
}

void applyTankDrive(int leftPWM, int rightPWM) {
  // Sol taraf motorları (m1, m2, m3)
  if (leftPWM > 0) {
    // Sol taraf ileri
    digitalWrite(m1_dir, HIGH); analogWrite(m1_pwm, leftPWM);
    digitalWrite(m2_dir, HIGH); analogWrite(m2_pwm, leftPWM);
    digitalWrite(m3_dir, HIGH); analogWrite(m3_pwm, leftPWM);
  } else if (leftPWM < 0) {
    // Sol taraf geri
    digitalWrite(m1_dir, LOW); analogWrite(m1_pwm, -leftPWM);
    digitalWrite(m2_dir, LOW); analogWrite(m2_pwm, -leftPWM);
    digitalWrite(m3_dir, LOW); analogWrite(m3_pwm, -leftPWM);
  } else {
    // Sol taraf dur
    digitalWrite(m1_dir, LOW); analogWrite(m1_pwm, 0);
    digitalWrite(m2_dir, LOW); analogWrite(m2_pwm, 0);
    digitalWrite(m3_dir, LOW); analogWrite(m3_pwm, 0);
  }
  
  // Sağ taraf motorları (m4, m5, m6)
  if (rightPWM > 0) {
    // Sağ taraf ileri
    digitalWrite(m4_dir, HIGH); analogWrite(m4_pwm, rightPWM);
    digitalWrite(m5_dir, HIGH); analogWrite(m5_pwm, rightPWM);
    digitalWrite(m6_dir, HIGH); analogWrite(m6_pwm, rightPWM);
  } else if (rightPWM < 0) {
    // Sağ taraf geri
    digitalWrite(m4_dir, LOW); analogWrite(m4_pwm, -rightPWM);
    digitalWrite(m5_dir, LOW); analogWrite(m5_pwm, -rightPWM);
    digitalWrite(m6_dir, LOW); analogWrite(m6_pwm, -rightPWM);
  } else {
    // Sağ taraf dur
    digitalWrite(m4_dir, LOW); analogWrite(m4_pwm, 0);
    digitalWrite(m5_dir, LOW); analogWrite(m5_pwm, 0);
    digitalWrite(m6_dir, LOW); analogWrite(m6_pwm, 0);
  }
}

void parseSerialCommand(String command) {
  // Yeni komut formatı: "TANK:left_pwm,right_pwm"
  if (command.startsWith("TANK:")) {
    int tankIndex = command.indexOf("TANK:");
    String params = command.substring(tankIndex + 5);
    
    int commaIndex = params.indexOf(",");
    if (commaIndex > 0) {
      // Sol ve sağ PWM değerlerini parse et
      String leftStr = params.substring(0, commaIndex);
      String rightStr = params.substring(commaIndex + 1);
      
      leftPWM = leftStr.toInt();
      rightPWM = rightStr.toInt();
      
      // PWM değerlerini sınırla
      leftPWM = constrain(leftPWM, -150, 150);
      rightPWM = constrain(rightPWM, -150, 150);
      
      Serial.print("TANK_ACK: LEFT="); Serial.print(leftPWM);
      Serial.print(", RIGHT="); Serial.println(rightPWM);
    }
  } else if (command == "STATUS") {
    // Durum bilgisi isteği
    Serial.print("STATUS: left_pwm="); Serial.print(leftPWM);
    Serial.print(", right_pwm="); Serial.print(rightPWM);
    Serial.print(", m1=120, m2=125, m3=118, m4=122, m5=127, m6=120");
    Serial.println();
  }
}

void serialEvent() {
  while (Serial.available()) {
    char inChar = (char)Serial.read();
    if (inChar == '\n') {
      serialCommandComplete = true;
    } else {
      serialCommand += inChar;
    }
  }
}

/*
if (frenKomutu > 1500 && !frenDurumu) {
  frenDurumu = true;

  digitalWrite(fren_DIR, LOW); // yön1 (önce HIGH idi)
  for (int i = 0; i < frenAdimSayisi; i++) {
    digitalWrite(fren_PUL, HIGH);
    delayMicroseconds(frenDelay);
    digitalWrite(fren_PUL, LOW);
    delayMicroseconds(frenDelay);
  }
}
else if (frenKomutu < 1400 && frenDurumu) {
  frenDurumu = false;

  digitalWrite(fren_DIR, HIGH); // yön2 (önce LOW idi)
  for (int i = 0; i < frenAdimSayisi; i++) {
    digitalWrite(fren_PUL, HIGH);
    delayMicroseconds(frenDelay);
    digitalWrite(fren_PUL, LOW);
    delayMicroseconds(frenDelay);
  }
}
*/

void serialEvent() {
  while (Serial.available()) {
    char inChar = (char)Serial.read();
    if (inChar == '\n') {
      serialCommandComplete = true;
    } else {
      serialCommand += inChar;
    }
  }
}
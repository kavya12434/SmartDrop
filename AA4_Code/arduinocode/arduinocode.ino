// ---------- PIN CONFIG ----------
const int relayPin = 7;

// Ultrasonic pins (change if needed)
const int trigPin = 2;
const int echoPin = 4;

// ---------- SETTINGS ----------
const int PACKAGE_DISTANCE_CM = 10;   // adjust based on your locker size
const int AUTO_LOCK_DELAY = 3000;     // 3 seconds

// ---------- STATE ----------
bool isUnlocked = false;
unsigned long unlockTime = 0;
unsigned long lastReportTime = 0;

// ---------- SETUP ----------
void setup() {
  Serial.begin(9600);

  pinMode(relayPin, OUTPUT);
  digitalWrite(relayPin, HIGH);   // LOCKED (active LOW relay)

  pinMode(trigPin, OUTPUT);
  pinMode(echoPin, INPUT);

  Serial.println("Smart Locker Ready");
}

// ---------- ULTRASONIC FUNCTION ----------
long getDistanceCM() {
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);

  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);

  long duration = pulseIn(echoPin, HIGH, 25000); // timeout 25ms

  long distance = duration * 0.034 / 2;
  return distance;
}

bool isPackagePresent() {
  long distance = getDistanceCM();

  if (distance > 0 && distance < PACKAGE_DISTANCE_CM) {
    return true;
  }
  return false;
}

// ---------- LOOP ----------
void loop() {

  // -------- SERIAL COMMANDS --------
  if (Serial.available()) {
    char cmd = Serial.read();

    Serial.print("Received: ");
    Serial.println(cmd);

    if (cmd == 'C' || cmd == 'P') {
      Serial.println("UNLOCKING...");

      digitalWrite(relayPin, LOW);   // 🔓 UNLOCK
      isUnlocked = true;
      unlockTime = millis();
    }
  }

  // -------- AUTO LOCK --------
  if (isUnlocked && (millis() - unlockTime > AUTO_LOCK_DELAY)) {
    Serial.println("AUTO LOCKING...");

    digitalWrite(relayPin, HIGH);   // 🔒 LOCK
    isUnlocked = false;
  }

  // -------- STATUS REPORT (EVERY 1s) --------
  if (millis() - lastReportTime > 1000) {
    if (isPackagePresent()) {
      Serial.println("STATUS:PRESENT");
    } else {
      Serial.println("STATUS:EMPTY");
    }
    lastReportTime = millis();
  }
}
#include <Wire.h>
#include "MAX30105.h"
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

MAX30105 particleSensor;

// OLED
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

// TCS3200 pins
#define S0 15
#define S1 4
#define S2 16
#define S3 17
#define OUT 5

// Buzzer
#define BUZZER 2

int blueValue;

// ===== SETUP =====
void setup() {
  Serial.begin(115200);   // 🔥 FIXED

  // MAX30105 init
  if (!particleSensor.begin()) {
    Serial.println("MAX30105 not found");
  } else {
    particleSensor.setup();
  }

  // OLED init
  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  display.clearDisplay();

  // TCS3200 setup
  pinMode(S0, OUTPUT);
  pinMode(S1, OUTPUT);
  pinMode(S2, OUTPUT);
  pinMode(S3, OUTPUT);
  pinMode(OUT, INPUT);

  // 20% frequency scaling
  digitalWrite(S0, HIGH);
  digitalWrite(S1, LOW);

  pinMode(BUZZER, OUTPUT);

  display.setTextSize(1);
  display.setTextColor(WHITE);
}

// ===== STABLE BLUE READING =====
int readBlue() {
  digitalWrite(S2, LOW);
  digitalWrite(S3, HIGH);
  delay(20);

  int sum = 0;
  for (int i = 0; i < 5; i++) {
    sum += pulseIn(OUT, LOW);
  }
  return sum / 5;
}

// ===== LOOP =====
void loop() {

  if (Serial.available()) {

    String cmd = Serial.readStringUntil('\n');  // 🔥 FIXED
    cmd.trim();

    if (cmd == "1") {

      // ---- READ BLUE ----
      blueValue = readBlue();

      // ---- READ MAX30105 ----
      long redLED = particleSensor.getRed();
      long irValue = particleSensor.getIR();
      long greenLED = particleSensor.getGreen();

      // ---- SEND DATA ----
      Serial.print("BLUE:");
      Serial.print(blueValue);

      Serial.print(" RED:");
      Serial.print(redLED);

      Serial.print(" IR:");
      Serial.print(irValue);

      Serial.print(" GREEN:");
      Serial.println(greenLED);
    }
    else {
      // ---- OLED DISPLAY ----
      display.clearDisplay();
      display.setCursor(0, 10);
      display.print("Received:");
      display.setCursor(0, 30);
      display.print(cmd);
      display.display();

      // ---- BUZZER ----
      digitalWrite(BUZZER, HIGH);
      delay(150);
      digitalWrite(BUZZER, LOW);
    }
  }
}

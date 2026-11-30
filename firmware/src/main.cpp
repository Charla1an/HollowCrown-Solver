#include <Arduino.h>
#include <ArduinoJson.h>

byte constexpr DIR_PIN=2;
byte constexpr STEP_PIN=3;
byte constexpr EN_PIN=8;

JsonDocument doc;

String temp;

bool err1;
bool err2;

void step(int speed, char turn) {

  bool dir=0;
  if (turn=='\'') {
    dir=1;
  }
  else {
    dir=0;
  }
  digitalWrite(DIR_PIN, dir);
  delay(5);
  if (turn=='2') {
    for (int i = 0; i < 100; i++) {
      digitalWrite(STEP_PIN, HIGH);
      delayMicroseconds(speed);
      digitalWrite(STEP_PIN, LOW);
      delayMicroseconds(speed);
    }
  }
  else {
    for (int i = 0; i < 50; i++) {
      digitalWrite(STEP_PIN, HIGH);
      delayMicroseconds(speed);
      digitalWrite(STEP_PIN, LOW);
      delayMicroseconds(speed);
    }
  }
}

void setup() {
  pinMode(DIR_PIN, OUTPUT);
  pinMode(STEP_PIN, OUTPUT);
  pinMode(EN_PIN, OUTPUT);
  digitalWrite(EN_PIN, LOW);

  Serial.begin(115200);

  Serial.println("READY");
}

//input {"m":["U","B","L2","D'","L2","R'","D2","B2","U","B2","R'",
//            "B2","U2","B","U2","B","D","B2","U'","B","L2","U'","D","F2","B'"]}

void loop() {
  if (Serial.available()>0) {
    temp=Serial.readStringUntil('\n');
    temp.trim();

    DeserializationError error = deserializeJson(doc, temp);

    if (error) {
      Serial.print(F("deserializeJson() failed: "));
      Serial.println(error.f_str());
      return;
    }

    JsonArray moves = doc["m"];

    Serial.println("RECEIVED");

    err1=0;
    err2=0;

    for (size_t i=0; i<moves.size(); i++) {
      String mv = moves[i];
      if (mv.length()>2) {
        err1=0;
        err2=1;
        break;
      }
      if (mv[0]!='R' && mv[0]!='L' &&
         mv[0]!='F' && mv[0]!='B' && 
        mv[0]!='D') {
        err1=1;
        err2=0;
        break;
      }
      if (mv.length()==2) {
        if (mv[1]!='\'' && mv[1]!='2') {
          err1=1;
          err2=1;
          break;
        }
      }
    }
    if (err1==0 && err2==1) {
      Serial.println("ERR: 1.1");
      return;
    }
    if (err1==1 && err2==0) {
      Serial.println("ERR: 1.2");
      return;
    }
    if (err1==1 && err2==1) {
      Serial.println("ERR: 1.3");
      return;
    }
    if (err1==0 && err2==0) {
      Serial.println("INITIALISING");
      for (size_t j=0; j<moves.size(); j++) {
        String mv = moves[j];
        step(400, mv[1]);
        if (j==(moves.size()-1)) {
          Serial.println("FINISHED");
        }
      }
    }
  }
}
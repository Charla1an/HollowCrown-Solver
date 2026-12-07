#include <Arduino.h>
#include <ArduinoJson.h>

byte constexpr DIR_PIN=2;
byte constexpr STEP_PIN=3;


byte constexpr EN_R=8;
byte constexpr EN_L=9;
byte constexpr EN_F=10;
byte constexpr EN_B=11;
byte constexpr EN_D=12;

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
  pinMode(EN_R, OUTPUT);
  pinMode(EN_L, OUTPUT);
  pinMode(EN_F, OUTPUT);
  pinMode(EN_B, OUTPUT);
  pinMode(EN_D, OUTPUT);
  digitalWrite(EN_R, HIGH);
  digitalWrite(EN_L, HIGH);
  digitalWrite(EN_F, HIGH);
  digitalWrite(EN_B, HIGH);
  digitalWrite(EN_D, HIGH);

  Serial.begin(115200);

  Serial.println("READY");
}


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
        
        if (mv[0]=='R') {
          digitalWrite(EN_R, LOW);
          digitalWrite(EN_L, HIGH);
          digitalWrite(EN_F, HIGH);
          digitalWrite(EN_B, HIGH);
          digitalWrite(EN_D, HIGH);
        }
        else if (mv[0]=='L') {
          digitalWrite(EN_R, HIGH);
          digitalWrite(EN_L, LOW);
          digitalWrite(EN_F, HIGH);
          digitalWrite(EN_B, HIGH);
          digitalWrite(EN_D, HIGH);
        }
        else if (mv[0]=='F') {
          digitalWrite(EN_R, HIGH);
          digitalWrite(EN_L, HIGH);
          digitalWrite(EN_F, LOW);
          digitalWrite(EN_B, HIGH);
          digitalWrite(EN_D, HIGH);
        }
        else if (mv[0]=='B') {
          digitalWrite(EN_R, HIGH);
          digitalWrite(EN_L, HIGH);
          digitalWrite(EN_F, HIGH);
          digitalWrite(EN_B, LOW);
          digitalWrite(EN_D, HIGH);
        }
        else if (mv[0]=='D') {
          digitalWrite(EN_R, HIGH);
          digitalWrite(EN_L, HIGH);
          digitalWrite(EN_F, HIGH);
          digitalWrite(EN_B, HIGH);
          digitalWrite(EN_D, LOW);
        }

        step(1000, mv[1]);
        delay(1000);
        if (j==(moves.size()-1)) {
          Serial.println("DONE");
          digitalWrite(EN_R, HIGH);
          digitalWrite(EN_L, HIGH);
          digitalWrite(EN_F, HIGH);
          digitalWrite(EN_B, HIGH);
          digitalWrite(EN_D, HIGH);
        }
      }
    }
  }
}
#include <Arduino.h>
#include <ArduinoJson.h>

byte constexpr DIR_PIN=2;
byte constexpr EN_PIN=3;

byte constexpr STEP_R=8;
byte constexpr STEP_L=9;
byte constexpr STEP_F=10;
byte constexpr STEP_B=11;
byte constexpr STEP_D=12;

int interval   = 150; // delay between moves in ms
int step_speed = 1000; // interval between individual steps

JsonDocument doc;

String temp;

bool err1;
bool err2;

void step(int speed, char turn, int step) {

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
      digitalWrite(step, HIGH);
      delayMicroseconds(speed);
      digitalWrite(step, LOW);
      delayMicroseconds(speed);
    }
  }
  else {
    for (int i = 0; i < 50; i++) {
      digitalWrite(step, HIGH);
      delayMicroseconds(speed);
      digitalWrite(step, LOW);
      delayMicroseconds(speed);
    }
  }
}

void setup() {
  pinMode(DIR_PIN, OUTPUT);
  pinMode(STEP_R, OUTPUT);
  pinMode(STEP_L, OUTPUT);
  pinMode(STEP_F, OUTPUT);
  pinMode(STEP_B, OUTPUT);
  pinMode(STEP_D, OUTPUT);

  digitalWrite(STEP_R, LOW);
  digitalWrite(STEP_L, LOW);
  digitalWrite(STEP_B, LOW);
  digitalWrite(STEP_F, LOW);
  digitalWrite(STEP_D, LOW);

  pinMode(EN_PIN, OUTPUT);
  digitalWrite(EN_PIN, HIGH);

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

      digitalWrite(EN_PIN, LOW);
      delay(300);

      for (size_t j=0; j<moves.size(); j++) {
        String mv = moves[j];

        if (mv[0]=='R') {
          step(step_speed, mv[1], STEP_R);
          delay(interval);
        }
        else if (mv[0]=='L') {
          step(step_speed, mv[1], STEP_L);
          delay(interval);
        }
        else if (mv[0]=='F') {
          step(step_speed, mv[1], STEP_F);
          delay(interval);
        }
        else if (mv[0]=='B') {
          step(step_speed, mv[1], STEP_B);
          delay(interval);
        }
        else if (mv[0]=='D') {
          step(step_speed, mv[1], STEP_D);
          delay(interval);
        }
        if (j==(moves.size()-1)) {
          Serial.println("DONE");
          digitalWrite(EN_PIN, HIGH);
        }
      }
    }
  }
}
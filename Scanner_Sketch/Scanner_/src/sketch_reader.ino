#include <Arduino.h>
#include <SPI.h>
#include <MFRC522.h>

#define SS_PIN 10
#define RST_PIN 9

MFRC522 scanner(SS_PIN, RST_PIN);


void setup() {
  Serial.begin(9600);
  SPI.begin();          
  scanner.PCD_Init();
  Serial.println("Place your card near the reader...");   
}

void loop() {
  if (!scanner.PICC_IsNewCardPresent()) {
    return;
  }


  if (!scanner.PICC_ReadCardSerial()) {
    return;
  }

  Serial.print("Card UID:");
  for (byte i = 0; i < scanner.uid.size; i++) {
    Serial.print(scanner.uid.uidByte[i] < 0x10 ? " 0" : " ");
    Serial.print(scanner.uid.uidByte[i], HEX);
  }
  Serial.println();

 
  scanner.PICC_HaltA();
}

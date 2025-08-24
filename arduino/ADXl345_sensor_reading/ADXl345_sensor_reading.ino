const int xpin = 4;
const int ypin = 2;
const int zpin = 15;

void setup()
{
  Serial.begin(9600);
}

unsigned int zaxis, yaxis, xaxis;

void loop()
{
  xaxis = analogRead(xpin);
  yaxis = analogRead(ypin);
  zaxis = analogRead(zpin);

  Serial.print("x: ");
  Serial.print(xaxis);
  Serial.print(" y: ");
  Serial.print(yaxis);
  Serial.print(" z: ");
  Serial.println(zaxis);  // Changed from print to println for formatting
  delay(500);
}

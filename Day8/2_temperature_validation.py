"""
Day 8 Program 2: @property to Guard Invalid States
Explanation: Temperature can't go below absolute zero. @property celsius with setter
enforces this rule. If someone tries t.celsius = -300, we raise error before storing.
This prevents object from entering impossible state. Encapsulation = protect data integrity.
"""
class Temperature:
    def __init__(self, celsius):
        self._celsius = None
        self.celsius = celsius # Use setter for validation on init too

    @property
    def celsius(self):
        return self._celsius

    @celsius.setter
    def celsius(self, value):
        if value < -273.15:
            raise ValueError("Temperature below absolute zero not allowed")
        self._celsius = value

    def to_fahrenheit(self):
        return (self._celsius * 9/5) + 32

if __name__ == "__main__":
    t = Temperature(25)
    print(f"{t.celsius}C = {t.to_fahrenheit()}F")
    t.celsius = 0 # Valid update via setter
    print(f"Updated: {t.celsius}C")
    # t.celsius = -300 # Uncomment to trigger ValueError
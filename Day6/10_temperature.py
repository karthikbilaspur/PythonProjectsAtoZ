#  Store data in one canonical form celsius. Provide methods to get other representations. The object is the single source of truth, conversions happen on demand.

class Temperature:
    def __init__(self, celsius):
        self.celsius = celsius  # store base unit

    def to_fahrenheit(self):
        return (self.celsius * 9/5) + 32  # conversion method

    def to_kelvin(self):
        return self.celsius + 273.15

if __name__ == "__main__":
    t = Temperature(25)
    print(f"25°C = {t.to_fahrenheit()}°F, {t.to_kelvin()}K")

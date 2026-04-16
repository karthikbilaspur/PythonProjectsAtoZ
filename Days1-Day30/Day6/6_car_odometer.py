class Car:
    def __init__(self, model, miles=0):
        self.model = model
        self.miles = miles

    def drive(self, distance):
        self.miles += distance  # state changes over time
        print(f"Drove {distance} miles. Odometer: {self.miles}")

if __name__ == "__main__":
    car = Car("Swift")
    car.drive(50)
    car.drive(120)
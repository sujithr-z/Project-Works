class Vehicle:
    def __init__(self, name, fee):
        self.name = name
        self.fee = fee

    def __str__(self):
        return f"{self.name} Fee: Rs. {self.fee}"

    def __add__(self, other):
        return self.fee + other.fee

    def __lt__(self, other):
        return self.fee < other.fee

v1 = Vehicle("Electric Car", 200)
v2 = Vehicle("Motorcycle", 50)

print(v1)
print(v2)

total_fee = v1 + v2
print("Total Combined Fee:", total_fee)

if v2 < v1:
    print(v2.name, "has a lower fee than", v1.name)
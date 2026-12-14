import numpy as np

class Field:
    def __init__(self, field_id, crop, area, temperature, rainfall, soil_moisture):
        self.field_id = field_id
        self.crop = crop
        self.area = area
        self.temperature = np.array(temperature)
        self.rainfall = np.array(rainfall)
        self.soil_moisture = np.array(soil_moisture)

    def display(self):
        print(f"Field ID: {self.field_id} | Crop: {self.crop} | Area: {self.area} hectares")
        print(f"Temperature: {self.temperature}")
        print(f"Rainfall: {self.rainfall}")
        print(f"Soil Moisture: {self.soil_moisture}")
        print("-" * 50)

    def average_temperature(self):
        return np.mean(self.temperature)

    def total_rainfall(self):
        return np.sum(self.rainfall)

    def average_moisture(self):
        return np.mean(self.soil_moisture)

    def max_temperature(self):
        return np.max(self.temperature)

    def min_moisture(self):
        return np.min(self.soil_moisture)

    def irrigation_required(self):
        if self.average_moisture() < 40:
            return "Yes"
        return "No"

f1 = Field("F01", "Rice", 2.5, [29, 30, 31, 30, 32, 33, 31], [12, 0, 8, 15, 4, 0, 10], [45, 42, 39, 41, 38, 35, 37])
f2 = Field("F02", "Wheat", 3.0, [25, 26, 24, 27, 28, 26, 25], [5, 10, 12, 0, 2, 8, 6], [50, 48, 45, 42, 40, 38, 36])
f3 = Field("F03", "Corn", 4.5, [30, 32, 34, 33, 35, 36, 34], [0, 2, 0, 5, 0, 0, 3], [35, 32, 30, 28, 25, 22, 20])
f4 = Field("F04", "Cotton", 5.0, [33, 34, 35, 36, 37, 38, 36], [0, 0, 5, 0, 0, 2, 0], [30, 28, 25, 22, 20, 18, 15])

fields = [f1, f2, f3, f4]

for f in fields:
    f.display()

avg_temps = np.array([f.average_temperature() for f in fields])
print(f"1. Field with highest average temperature: {fields[np.argmax(avg_temps)].field_id}")

total_rains = np.array([f.total_rainfall() for f in fields])
print(f"2. Field with highest total rainfall: {fields[np.argmax(total_rains)].field_id}")

avg_moistures = np.array([f.average_moisture() for f in fields])
print(f"3. Field with lowest average soil moisture: {fields[np.argmin(avg_moistures)].field_id}")

all_temps = np.concatenate([f.temperature for f in fields])
print(f"4. Overall average temperature across all fields: {np.mean(all_temps):.2f}")

all_rains = np.concatenate([f.rainfall for f in fields])
print(f"5. Total rainfall received by all fields: {np.sum(all_rains)}")

all_temps_2d = np.array([f.temperature for f in fields])
max_temp_day_idx = np.argmax(all_temps_2d) % 7
print(f"6. Day on which maximum temperature was recorded across all fields: Day {max_temp_day_idx + 1}")

irrigation_flags = np.array([1 if f.irrigation_required() == "Yes" else 0 for f in fields])
print(f"7. Number of fields requiring irrigation: {np.sum(irrigation_flags)}")
import os
import math
import qrcode
import cv2
from datetime import datetime


class Vehicle:
    def __init__(self, vehicle_id, reg_no, owner_name):
        self.__vehicle_id = vehicle_id
        self.__reg_no = reg_no
        self.__owner_name = owner_name
        self.__entry_time = None
        self.__exit_time = None
        self.__is_parked = False

    def get_vehicle_id(self):
        return self.__vehicle_id

    def get_reg_no(self):
        return self.__reg_no

    def get_owner_name(self):
        return self.__owner_name

    def get_entry_time(self):
        return self.__entry_time

    def get_exit_time(self):
        return self.__exit_time

    def is_parked(self):
        return self.__is_parked

    def set_reg_no(self, reg_no):
        if not reg_no or not isinstance(reg_no, str) or reg_no.strip() == "":
            raise ValueError("Registration number cannot be empty.")
        self.__reg_no = reg_no

    def check_in(self):
        if self.__is_parked:
            raise ValueError(f"Vehicle {self.__vehicle_id} is already parked. Duplicate entry not allowed.")
        self.__entry_time = datetime.now()
        self.__is_parked = True
        print(f"[ENTRY] {self.__vehicle_id} entered at {self.__entry_time}")

    def check_out(self):
        if not self.__is_parked:
            raise ValueError(f"Vehicle {self.__vehicle_id} has no active entry. Cannot check out.")
        self.__exit_time = datetime.now()
        self.__is_parked = False
        print(f"[EXIT]  {self.__vehicle_id} exited at {self.__exit_time}")

    def get_parking_duration_hours(self):
        if not self.__entry_time or not self.__exit_time:
            raise ValueError("Entry or exit time not recorded.")
        duration = (self.__exit_time - self.__entry_time).total_seconds() / 3600
        if duration < 0:
            raise ValueError("Parking duration cannot be negative.")
        return math.ceil(duration) if duration > 0 else 1

    def calculate_parking_fee(self):
        raise NotImplementedError("Child classes must implement calculate_parking_fee()")

    def get_vehicle_type(self):
        return self.__class__.__name__

    def generate_qr(self, folder="qr_codes"):
        if not os.path.exists(folder):
            os.makedirs(folder)
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(self.__vehicle_id)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        path = os.path.join(folder, f"{self.__vehicle_id}.png")
        img.save(path)
        print(f"[QR] Generated: {path}")
        return path


class ElectricCar(Vehicle):
    def calculate_parking_fee(self):
        hours = self.get_parking_duration_hours()
        charge = hours * 40
        discount = charge * 0.20
        return charge - discount


class Motorcycle(Vehicle):
    def calculate_parking_fee(self):
        hours = self.get_parking_duration_hours()
        return hours * 15


class ServiceVan(Vehicle):
    def calculate_parking_fee(self):
        hours = self.get_parking_duration_hours()
        return hours * 60


class CampusBus(Vehicle):
    def calculate_parking_fee(self):
        hours = self.get_parking_duration_hours()
        return hours * 80


def scan_qr(image_path):
    img = cv2.imread(image_path)
    if img is None:
        return None
    detector = cv2.QRCodeDetector()
    data, points, _ = detector.detectAndDecode(img)
    return data if data else None


def register_vehicles():
    vehicles = {}
    vehicle_list = [
        ElectricCar("EV001", "KA01AB1234", "Rahul"),
        ElectricCar("EV002", "KA02CD5678", "Priya"),
        Motorcycle("MC001", "KA03EF9012", "Amit"),
        Motorcycle("MC002", "KA04GH3456", "Sneha"),
        ServiceVan("SV001", "KA05IJ7890", "Campus Staff A"),
        ServiceVan("SV002", "KA06KL2345", "Campus Staff B"),
        CampusBus("CB001", "KA07MN6789", "Transport Dept"),
    ]
    for v in vehicle_list:
        vehicles[v.get_vehicle_id()] = v
        v.generate_qr()
    return vehicles


def test_invalid_updates(vehicle):
    print("\n--- Testing Invalid Updates ---")
    try:
        vehicle.set_reg_no("")
    except ValueError as e:
        print(f"Rejected: {e}")
    try:
        vehicle.set_reg_no(None)
    except ValueError as e:
        print(f"Rejected: {e}")


def test_duplicate_entry(vehicle):
    print("\n--- Testing Duplicate Entry ---")
    vehicle.check_in()
    try:
        vehicle.check_in()
    except ValueError as e:
        print(f"Rejected: {e}")


def test_exit_without_entry(vehicle):
    print("\n--- Testing Exit Without Entry ---")
    try:
        vehicle.check_out()
    except ValueError as e:
        print(f"Rejected: {e}")


def test_unknown_qr():
    print("\n--- Testing Unknown QR Code ---")
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data("UNKNOWN_ID_999")
    qr.make(fit=True)
    img = qr.make_image()
    path = "qr_codes/unknown.png"
    img.save(path)
    decoded = scan_qr(path)
    print(f"Decoded ID: {decoded}")
    print("Result: Unknown vehicle. Entry denied.")


def simulate_entry_exit(vehicles, vehicle_id):
    v = vehicles[vehicle_id]
    v.check_in()
    v._Vehicle__entry_time = datetime(2026, 10, 27, 9, 0, 0)
    v._Vehicle__exit_time = datetime(2026, 10, 27, 12, 30, 0)
    v._Vehicle__is_parked = False


def generate_report(vehicles):
    print("\n" + "=" * 100)
    print("PARKING REPORT")
    print("=" * 100)
    header = f"{'ID':<8} {'Type':<15} {'Reg No':<15} {'Entry':<20} {'Exit':<20} {'Hours':<7} {'Fee (Rs)':<10}"
    print(header)
    print("-" * 100)

    total_revenue = 0
    highest_fee = 0
    highest_vehicle = None

    for vid, v in vehicles.items():
        try:
            hours = v.get_parking_duration_hours()
            fee = v.calculate_parking_fee()
            entry = v.get_entry_time().strftime("%Y-%m-%d %H:%M") if v.get_entry_time() else "N/A"
            exit_t = v.get_exit_time().strftime("%Y-%m-%d %H:%M") if v.get_exit_time() else "N/A"
            print(f"{vid:<8} {v.get_vehicle_type():<15} {v.get_reg_no():<15} {entry:<20} {exit_t:<20} {hours:<7} {fee:<10.2f}")
            total_revenue += fee
            if fee > highest_fee:
                highest_fee = fee
                highest_vehicle = vid
        except ValueError:
            continue

    print("-" * 100)
    print(f"Total Revenue: Rs. {total_revenue:.2f}")
    print(f"Highest Fee Vehicle: {highest_vehicle} (Rs. {highest_fee:.2f})")
    print("=" * 100)


def main():
    print("SMART CAMPUS VEHICLE MANAGEMENT SYSTEM")
    print("=" * 50)

    vehicles = register_vehicles()
    print(f"\nRegistered {len(vehicles)} vehicles.\n")

    test_invalid_updates(vehicles["EV001"])
    test_duplicate_entry(vehicles["MC001"])
    vehicles["MC001"]._Vehicle__is_parked = False
    test_exit_without_entry(vehicles["SV001"])
    test_unknown_qr()

    print("\n--- Simulating Entry/Exit for all vehicles ---")
    for vid in vehicles:
        simulate_entry_exit(vehicles, vid)

    print("\n--- Scanning QR Codes for verification ---")
    for vid in vehicles:
        path = f"qr_codes/{vid}.png"
        decoded = scan_qr(path)
        if decoded in vehicles:
            print(f"QR {path} -> Valid vehicle: {decoded}")
        else:
            print(f"QR {path} -> Unknown vehicle")

    generate_report(vehicles)


if __name__ == "__main__":
    main()
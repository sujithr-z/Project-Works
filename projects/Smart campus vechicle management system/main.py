"""
SMART CAMPUS VEHICLE MANAGEMENT SYSTEM - GUI APPLICATION
Version 2.0.0

A university-grade Smart Campus Vehicle Management System featuring:
- Object-Oriented Architecture (Encapsulation, Inheritance, Polymorphism)
- Category-based rate calculations (Student, Faculty, Maintenance Staff)
- Protected registration and parking duration integrity
- Automatic QR Code Generation & Visual Verification Pass
- Live Gate Check-In / Check-Out with real-time parking charge calculation
- Modern, Rich, Responsive Desktop GUI built with CustomTkinter
"""

import os
import sys
import json
import time
from datetime import datetime
from abc import ABC, abstractmethod
import tkinter as tk
from tkinter import messagebox, filedialog
from PIL import Image, ImageTk
import customtkinter as ctk

# Ensure qrcode is available
try:
    import qrcode
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "qrcode[pil]"])
    import qrcode

# ==========================================
# OBJECT-ORIENTED DOMAIN MODEL
# ==========================================

class Vehicle(ABC):
    """
    Abstract Base Class representing a campus vehicle.
    Encapsulates private attributes to prevent uncontrolled modification.
    """
    def __init__(self, category: str, vehicle_type: str, name: str, age: int, 
                 vehicle_id: str, registration_number: int, owner_name: str):
        self.__category = category.strip().title()
        self.__vehicle_type = vehicle_type.strip().title()
        self.__name = name.strip()
        self.__age = int(age)
        self.__vehicle_id = vehicle_id.strip().upper()
        self.__registration_number = int(registration_number)
        self.__owner_name = owner_name.strip()
        
        # Protected parking telemetry
        self.__entry_time = None
        self.__exit_time = None
        self.__parking_duration_seconds = 0
        self.__is_parked = False
        self.__total_charges = 0.0
        self.__registration_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Public Read-Only Properties (Encapsulation)
    @property
    def category(self) -> str:
        return self.__category

    @property
    def vehicle_type(self) -> str:
        return self.__vehicle_type

    @property
    def name(self) -> str:
        return self.__name

    @property
    def age(self) -> int:
        return self.__age

    @property
    def vehicle_id(self) -> str:
        return self.__vehicle_id

    @property
    def registration_number(self) -> int:
        return self.__registration_number

    @property
    def owner_name(self) -> str:
        return self.__owner_name

    @property
    def is_parked(self) -> bool:
        return self.__is_parked

    @property
    def entry_time(self):
        return self.__entry_time

    @property
    def exit_time(self):
        return self.__exit_time

    @property
    def total_charges(self) -> float:
        return self.__total_charges

    @property
    def registration_timestamp(self) -> str:
        return self.__registration_timestamp

    @property
    def parking_duration_seconds(self) -> int:
        return self.__parking_duration_seconds

    # Abstract method for polymorphic pricing calculations
    @abstractmethod
    def calculate_charges(self, duration_hours: float) -> float:
        """Calculate parking fee according to category-specific policies."""
        pass

    # Gate Operations with Integrity Protection
    def check_in(self) -> bool:
        """Record vehicle check-in at campus gate."""
        if self.__is_parked:
            return False
        self.__entry_time = datetime.now()
        self.__exit_time = None
        self.__is_parked = True
        return True

    def check_out(self) -> tuple[float, float]:
        """
        Record vehicle exit, calculate duration, and apply parking charges.
        Returns (duration_hours, charges).
        """
        if not self.__is_parked or self.__entry_time is None:
            raise ValueError("Vehicle is not currently parked.")
        
        self.__exit_time = datetime.now()
        duration_delta = self.__exit_time - self.__entry_time
        self.__parking_duration_seconds = max(int(duration_delta.total_seconds()), 1)
        
        # Calculate duration in hours (minimum 0.05 hrs for demo clarity)
        duration_hours = max(self.__parking_duration_seconds / 3600.0, 0.05)
        self.__total_charges = self.calculate_charges(duration_hours)
        self.__is_parked = False
        return duration_hours, self.__total_charges

    def get_qr_payload(self) -> str:
        """Returns serialized JSON string to encode in QR code."""
        payload = {
            "sys": "CAMPUS-VMS",
            "vehicle_id": self.__vehicle_id,
            "reg_id": self.__registration_number,
            "name": self.__name,
            "owner": self.__owner_name,
            "category": self.__category,
            "type": self.__vehicle_type,
            "reg_date": self.__registration_timestamp
        }
        return json.dumps(payload, separators=(',', ':'))

    def generate_qr_image(self) -> Image.Image:
        """Generates a styled QR code for gate scanning."""
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            border=3
        )
        qr.add_data(self.get_qr_payload())
        qr.make(fit=True)
        img = qr.make_image(fill_color="#0F172A", back_color="#FFFFFF").convert("RGB")
        return img

    def to_dict(self) -> dict:
        """Serialization helper for saving logs."""
        return {
            "category": self.__category,
            "vehicle_type": self.__vehicle_type,
            "name": self.__name,
            "age": self.__age,
            "vehicle_id": self.__vehicle_id,
            "registration_number": self.__registration_number,
            "owner_name": self.__owner_name,
            "is_parked": self.__is_parked,
            "entry_time": self.__entry_time.strftime("%Y-%m-%d %H:%M:%S") if self.__entry_time else "-",
            "exit_time": self.__exit_time.strftime("%Y-%m-%d %H:%M:%S") if self.__exit_time else "-",
            "total_charges": round(self.__total_charges, 2),
            "registered_at": self.__registration_timestamp
        }


# ==========================================
# POLYMORPHIC VEHICLE CATEGORIES
# ==========================================

class StudentVehicle(Vehicle):
    """
    Student Vehicle:
    - Concessional rates for students
    - Motorcycle: ₹10/hr | Electric Car: ₹15/hr | Others: ₹20/hr
    - Flat 20% Student Subsidy applied automatically
    """
    def calculate_charges(self, duration_hours: float) -> float:
        base_rate = 10.0 if "Motorcycle" in self.vehicle_type else 15.0
        # 20% concessional discount for registered students
        total = (duration_hours * base_rate) * 0.80
        return round(max(total, 5.0), 2)  # Minimum nominal fee of ₹5


class FacultyVehicle(Vehicle):
    """
    Faculty Vehicle:
    - Subsidized university staff parking
    - Flat nominal rate: ₹5/hr across all vehicles
    - Electric car incentive: First 2 hours free
    """
    def calculate_charges(self, duration_hours: float) -> float:
        if "Electric" in self.vehicle_type:
            billable_hours = max(0.0, duration_hours - 2.0)
            return round(billable_hours * 5.0, 2)
        return round(duration_hours * 5.0, 2)


class MaintenanceVehicle(Vehicle):
    """
    Campus Maintenance & Service Vehicle:
    - 100% Exempt from parking fees
    """
    def calculate_charges(self, duration_hours: float) -> float:
        return 0.0  # Fully exempt campus service utility


def create_vehicle(category: str, vehicle_type: str, name: str, age: int,
                   vehicle_id: str, registration_number: int, owner_name: str) -> Vehicle:
    """Factory method to instantiate the correct Vehicle subclass."""
    cat_lower = category.strip().lower()
    if "student" in cat_lower:
        return StudentVehicle(category, vehicle_type, name, age, vehicle_id, registration_number, owner_name)
    elif "faculty" in cat_lower:
        return FacultyVehicle(category, vehicle_type, name, age, vehicle_id, registration_number, owner_name)
    elif "maintenance" in cat_lower or "staff" in cat_lower:
        return MaintenanceVehicle(category, vehicle_type, name, age, vehicle_id, registration_number, owner_name)
    else:
        # Default fallback
        return StudentVehicle(category, vehicle_type, name, age, vehicle_id, registration_number, owner_name)


# ==========================================
# RICH MODERN GUI (CUSTOMTKINTER)
# ==========================================

class SmartCampusApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Appearance & Theme Configuration
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Smart Campus Vehicle Management System - QR Edition")
        self.geometry("1200x800")
        self.minsize(1050, 720)

        # In-Memory Storage & Current Selection
        self.vehicles: dict[str, Vehicle] = {}
        self.current_qr_img = None
        self.active_vehicle: Vehicle | None = None
        self.data_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "campus_vehicles.json")

        # Load demo seeds if empty
        self.seed_initial_vehicles()

        # Build Main UI Layout
        self.create_layout()
        self.show_registration_view()
        self.update_analytics()

    def seed_initial_vehicles(self):
        """Pre-populate with sample records for immediate testing."""
        demo1 = StudentVehicle("Student", "Electric Car", "Rahul Sharma", 21, "TN12AC8293", 2024101, "Rahul Sharma")
        demo2 = FacultyVehicle("Faculty", "Motorcycle", "Dr. Ananya Iyer", 38, "TN09BC1102", 100482, "Dr. Ananya Iyer")
        demo3 = MaintenanceVehicle("Maintenance Staff", "Campus Service Van", "Campus Logistics", 42, "TN01SV9900", 9901, "University Estate Office")
        
        self.vehicles[demo1.vehicle_id] = demo1
        self.vehicles[demo2.vehicle_id] = demo2
        self.vehicles[demo3.vehicle_id] = demo3
        
        # Simulate active park for demo2
        demo2.check_in()

    def create_layout(self):
        # Configure Grid Weight (1x2 layout: Sidebar + Main Content)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # ----------------- SIDEBAR -----------------
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(8, weight=1)

        # Logo / Header
        self.logo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="🏫 CAMPUS VMS", 
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#38BDF8"
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(25, 5))

        self.sub_logo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="Smart Mobility & Parking", 
            font=ctk.CTkFont(size=12),
            text_color="#94A3B8"
        )
        self.sub_logo_label.grid(row=1, column=0, padx=20, pady=(0, 25))

        # Navigation Buttons
        self.btn_nav_reg = ctk.CTkButton(
            self.sidebar_frame, text="📝 Vehicle Registration",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=42, anchor="w", command=self.show_registration_view
        )
        self.btn_nav_reg.grid(row=2, column=0, padx=15, pady=8, sticky="ew")

        self.btn_nav_gate = ctk.CTkButton(
            self.sidebar_frame, text="🎟️ Gate Entry / Exit",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=42, anchor="w", fg_color="transparent", text_color=("gray10", "gray90"),
            hover_color=("gray70", "gray25"), command=self.show_gate_view
        )
        self.btn_nav_gate.grid(row=3, column=0, padx=15, pady=8, sticky="ew")

        self.btn_nav_logs = ctk.CTkButton(
            self.sidebar_frame, text="📊 Parking Records",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=42, anchor="w", fg_color="transparent", text_color=("gray10", "gray90"),
            hover_color=("gray70", "gray25"), command=self.show_logs_view
        )
        self.btn_nav_logs.grid(row=4, column=0, padx=15, pady=8, sticky="ew")

        # Quick Statistics Card
        self.stats_card = ctk.CTkFrame(self.sidebar_frame, fg_color=("gray85", "gray17"), corner_radius=12)
        self.stats_card.grid(row=5, column=0, padx=15, pady=(25, 10), sticky="ew")

        self.lbl_stats_title = ctk.CTkLabel(self.stats_card, text="⚡ LIVE METRICS", font=ctk.CTkFont(size=11, weight="bold"), text_color="#0EA5E9")
        self.lbl_stats_title.pack(anchor="w", padx=12, pady=(10, 4))

        self.lbl_stat_total = ctk.CTkLabel(self.stats_card, text="Registered: 3", font=ctk.CTkFont(size=12))
        self.lbl_stat_total.pack(anchor="w", padx=12, pady=2)

        self.lbl_stat_parked = ctk.CTkLabel(self.stats_card, text="In Parking: 1", font=ctk.CTkFont(size=12, weight="bold"), text_color="#10B981")
        self.lbl_stat_parked.pack(anchor="w", padx=12, pady=2)

        self.lbl_stat_revenue = ctk.CTkLabel(self.stats_card, text="Revenue: ₹0.00", font=ctk.CTkFont(size=12))
        self.lbl_stat_revenue.pack(anchor="w", padx=12, pady=(2, 10))

        # Theme Switcher at bottom
        self.theme_label = ctk.CTkLabel(self.sidebar_frame, text="Appearance:", font=ctk.CTkFont(size=12))
        self.theme_label.grid(row=9, column=0, padx=20, pady=(10, 0), sticky="w")
        self.theme_option = ctk.CTkOptionMenu(
            self.sidebar_frame, values=["Dark", "Light", "System"],
            command=self.change_appearance_mode
        )
        self.theme_option.grid(row=10, column=0, padx=15, pady=(5, 20), sticky="ew")
        self.theme_option.set("Dark")

        # ----------------- MAIN CONTENT AREA -----------------
        self.content_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=("gray92", "gray10"))
        self.content_frame.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        self.content_frame.grid_rowconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(0, weight=1)

    def set_active_nav(self, active_btn):
        for btn in [self.btn_nav_reg, self.btn_nav_gate, self.btn_nav_logs]:
            if btn == active_btn:
                btn.configure(fg_color=("#3B82F6", "#1D4ED8"), text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color=("gray10", "gray90"))

    def clear_content(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

    # ==========================================
    # VIEW 1: VEHICLE REGISTRATION & QR PASS
    # (Replaces the lines 44-50 console inputs)
    # ==========================================
    def show_registration_view(self):
        self.set_active_nav(self.btn_nav_reg)
        self.clear_content()

        scroll = ctk.CTkScrollableFrame(self.content_frame, fg_color="transparent")
        scroll.grid(row=0, column=0, sticky="nsew", padx=25, pady=20)
        scroll.grid_columnconfigure((0, 1), weight=1)

        # Header
        lbl_title = ctk.CTkLabel(
            scroll, 
            text="Vehicle Registration & QR Pass Generator",
            font=ctk.CTkFont(size=24, weight="bold"),
            anchor="w"
        )
        lbl_title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 5))

        lbl_desc = ctk.CTkLabel(
            scroll, 
            text="Enter details to register campus students, faculty, or maintenance staff and instantly generate an authorized entry QR badge.",
            font=ctk.CTkFont(size=13),
            text_color="#94A3B8",
            anchor="w"
        )
        lbl_desc.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 20))

        # LEFT COLUMN: FORM CARD
        form_card = ctk.CTkFrame(scroll, fg_color=("white", "gray14"), corner_radius=16)
        form_card.grid(row=2, column=0, sticky="nsew", padx=(0, 15), pady=0)
        form_card.grid_columnconfigure(1, weight=1)

        form_title = ctk.CTkLabel(form_card, text="📋 Registration Form", font=ctk.CTkFont(size=18, weight="bold"))
        form_title.grid(row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(20, 15))

        # Field 1: Category
        ctk.CTkLabel(form_card, text="User Category:", font=ctk.CTkFont(weight="bold")).grid(row=1, column=0, sticky="w", padx=20, pady=10)
        self.entry_cat = ctk.CTkOptionMenu(
            form_card, 
            values=["Student", "Faculty", "Maintenance Staff"],
            height=38, corner_radius=8
        )
        self.entry_cat.grid(row=1, column=1, sticky="ew", padx=(0, 20), pady=10)
        self.entry_cat.set("Student")

        # Field 2: Vehicle Type
        ctk.CTkLabel(form_card, text="Vehicle Type:", font=ctk.CTkFont(weight="bold")).grid(row=2, column=0, sticky="w", padx=20, pady=10)
        self.entry_vtype = ctk.CTkOptionMenu(
            form_card,
            values=["Electric Car", "Motorcycle", "Campus Service Van"],
            height=38, corner_radius=8
        )
        self.entry_vtype.grid(row=2, column=1, sticky="ew", padx=(0, 20), pady=10)
        self.entry_vtype.set("Electric Car")

        # Field 3: Full Name
        ctk.CTkLabel(form_card, text="Full Name:", font=ctk.CTkFont(weight="bold")).grid(row=3, column=0, sticky="w", padx=20, pady=10)
        self.entry_name = ctk.CTkEntry(form_card, placeholder_text="e.g. Rahul Sharma", height=38, corner_radius=8)
        self.entry_name.grid(row=3, column=1, sticky="ew", padx=(0, 20), pady=10)

        # Field 4: Age
        ctk.CTkLabel(form_card, text="Age:", font=ctk.CTkFont(weight="bold")).grid(row=4, column=0, sticky="w", padx=20, pady=10)
        self.entry_age = ctk.CTkEntry(form_card, placeholder_text="e.g. 21", height=38, corner_radius=8)
        self.entry_age.grid(row=4, column=1, sticky="ew", padx=(0, 20), pady=10)

        # Field 5: Vehicle ID / Plate
        ctk.CTkLabel(form_card, text="Vehicle ID (Plate):", font=ctk.CTkFont(weight="bold")).grid(row=5, column=0, sticky="w", padx=20, pady=10)
        self.entry_vid = ctk.CTkEntry(form_card, placeholder_text="e.g. TN12AC8293", height=38, corner_radius=8)
        self.entry_vid.grid(row=5, column=1, sticky="ew", padx=(0, 20), pady=10)

        # Field 6: Registration ID
        ctk.CTkLabel(form_card, text="Registration ID:", font=ctk.CTkFont(weight="bold")).grid(row=6, column=0, sticky="w", padx=20, pady=10)
        self.entry_reg = ctk.CTkEntry(form_card, placeholder_text="e.g. 202410492", height=38, corner_radius=8)
        self.entry_reg.grid(row=6, column=1, sticky="ew", padx=(0, 20), pady=10)

        # Field 7: Owner Name
        ctk.CTkLabel(form_card, text="Owner Name:", font=ctk.CTkFont(weight="bold")).grid(row=7, column=0, sticky="w", padx=20, pady=10)
        self.entry_owner = ctk.CTkEntry(form_card, placeholder_text="e.g. Rahul Sharma", height=38, corner_radius=8)
        self.entry_owner.grid(row=7, column=1, sticky="ew", padx=(0, 20), pady=10)

        # Buttons
        btn_frame = ctk.CTkFrame(form_card, fg_color="transparent")
        btn_frame.grid(row=8, column=0, columnspan=2, sticky="ew", padx=20, pady=(20, 25))
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        btn_submit = ctk.CTkButton(
            btn_frame, 
            text="✨ Register & Create QR", 
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#0284C7", hover_color="#0369A1",
            height=42, corner_radius=8,
            command=self.handle_registration
        )
        btn_submit.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        btn_clear = ctk.CTkButton(
            btn_frame, 
            text="🔄 Reset Form", 
            font=ctk.CTkFont(size=14),
            fg_color=("gray80", "gray25"), text_color=("black", "white"),
            hover_color=("gray70", "gray35"),
            height=42, corner_radius=8,
            command=self.clear_form
        )
        btn_clear.grid(row=0, column=1, padx=(8, 0), sticky="ew")

        # RIGHT COLUMN: LIVE QR BADGE & DETAILS
        self.qr_card = ctk.CTkFrame(scroll, fg_color=("white", "gray14"), corner_radius=16)
        self.qr_card.grid(row=2, column=1, sticky="nsew", padx=(15, 0), pady=0)

        qr_title = ctk.CTkLabel(self.qr_card, text="🎟️ Digital Campus Pass", font=ctk.CTkFont(size=18, weight="bold"))
        qr_title.pack(anchor="w", padx=20, pady=(20, 10))

        # QR Image Display Label
        self.lbl_qr_preview = ctk.CTkLabel(self.qr_card, text="\n\n[ QR Code Will Appear Here ]\n\n", fg_color=("gray90", "gray20"), corner_radius=12, width=220, height=220)
        self.lbl_qr_preview.pack(pady=15, padx=20)

        # Vehicle summary info inside card
        self.lbl_qr_summary = ctk.CTkLabel(
            self.qr_card, 
            text="Register a vehicle on the left or select a registered vehicle to view and save its QR code.",
            font=ctk.CTkFont(size=13),
            wraplength=320,
            text_color="#94A3B8"
        )
        self.lbl_qr_summary.pack(pady=10, padx=20)

        # Action buttons for QR Pass
        self.btn_save_qr = ctk.CTkButton(
            self.qr_card, 
            text="💾 Export QR Pass (PNG)", 
            state="disabled",
            fg_color="#10B981", hover_color="#059669",
            height=38, corner_radius=8,
            command=self.save_qr_image
        )
        self.btn_save_qr.pack(pady=(10, 5), padx=20, fill="x")

        self.btn_direct_park = ctk.CTkButton(
            self.qr_card, 
            text="🚀 Fast Gate Check-In", 
            state="disabled",
            fg_color="#6366F1", hover_color="#4F46E5",
            height=38, corner_radius=8,
            command=self.quick_check_in_from_qr
        )
        self.btn_direct_park.pack(pady=(5, 20), padx=20, fill="x")

        # Pre-display first vehicle's QR if present
        if self.vehicles:
            first_v = next(iter(self.vehicles.values()))
            self.display_vehicle_qr(first_v)

    def clear_form(self):
        self.entry_name.delete(0, "end")
        self.entry_age.delete(0, "end")
        self.entry_vid.delete(0, "end")
        self.entry_reg.delete(0, "end")
        self.entry_owner.delete(0, "end")
        self.entry_cat.set("Student")
        self.entry_vtype.set("Electric Car")

    def handle_registration(self):
        category = self.entry_cat.get()
        vtype = self.entry_vtype.get()
        name = self.entry_name.get().strip()
        age_str = self.entry_age.get().strip()
        vid = self.entry_vid.get().strip().upper()
        reg_str = self.entry_reg.get().strip()
        owner = self.entry_owner.get().strip()

        # Input Validation
        if not all([name, age_str, vid, reg_str, owner]):
            messagebox.showerror("Missing Information", "Please complete all fields before registering.")
            return

        try:
            age = int(age_str)
            if age < 16 or age > 100:
                raise ValueError()
        except ValueError:
            messagebox.showerror("Invalid Input", "Age must be a valid number between 16 and 100.")
            return

        try:
            reg_no = int(reg_str)
        except ValueError:
            messagebox.showerror("Invalid Input", "Registration ID must contain numbers only.")
            return

        # Check existing plate
        if vid in self.vehicles:
            messagebox.showwarning("Already Registered", f"Vehicle with Plate ID '{vid}' is already in the campus database!")
            self.display_vehicle_qr(self.vehicles[vid])
            return

        # Instantiate OOP subclass via factory
        vehicle = create_vehicle(category, vtype, name, age, vid, reg_no, owner)
        self.vehicles[vid] = vehicle
        self.active_vehicle = vehicle

        # Update Live QR display
        self.display_vehicle_qr(vehicle)
        self.update_analytics()

        messagebox.showinfo("Registration Successful", f"✅ Vehicle {vid} has been successfully registered under category '{category}'.\nQR Pass is ready!")

    def display_vehicle_qr(self, vehicle: Vehicle):
        self.active_vehicle = vehicle
        pil_img = vehicle.generate_qr_image()
        self.current_qr_img = pil_img

        # Resize for preview
        preview_size = (200, 200)
        img_preview = pil_img.resize(preview_size, Image.Resampling.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=img_preview, dark_image=img_preview, size=preview_size)

        self.lbl_qr_preview.configure(image=ctk_img, text="")
        self.lbl_qr_preview.image = ctk_img

        parked_status = "🟢 In Campus Parking" if vehicle.is_parked else "⚪ Off-Campus"
        summary_text = (
            f"🚘 {vehicle.vehicle_id} ({vehicle.vehicle_type})\n"
            f"👤 Owner: {vehicle.owner_name} | {vehicle.name}\n"
            f"🏷️ Category: {vehicle.category} | Reg: #{vehicle.registration_number}\n"
            f"Status: {parked_status}"
        )
        self.lbl_qr_summary.configure(text=summary_text, text_color=("gray10", "gray90"))
        self.btn_save_qr.configure(state="normal")
        self.btn_direct_park.configure(state="normal", text="🏁 Check-Out" if vehicle.is_parked else "🚀 Fast Gate Check-In")

    def save_qr_image(self):
        if not self.active_vehicle or not self.current_qr_img:
            return
        default_fname = f"QR_Pass_{self.active_vehicle.vehicle_id}.png"
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("All Files", "*.* ")],
            initialfile=default_fname
        )
        if file_path:
            self.current_qr_img.save(file_path)
            messagebox.showinfo("Exported", f"QR Pass saved to:\n{file_path}")

    def quick_check_in_from_qr(self):
        if not self.active_vehicle:
            return
        if not self.active_vehicle.is_parked:
            self.active_vehicle.check_in()
            messagebox.showinfo("Gate Entry Confirmed", f"Vehicle {self.active_vehicle.vehicle_id} marked as CHECKED IN at campus gate.")
        else:
            duration_hrs, fee = self.active_vehicle.check_out()
            messagebox.showinfo("Gate Exit & Bill", f"Vehicle {self.active_vehicle.vehicle_id} CHECKED OUT.\nDuration: {duration_hrs:.2f} hrs\nTotal Fee: ₹{fee:.2f}")
        
        self.display_vehicle_qr(self.active_vehicle)
        self.update_analytics()

    # ==========================================
    # VIEW 2: GATE ENTRY / EXIT SIMULATION
    # ==========================================
    def show_gate_view(self):
        self.set_active_nav(self.btn_nav_gate)
        self.clear_content()

        scroll = ctk.CTkScrollableFrame(self.content_frame, fg_color="transparent")
        scroll.grid(row=0, column=0, sticky="nsew", padx=25, pady=20)
        scroll.grid_columnconfigure((0, 1), weight=1)

        # Header
        lbl_title = ctk.CTkLabel(
            scroll, 
            text="Campus Gate Terminal (Entry / Exit Simulation)",
            font=ctk.CTkFont(size=24, weight="bold"),
            anchor="w"
        )
        lbl_title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 5))

        lbl_desc = ctk.CTkLabel(
            scroll, 
            text="Simulate gate RFID / QR Code reading at entry and exit terminals. Accurately measures parking duration and computes policy charges.",
            font=ctk.CTkFont(size=13),
            text_color="#94A3B8",
            anchor="w"
        )
        lbl_desc.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 20))

        # Gate Action Card
        gate_card = ctk.CTkFrame(scroll, fg_color=("white", "gray14"), corner_radius=16)
        gate_card.grid(row=2, column=0, sticky="nsew", padx=(0, 15), pady=0)
        gate_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(gate_card, text="🔍 Select or Scan Vehicle ID:", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=20, pady=(20, 10))

        vehicle_ids = list(self.vehicles.keys()) if self.vehicles else ["None Available"]
        self.combo_gate_vid = ctk.CTkComboBox(
            gate_card, 
            values=vehicle_ids,
            height=40, font=ctk.CTkFont(size=14, weight="bold"),
            command=self.on_gate_vehicle_selected
        )
        self.combo_gate_vid.pack(fill="x", padx=20, pady=5)

        # Details display
        self.lbl_gate_details = ctk.CTkLabel(
            gate_card,
            text="Select a vehicle above to check gate status.",
            font=ctk.CTkFont(size=13),
            justify="left",
            anchor="w"
        )
        self.lbl_gate_details.pack(fill="x", padx=20, pady=15)

        # Action Buttons
        btn_gate_frame = ctk.CTkFrame(gate_card, fg_color="transparent")
        btn_gate_frame.pack(fill="x", padx=20, pady=(10, 25))
        btn_gate_frame.grid_columnconfigure((0, 1), weight=1)

        self.btn_gate_in = ctk.CTkButton(
            btn_gate_frame,
            text="🟢 GATE CHECK-IN",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#10B981", hover_color="#059669",
            height=46, corner_radius=8,
            command=self.handle_gate_check_in
        )
        self.btn_gate_in.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        self.btn_gate_out = ctk.CTkButton(
            btn_gate_frame,
            text="🔴 GATE CHECK-OUT",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#EF4444", hover_color="#DC2626",
            height=46, corner_radius=8,
            command=self.handle_gate_check_out
        )
        self.btn_gate_out.grid(row=0, column=1, padx=(8, 0), sticky="ew")

        # RECEIPT CARD / SUMMARY
        self.receipt_card = ctk.CTkFrame(scroll, fg_color=("white", "gray14"), corner_radius=16)
        self.receipt_card.grid(row=2, column=1, sticky="nsew", padx=(15, 0), pady=0)

        ctk.CTkLabel(self.receipt_card, text="🧾 Gate Activity & Charges Receipt", font=ctk.CTkFont(size=18, weight="bold")).pack(anchor="w", padx=20, pady=(20, 10))

        self.lbl_receipt_body = ctk.CTkLabel(
            self.receipt_card,
            text="Awaiting gate scan...\n\nCheck in a vehicle or check it out to compute elapsed parking duration and applicable rate calculations according to its classification.",
            font=ctk.CTkFont(size=13),
            justify="left",
            text_color="#94A3B8",
            wraplength=340
        )
        self.lbl_receipt_body.pack(padx=20, pady=20, anchor="w")

        if vehicle_ids and vehicle_ids[0] != "None Available":
            self.on_gate_vehicle_selected(vehicle_ids[0])

    def on_gate_vehicle_selected(self, vid: str):
        if vid not in self.vehicles:
            return
        v = self.vehicles[vid]
        status_text = "🟢 CURRENTLY PARKED ON CAMPUS" if v.is_parked else "⚪ OUTSIDE CAMPUS"
        entry_str = v.entry_time.strftime("%Y-%m-%d %I:%M:%S %p") if v.entry_time else "None"

        info = (
            f"Plate ID: {v.vehicle_id}\n"
            f"Owner: {v.owner_name} ({v.name})\n"
            f"Category: {v.category}\n"
            f"Vehicle Type: {v.vehicle_type}\n"
            f"Status: {status_text}\n"
            f"Recorded Entry: {entry_str}"
        )
        self.lbl_gate_details.configure(text=info)
        self.btn_gate_in.configure(state="disabled" if v.is_parked else "normal")
        self.btn_gate_out.configure(state="normal" if v.is_parked else "disabled")

    def handle_gate_check_in(self):
        vid = self.combo_gate_vid.get()
        if vid not in self.vehicles:
            return
        v = self.vehicles[vid]
        if v.check_in():
            self.on_gate_vehicle_selected(vid)
            self.update_analytics()
            receipt_text = (
                f"===== GATE ENTRY PASS =====\n"
                f"Vehicle Plate: {v.vehicle_id}\n"
                f"Category: {v.category}\n"
                f"Entry Timestamp:\n{v.entry_time.strftime('%Y-%m-%d %I:%M:%S %p')}\n\n"
                f"Status: Parked Safely\n"
                f"Rules: Charges calculated at exit point based on vehicle type policy."
            )
            self.lbl_receipt_body.configure(text=receipt_text, text_color=("gray10", "gray90"))
            messagebox.showinfo("Gate Check-In", f"Vehicle {vid} entered the campus successfully.")

    def handle_gate_check_out(self):
        vid = self.combo_gate_vid.get()
        if vid not in self.vehicles:
            return
        v = self.vehicles[vid]
        try:
            duration_hrs, fee = v.check_out()
            self.on_gate_vehicle_selected(vid)
            self.update_analytics()

            receipt_text = (
                f"===== PARKING FEE RECEIPT =====\n"
                f"Vehicle Plate : {v.vehicle_id}\n"
                f"Category      : {v.category}\n"
                f"Type          : {v.vehicle_type}\n"
                f"Entry Time    : {v.entry_time.strftime('%I:%M:%S %p') if v.entry_time else '-'}\n"
                f"Exit Time     : {v.exit_time.strftime('%I:%M:%S %p') if v.exit_time else '-'}\n"
                f"Duration      : {duration_hrs:.2f} Hours\n"
                f"--------------------------------\n"
                f"TOTAL CHARGES : ₹ {fee:.2f}\n"
                f"Payment Status: Settled (Campus Wallet / Cash)\n"
                f"Gate Status   : Cleared for Exit 🏁"
            )
            self.lbl_receipt_body.configure(text=receipt_text, text_color=("gray10", "gray90"))
            messagebox.showinfo("Exit Complete", f"Vehicle {vid} exited.\nParking Fee: ₹{fee:.2f}")
        except Exception as e:
            messagebox.showerror("Check-Out Error", str(e))

    # ==========================================
    # VIEW 3: LIVE PARKING RECORDS & EXPORT
    # ==========================================
    def show_logs_view(self):
        self.set_active_nav(self.btn_nav_logs)
        self.clear_content()

        container = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        container.grid(row=0, column=0, sticky="nsew", padx=25, pady=20)
        container.grid_rowconfigure(2, weight=1)
        container.grid_columnconfigure(0, weight=1)

        # Header & Actions
        header_frame = ctk.CTkFrame(container, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        header_frame.grid_columnconfigure(0, weight=1)

        lbl_title = ctk.CTkLabel(header_frame, text="Vehicle Master Directory & Logs", font=ctk.CTkFont(size=24, weight="bold"))
        lbl_title.grid(row=0, column=0, sticky="w")

        btn_export = ctk.CTkButton(
            header_frame, text="📥 Export to JSON / Excel",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#0D9488", hover_color="#0F766E",
            height=36, corner_radius=8,
            command=self.export_records
        )
        btn_export.grid(row=0, column=1, sticky="e")

        # Filter / Search Bar
        search_frame = ctk.CTkFrame(container, fg_color=("white", "gray14"), corner_radius=12)
        search_frame.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        search_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(search_frame, text="🔎 Search Plate / Name:", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, padx=15, pady=10)
        self.entry_search = ctk.CTkEntry(search_frame, placeholder_text="Filter by vehicle ID or owner name...", height=36)
        self.entry_search.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        self.entry_search.bind("<KeyRelease>", lambda e: self.populate_log_cards())

        # Scrollable Records Table
        self.scroll_logs = ctk.CTkScrollableFrame(container, fg_color="transparent")
        self.scroll_logs.grid(row=2, column=0, sticky="nsew")
        self.scroll_logs.grid_columnconfigure(0, weight=1)

        self.populate_log_cards()

    def populate_log_cards(self):
        for widget in self.scroll_logs.winfo_children():
            widget.destroy()

        query = self.entry_search.get().strip().lower() if hasattr(self, 'entry_search') else ""
        
        filtered = [
            v for v in self.vehicles.values()
            if query in v.vehicle_id.lower() or query in v.owner_name.lower() or query in v.name.lower() or query in v.category.lower()
        ]

        if not filtered:
            lbl_none = ctk.CTkLabel(self.scroll_logs, text="No matching vehicle records found.", font=ctk.CTkFont(size=14), text_color="gray50")
            lbl_none.pack(pady=40)
            return

        for v in filtered:
            card = ctk.CTkFrame(self.scroll_logs, fg_color=("white", "gray14"), corner_radius=12)
            card.pack(fill="x", pady=6, padx=5)
            card.grid_columnconfigure(1, weight=1)

            # Status Icon
            status_badge = "🅿️ PARKED" if v.is_parked else "🏁 OUTSIDE"
            badge_color = "#10B981" if v.is_parked else "#64748B"

            # Col 0: Vehicle Plate & Type
            ctk.CTkLabel(
                card, 
                text=f"{v.vehicle_id}\n{v.vehicle_type}",
                font=ctk.CTkFont(size=14, weight="bold"),
                width=140, anchor="w"
            ).grid(row=0, column=0, padx=15, pady=12, sticky="w")

            # Col 1: Owner, Category, Reg No
            details = (
                f"Owner: {v.owner_name} ({v.name}, Age: {v.age})  |  Category: {v.category}\n"
                f"Reg ID: #{v.registration_number}  |  Registered: {v.registration_timestamp}"
            )
            ctk.CTkLabel(
                card, text=details, font=ctk.CTkFont(size=12), justify="left", anchor="w"
            ).grid(row=0, column=1, padx=10, pady=12, sticky="w")

            # Col 2: Status Badge
            ctk.CTkLabel(
                card, text=status_badge, text_color=badge_color,
                font=ctk.CTkFont(size=12, weight="bold"), width=100
            ).grid(row=0, column=2, padx=10, pady=12)

            # Col 3: Actions
            btn_qr = ctk.CTkButton(
                card, text="Show QR", width=80, height=32,
                fg_color="#3B82F6", hover_color="#2563EB",
                command=lambda veh=v: self.open_qr_from_log(veh)
            )
            btn_qr.grid(row=0, column=3, padx=15, pady=12)

    def open_qr_from_log(self, vehicle: Vehicle):
        self.show_registration_view()
        self.display_vehicle_qr(vehicle)

    def export_records(self):
        records = [v.to_dict() for v in self.vehicles.values()]
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json"), ("CSV Files", "*.csv")],
            initialfile="campus_vehicles_export.json"
        )
        if not file_path:
            return

        if file_path.endswith(".csv"):
            import csv
            if records:
                keys = records[0].keys()
                with open(file_path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=keys)
                    writer.writeheader()
                    writer.writerows(records)
        else:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(records, f, indent=4)

        messagebox.showinfo("Export Complete", f"Saved {len(records)} vehicle records to:\n{file_path}")

    # ==========================================
    # SYSTEM ANALYTICS & THEME
    # ==========================================
    def update_analytics(self):
        total = len(self.vehicles)
        parked = sum(1 for v in self.vehicles.values() if v.is_parked)
        revenue = sum(v.total_charges for v in self.vehicles.values())

        self.lbl_stat_total.configure(text=f"Registered: {total}")
        self.lbl_stat_parked.configure(text=f"In Parking: {parked}")
        self.lbl_stat_revenue.configure(text=f"Revenue: ₹{revenue:.2f}")

    def change_appearance_mode(self, new_mode: str):
        ctk.set_appearance_mode(new_mode)


# ==========================================
# MAIN ENTRY POINT
# ==========================================
if __name__ == "__main__":
    app = SmartCampusApp()
    app.mainloop()

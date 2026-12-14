'''
    SMART CAMPUS VEHICLE MANAGEMENT SYSTEM

version 0.0.1

A university wants to develop a Smart Campus Vehicle Management System to register vehicles
used by students, faculty members, and campus maintenance staff. The system must store vehicle
details, calculate parking charges according to vehicle category, and use QR codes to identify
vehicles at entry and exit points. Design the application using object-oriented programming and
QR-code tools in Python.

The system must protect registration details and parking duration from uncontrolled modification,
support different vehicle categories through a common interface, and allow a vehicle to be checked
in and checked out using a QR code. Parking duration should be calculated from recorded entry
and exit times.

'''

import time
import numpy as np 
import pandas as pd     
import matplotlib.pyplot as plt
import os


DataBase = {
        'name' : ['sujith'],
        'category': ['student'],
        'vehicle_type' : ['car'],
        'registration_number' : [1234567890],
        'owner_name' : ['vijay'],
        'entry_time' : [1234567890],
        'exit_time' : [1234567900],
        'parking_duration' : [10],
        'parking_charges' : [500],
}

class runtime:
    def __init__(self):
        try:
            import qrcode
            print("Qrcode module imported successfully!")
        except ImportError:
            print("Qrcode is not installed. qrcode module is installing.....")
            time.sleep(3)
            os.system('pip install "qrcode[pil]"')
            print("qrcode installed successfully")

df = pd.DataFrame(DataBase)

print(df)
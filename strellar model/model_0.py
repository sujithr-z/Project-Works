
def temp_diff(surface_T , core_T):
    return core_T - surface_T

temperature_diff = temp_diff(5800,15_000_000)
print(f"the temperature diff of object {temperature_diff} K")
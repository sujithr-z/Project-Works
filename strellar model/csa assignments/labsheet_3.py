import math

def calculate_final_velocity(u, a, s):
    return math.sqrt(u**2 + 2 * a * s)

def main():
    valid_records = []
    valid_count = 0
    invalid_count = 0
    
    print(f"{'Object':<8} | {'u (m/s)':<10} | {'a (m/s^2)':<10} | {'s (m)':<10} | {'v (m/s)':<10} | {'Status'}")
    print("-" * 75)
    
    with open('Newton.txt', 'r') as file:
        for line_num, line in enumerate(file, start=1):
            line = line.strip()
            if not line:
                continue
                
            parts = line.split(',')
            if len(parts) != 3:
                invalid_count += 1
                continue
                
            try:
                u = float(parts[0])
                a = float(parts[1])
                s = float(parts[2])
            except ValueError:
                invalid_count += 1
                continue
                
            value_under_sqrt = u**2 + 2 * a * s
            
            if value_under_sqrt >= 0:
                v = calculate_final_velocity(u, a, s)
                valid_records.append((line_num, u, a, s, v))
                valid_count += 1
                print(f"{line_num:<8} | {u:<10.2f} | {a:<10.2f} | {s:<10.2f} | {v:<10.2f} | Valid")
            else:
                invalid_count += 1
                print(f"{line_num:<8} | {u:<10.2f} | {a:<10.2f} | {s:<10.2f} | {'N/A':<10} | Invalid")
                
    print("-" * 75)
    
    if valid_count > 0:
        max_velocity = -1
        max_object_num = -1
        
        for record in valid_records:
            obj_num, u, a, s, v = record
            if v > max_velocity:
                max_velocity = v
                max_object_num = obj_num
                
        total_velocity = 0
        for record in valid_records:
            total_velocity += record[4]
            
        average_velocity = total_velocity / valid_count
        
        print(f"\nObject with highest final velocity: Object {max_object_num} with v = {max_velocity:.2f} m/s")
        print(f"Average final velocity of all valid objects: {average_velocity:.2f} m/s")
    else:
        print("\nNo valid records found.")
        
    print(f"Total valid records processed: {valid_count}")
    print(f"Total invalid records processed: {invalid_count}")

if __name__ == "__main__":
    main()
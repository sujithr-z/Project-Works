from typing import List
from app.schemas import PropertyState, EconomicState

class PropertyMarketEngine:
    @staticmethod
    def get_initial_properties() -> List[PropertyState]:
        raw_properties = [
            (0, 'GO (Collect  Salary)', 'SPECIAL', 'SPECIAL', 0, 0),
            (1, 'Mediterranean Ave', 'Brown', 'PROPERTY', 60, 6),
            (2, 'Community Chest', 'SPECIAL', 'CHANCE', 0, 0),
            (3, 'Baltic Ave', 'Brown', 'PROPERTY', 60, 6),
            (4, 'Income Tax', 'SPECIAL', 'TAX', 0, 0),
            (5, 'Reading Railroad', 'Railroad', 'RAILROAD', 200, 25),
            (6, 'Oriental Ave', 'Light Blue', 'PROPERTY', 100, 8),
            (7, 'Chance Market Shock', 'SPECIAL', 'CHANCE', 0, 0),
            (8, 'Vermont Ave', 'Light Blue', 'PROPERTY', 100, 8),
            (9, 'Connecticut Ave', 'Light Blue', 'PROPERTY', 120, 10),
            (10, 'Central Bank Audit (Jail)', 'SPECIAL', 'SPECIAL', 0, 0),
            (11, 'St. Charles Place', 'Pink', 'PROPERTY', 140, 12),
            (12, 'Electric Company', 'Utility', 'UTILITY', 150, 15),
            (13, 'States Ave', 'Pink', 'PROPERTY', 140, 12),
            (14, 'Virginia Ave', 'Pink', 'PROPERTY', 160, 14),
            (15, 'Pennsylvania Railroad', 'Railroad', 'RAILROAD', 200, 25),
            (16, 'St. James Place', 'Orange', 'PROPERTY', 180, 16),
            (17, 'Economic News', 'SPECIAL', 'CHANCE', 0, 0),
            (18, 'Tennessee Ave', 'Orange', 'PROPERTY', 180, 16),
            (19, 'New York Ave', 'Orange', 'PROPERTY', 200, 18),
            (20, 'Free Parking (Relief Hub)', 'SPECIAL', 'SPECIAL', 0, 0),
            (21, 'Kentucky Ave', 'Red', 'PROPERTY', 220, 20),
            (22, 'Stock Market Exchange', 'SPECIAL', 'CHANCE', 0, 0),
            (23, 'Indiana Ave', 'Red', 'PROPERTY', 220, 20),
            (24, 'Illinois Ave', 'Red', 'PROPERTY', 240, 22),
            (25, 'B. & O. Railroad', 'Railroad', 'RAILROAD', 200, 25),
            (26, 'Atlantic Ave', 'Yellow', 'PROPERTY', 260, 24),
            (27, 'Ventnor Ave', 'Yellow', 'PROPERTY', 260, 24),
            (28, 'Water Works', 'Utility', 'UTILITY', 150, 15),
            (29, 'Marvin Gardens', 'Yellow', 'PROPERTY', 280, 26),
            (30, 'Go to Central Bank Audit', 'SPECIAL', 'SPECIAL', 0, 0),
            (31, 'Pacific Ave', 'Green', 'PROPERTY', 300, 28),
            (32, 'North Carolina Ave', 'Green', 'PROPERTY', 300, 28),
            (33, 'Tax Reform Hub', 'SPECIAL', 'TAX', 0, 0),
            (34, 'Pennsylvania Ave', 'Green', 'PROPERTY', 320, 30),
            (35, 'Short Line Railroad', 'Railroad', 'RAILROAD', 200, 25),
            (36, 'Chance Economic Event', 'SPECIAL', 'CHANCE', 0, 0),
            (37, 'Park Place', 'Dark Blue', 'PROPERTY', 350, 35),
            (38, 'Luxury Tax', 'SPECIAL', 'TAX', 0, 0),
            (39, 'Boardwalk', 'Dark Blue', 'PROPERTY', 400, 50)
        ]

        result = []
        for pid, name, group, t_type, price, rent in raw_properties:
            result.append(PropertyState(
                id=pid,
                name=name,
                group=group,
                tile_type=t_type,
                base_price=float(price),
                current_market_value=float(price),
                base_rent=float(rent),
                current_rent=float(rent)
            ))
        return result

    @staticmethod
    def update_market_values(properties: List[PropertyState], economy: EconomicState) -> None:
        regime_multipliers = {
            'RECOVERY': 1.05,
            'EXPANSION': 1.15,
            'BOOM': 1.30,
            'INFLATION': 1.20,
            'TIGHTENING': 0.90,
            'RECESSION': 0.75
        }
        mult = regime_multipliers.get(economy.regime, 1.0)
        rate_impact = max(0.5, 1.0 - 1.5 * (economy.central_bank_rate - 0.05))
        inf_impact = 1.0 + economy.inflation_rate * 0.8

        for prop in properties:
            if prop.base_price > 0:
                dev_bonus = 1.0 + (prop.development_level * 0.4)
                new_val = prop.base_price * dev_bonus * mult * rate_impact * inf_impact
                prop.current_market_value = round(max(prop.base_price * 0.4, new_val), 2)
                
                # Rent formula
                new_rent = prop.base_rent * (1.0 + prop.development_level * 0.75) * mult * inf_impact
                prop.current_rent = round(max(1.0, new_rent), 2)

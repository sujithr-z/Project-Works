# Monopoly Economic Simulation - Economic Model Document

## Economic Regimes

The simulation advances through 6 distinct macroeconomic regimes:

| Regime | Base Interest Rate | Inflation Rate | Property Demand | Equities Market Effect |
| :--- | :--- | :--- | :--- | :--- |
| **RECOVERY** | 3.0% | 1.5% | Moderate (+5%) | Slight Growth (+2%) |
| **EXPANSION** | 5.0% | 2.5% | High (+15%) | Steady Expansion (+5%) |
| **BOOM** | 8.0% | 4.0% | Peak (+30%) | Strong Bull Market (+9%) |
| **INFLATION** | 12.0% | 7.0% | High (+20%) | Mixed / Volatile (-1%) |
| **TIGHTENING** | 15.0% | 4.0% | Contracting (-10%) | Bear Market (-4%) |
| **RECESSION** | 2.0% | 1.0% | Low (-25%) | Severe Decline (-8%) |

## Property Valuation Formula

Property market value dynamically recalculates each round:

$$\text{Market Value} = \text{Base Price} \times (1 + 0.4 \times \text{Development Level}) \times \text{Regime Multiplier} \times \text{Interest Rate Factor} \times \text{Inflation Factor}$$

Where:
- $\text{Interest Rate Factor} = \max(0.5, 1.0 - 1.5 \times (\text{Central Bank Rate} - 0.05))$
- $\text{Inflation Factor} = 1.0 + \text{Inflation Rate} \times 0.8$

## Fixed-Income Bond Pricing Model

Bond market prices move inversely with Central Bank interest rates:

$$\text{Bond Price} = \frac{\text{Face Value} \times (1 + \text{Coupon Rate})}{(1 + \text{Central Bank Rate})^2}$$

When central bank interest rates increase, existing bond market prices decrease, and vice versa.

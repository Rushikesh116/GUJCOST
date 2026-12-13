# SHRAVAN PoC: final parts order (option B, 2 Dec 2026)

Layout locked: option B (196 mm body, 15 mm × 3.3 mm R50 legs, motors facing each other, **no gears**), mass about 5 kg.
Prices are approximate (only the Rhino's ₹1,850 is confirmed). Keep **every invoice** for GUJCOST.

## Order tonight: Robokits (ships from Gujarat in 1–2 days)
| Item | Qty | ≈ ₹ |
|---|---|---|
| Rhino RMCS-5031, 100 rpm, 12 V, encoder (**no mounting clamps**) | 7 (6 + 1 spare) | 12,950 |

## Order tonight: online (Robu / Robocraze / Cytron India / Amazon)
**Drive**
| Item | Qty | ≈ ₹ | Note |
|---|---|---|---|
| Cytron MDD10A dual 10 A driver | 3 | 6,300 | 7.5 A peaks rule out smaller drivers |
| 6 mm rigid **flange** coupling (set-screw) | 8 | 1,200 | the flange is the inner leg clamp |
| A3144 hall sensor + 6 mm neodymium magnets | 10 + 10 | 500 | homing |
| MCP23017 I/O expander | 1 (+1) | 400 | |
| BSS138 4-ch level shifter | 4 | 250 | 5 V encoders → 3.3 V |

**Compute**
| Item | Qty | ≈ ₹ | Note |
|---|---|---|---|
| ESP32-S3 DevKitC | 2 | 1,400 | one spare |
| Raspberry Pi 5 4 GB + **active cooler** + A2 microSD 32 GB | 1 | 8,300 | **borrow if possible** (−₹8,000) |
| Pi 5 camera cable (22-pin to 15-pin) | 2 | 200 | Pi 5 only |

**Sensors**
| Item | Qty | ≈ ₹ | Note |
|---|---|---|---|
| MLX90640 thermal camera, **"BAA" 55°** version | 1 | 6,500 | check "BAA" in the listing, not "BAB" |
| Pi camera OV5647 | 1 | 600 | |
| VL53L1X ToF | 4 | 1,600 | front + 2 sides + spare |
| BNO055 IMU | 1 | 2,400 | MPU6050 saves ₹2,350 if needed |

**Power**
| Item | Qty | ≈ ₹ | Note |
|---|---|---|---|
| 3S LiPo 2200 mAh, XT60 | 2 | 3,600 | stacked at the front of the body |
| LiPo balance charger | 1 | 2,800 | **borrow if possible** |
| LiPo safe bag + voltage alarm | 1 + 2 | 600 | needed for travel |
| 5 V 5 A buck (Pi) + small 5 V buck (servo) | 1 + 2 | 700 | |
| XT60 pairs, 20 A blade fuse + holder, kill switch, 14/18/22 AWG wire, capacitors | — | 1,200 | |

**Pods, announcing**
| Item | Qty | ≈ ₹ | Note |
|---|---|---|---|
| MG90S servo | 2 | 500 | gate + spare |
| IR break-beam pair, TCRT5000 | 1 + 2 | 300 | |
| Tin-cure silicone, 100 ml bottles, washers, fluorescent paint | — | 2,500 | |
| Config B puck parts (patent demo) | 1 | 700 | |
| Buzzer, small speaker, bright LEDs, start button | — | 600 | |

**Tools**
| Item | Qty | ≈ ₹ | Note |
|---|---|---|---|
| Digital vernier caliper | 1 | 800 | skip if you have one; needed to measure the Rhino before printing |

## Buy locally (no rush, after Rushikesh's test slice)
| Item | ≈ ₹ | Note |
|---|---|---|
| PETG filament, 2 kg | 2,400 | shell ~880 g, clamps, stems, test slice, pod moulds |
| Glass-fibre cloth (~200 g/m²) + laminating epoxy | 2,000 | legs: 15 mm wide, 3.3 → 1.65 mm thick, R50 mandrel |
| Rubber strip for tread | 300 | last third of the outer arc |
| 110 mm PVC pipe, 1 m | 300 | stop-gap test legs only (see below) |
| M3 screws (8 mm for motors ×24+, **countersunk** for clamps), heat-set inserts, standoffs | 800 | |
| Foam/rubber sheet for the battery tray | 100 | battery sits 1 mm above the front motors |
| Bricks, test-dummy materials | 1,000 | 2 × 2 m test arena |

## Removed from the earlier list
- Rhino mounting clamps (the motor face bolts straight to the wall).
- No gears, shafts or bearings (option B).
- 8th motor (7 is enough; add one later if a motor fails).

## Totals
| | ≈ ₹ |
|---|---|
| Full list (online ~57,000 + local ~7,000) | **~64,000** |
| Borrowing the Pi and the charger | **~53,000** |
| Also MPU6050 instead of BNO055 | **~51,000** |

## Notes
- **PVC test legs at 15 mm wide are about 6–7× softer than fibreglass** and will sag under 5 kg. Use them only for first light gait tests. Make the fibreglass legs early (24 h cure).
- Motors arrive first: measure one with the caliper (length, boss Ø and height, hole circle, cable exit), give the numbers to Rushikesh, and only then print the body.

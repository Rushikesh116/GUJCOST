# BOM for SHRAVAN v2 / Lite / Pro + check of the proposal BOM. Run: python3 -I bom.py
# Status: V = verified price (vendor page or search snippet, checked 2026-11-18); P = proposal's own estimate;
# E = estimate (no live Indian price found). All prices INR incl. GST where the source says so.
import csv, pathlib
HERE = pathlib.Path(__file__).resolve().parent
SEED = 50000
CHECKED = "2026-11-18"

U = {  # shared line items: key -> (item, unit_inr, status, source)
 "pi5_2":   ("Raspberry Pi 5, 2 GB", 6800, "V", "https://thinkrobotics.com/blogs/product-reviews-buying-guides/raspberry-pi-5-price-india-complete-cost-analysis-and-buying-guide (search snippet of ThinkRobotics listing: 2 GB Rs 6,800, 4 GB Rs 7,800)"),
 "pi5_4":   ("Raspberry Pi 5, 4 GB", 7800, "V", "same ThinkRobotics snippet"),
 "pizero":  ("Raspberry Pi Zero 2 W", 1900, "E", "no live price fetched"),
 "sd":      ("microSD 32 GB A1", 350, "E", "-"),
 "cooler":  ("Pi 5 active cooler", 450, "E", "-"),
 "buck5a":  ("5 V 5 A buck converter for Pi", 450, "E", "-"),
 "buck3a":  ("5 V 3 A buck converter", 250, "E", "-"),
 "esp32":   ("ESP32-WROOM-32 DevKit (classic ESP32: 8 PCNT units = 6 encoders in hardware)", 400, "E", "PCNT count: https://raw.githubusercontent.com/espressif/esp-idf/v5.0/components/soc/esp32/include/soc/soc_caps.h"),
 "motor":   ("12 V JGB37-545/GM37-545 gearmotor with Hall AB encoder, 1:50 (112 rpm no-load, 95 rpm / 4.8 kgf.cm rated); lower ratio (1:30-1:40) if the seller has a 12 V one; NOT the 1:90", 1500, "E", "vendor 12 V table: https://rcdrone.top/products/chihai-gm37-545abhl-dc-gear-motor-ab-hall-encoder (spec only; no Indian price found)"),
 "pca":     ("PCA9685 16-channel I2C PWM board (12 BTS7960 PWM lines; OE pin = hardware motor cut)", 250, "E", "-"),
 "tpu":     ("TPU 95A filament 0.5 kg (printed fallback C-legs and toe pads)", 900, "E", "-"),
 "bts":     ("BTS7960 motor driver module (43 A, IS current-sense pin), one per motor", 400, "E", "range Rs 314-764: https://robocraze.com/products/smartelex-bts7960-high-power-dual-channel-43a-dc-motor-driver-module"),
 "mlx":     ("MLX90640 32x24 thermal, 55 deg (7Semi breakout)", 4585, "V", "https://vishaworld.com/products/7semi-mlx90640-55-fov-thermal-camera-ir-array-breakout-qwiic-compatible (Probots Rs 4,799)"),
 "cam":     ("5 MP OV5647 camera + Pi 5 22-pin FFC cable", 800, "E", "-"),
 "cam3":    ("Raspberry Pi Camera Module 3 + FFC cable", 2800, "E", "-"),
 "l5cx":    ("VL53L5CX 8x8 multizone ToF (forward-down)", 760, "V", "https://robocraze.com/products/smartelex-vl53l5cx-tof-image-sensor"),
 "l1x":     ("VL53L1X ToF (chute side + off side)", 400, "P", "proposal line 8 (Rs 1,200 for 3)"),
 "l0x":     ("VL53L0X ToF (2 m)", 200, "E", "-"),
 "mpu":     ("MPU-6050 IMU (gyro yaw + tilt, Madgwick on ESP32)", 200, "E", "-"),
 "bno":     ("BNO055 IMU", 1800, "P", "proposal line 7"),
 "hall":    ("Hall index sensor + magnet per hip (absolute leg phase)", 25, "E", "-"),
 "ina":     ("INA219 battery voltage/current monitor", 200, "V", "range Rs 119-289: https://probots.co.in/ina219-power-monitoring-sensor-dc-power-supply-sensor-breakthrough-module.html"),
 "servo":   ("Magazine servo, chute hardware, break-beam pair", 800, "P", "proposal line 9"),
 "occ":     ("Magazine occupancy sensor + wiring", 200, "P", "proposal line 10"),
 "lipo":    ("LiPo 3S 2200-3000 mAh 25C+", 2000, "E", "-"),
 "chg":     ("LiPo balance charger", 800, "E", "-"),
 "dist":    ("Distribution board, fuse, XT60, kill switch, wiring", 1500, "P", "proposal line 13 less the separate 5 A buck"),
 "glass":   ("Glass cloth, epoxy, PETG mandrels (R55 and R65 leg sets)", 1500, "P", "proposal line 14; cloth Rs 125-200/m2: https://www.aajjo.com/product/fiber-glass-cloth-in-bengaluru-aarvi-industrial-materials"),
 "soft":    ("Silicone (pod skins) + TPU 95A (toe pads, chute, bumper)", 1600, "E", "proposal had Rs 2,000 silicone+PU"),
 "petg":    ("PETG filament 1 kg", 1200, "P", "proposal line 16"),
 "hw":      ("Aluminium/printed hubs, D-shaft couplers, fasteners", 1300, "E", "proposal had Rs 1,500"),
 "podshell":("Pod shell (Daruma capsule) + steel-shot ballast + 100 ml water pouch", 150, "E", "-"),
 "puck":    ("Pod electronics puck: ESP32-C3, INMP441 mic, MAX98357A amp, speaker, LED, 500 mAh LiPo, TP4056", 1100, "E", "-"),
 "arena":   ("Test arena: bricks, plywood step field, heat packs, colour dummies", 600, "E", "-"),
 "cons":    ("Consumables and small spares", 1500, "E", "proposal had Rs 4,000"),
 "lidar":   ("LDROBOT D500/LD19 2D lidar kit (SLAM demo)", 7550, "V", "https://thinkrobotics.com/collections/lidars-online (Rs 7,549.99, snippet)"),
 "radar":   ("HLK-LD2410C 24 GHz presence radar (one pod, demo)", 585, "V", "https://probots.co.in/hlk-ld2410c-24ghz-mmwave-human-presence-sensor-bluetooth.html (Rs 495 + GST)"),
 "tapper":  ("Paper test bed: solenoid tapper + MOSFET + ESP32 + speaker + rubble box", 1500, "E", "-"),
 "spmotor": ("Spare gearmotor", 1500, "E", "as motor line"),
 "spdrv":   ("Spare driver", 400, "E", "as driver line"),
}

V2 = [("pi5_2",1),("sd",1),("cooler",1),("buck5a",1),("esp32",1),("motor",6),("bts",6),("mlx",1),("cam",1),
      ("l5cx",1),("l1x",2),("mpu",1),("hall",6),("ina",1),("servo",1),("occ",1),("lipo",1),("chg",1),("dist",1),
      ("glass",1),("soft",1),("petg",1),("hw",1),("podshell",3),("puck",2),("arena",1),("cons",1)]
LITE = [("pizero",1),("sd",1),("buck3a",1),("esp32",1),("motor",6),("bts",6),("mlx",1),("cam",1),("l0x",3),
        ("mpu",1),("hall",6),("servo",1),("occ",1),("lipo",1),("chg",1),("dist",1),("glass",1),("soft",1),
        ("petg",1),("hw",1),("podshell",3),("arena",1),("cons",1)]
PRO = [k for k in V2 if k[0] not in ("pi5_2","cam","mpu","puck","podshell")] + [
       ("pi5_4",1),("cam3",1),("bno",1),("puck",4),("podshell",4),("lidar",1),("l5cx",1),("radar",1),
       ("tapper",1),("spmotor",2),("spdrv",1)]
# v2.1 = the build for the 18 Dec 2026 proof of concept: 1:50 motors, PCA9685 to fix the pin count, BNO055 for yaw,
# no per-hip Hall index (legs start from a parked jig pose), no pod electronics (Config A pods), a spare motor and
# printed fallback legs because there is no time to re-order.
V21 = [("pi5_2",1),("sd",1),("cooler",1),("buck5a",1),("esp32",1),("pca",1),("motor",6),("spmotor",1),("bts",6),
       ("mlx",1),("cam",1),("l5cx",1),("l1x",2),("bno",1),("ina",1),("servo",1),("occ",1),("lipo",1),("chg",1),
       ("dist",1),("glass",1),("soft",1),("petg",1),("tpu",1),("hw",1),("podshell",3),("arena",1),("cons",1)]
VARIANTS = {"v2": V2, "lite": LITE, "pro": PRO, "poc21": V21}

# Proposal BOM as printed (pp. 24-25), to verify the stated core total of 43,950
PROPOSAL = [7200,800,7800,1500,3200,1000,1800,1200,800,200,100,3500,1800,1500,2000,1200,1500,4650,4000]

def rows(name):
    out = []
    for key, q in VARIANTS[name]:
        item, unit, st, src = U[key]
        out.append((name, item, q, unit, q * unit, st, src))
    return out

def main():
    lines, md = [], []
    p = sum(PROPOSAL)
    print(f"proposal: {len(PROPOSAL)} lines sum = {p} (stated 43,950); with CO2 module = {p+1800}; "
          f"contingency core {100*(SEED-p)/SEED:.1f}%, with CO2 {100*(SEED-p-1800)/SEED:.1f}%")
    for name in VARIANTS:
        r = rows(name); tot = sum(x[4] for x in r)
        byst = {s: sum(x[4] for x in r if x[5] == s) for s in "VPE"}
        print(f"{name}: total Rs {tot:,}  contingency vs seed {100*(SEED-tot)/SEED:.1f}%  "
              f"(verified {byst['V']:,}, proposal-est {byst['P']:,}, estimate {byst['E']:,})")
        lines += r
        md.append(f"\n**{name.upper()} — total Rs {tot:,}; contingency against the Rs 50,000 seed: Rs {SEED-tot:,} "
                  f"({100*(SEED-tot)/SEED:.1f}%). Verified prices Rs {byst['V']:,} · proposal estimates Rs {byst['P']:,} · "
                  f"new estimates Rs {byst['E']:,}.**\n")
        md.append("| Item | Qty | Unit (Rs) | Line (Rs) | Status | Source / note |\n|---|---:|---:|---:|:---:|---|")
        for _, item, q, unit, line, st, src in r:
            s = src
            if "http" in src:
                url = src.split()[0] if src.startswith("http") else src[src.index("http"):].split()[0].rstrip(")")
                s = src.replace(url, f"[link]({url})")
            md.append(f"| {item} | {q} | {unit:,} | {line:,} | {st} | {s} |")
    with open(HERE / "bom.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["variant","item","qty","unit_inr","line_inr","status(V/P/E)","source","checked"])
        for x in lines: w.writerow(list(x) + [CHECKED])
    (HERE / "bom_tables.md").write_text("\n".join(md) + "\n")

if __name__ == "__main__":
    main()

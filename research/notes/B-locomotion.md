# Workstream B: locomotion and mechanics at minimum cost (SHRAVAN)

Labels: [V] verified from a fetched/searched source (URL given), [E] estimate/calculation, [J] judgement. Prices "checked 2026-11-18" are as seen in search snippets or fetched pages; GST treatment varies by vendor. Budget used: 16 searches, 11 fetches (several fetches failed: robu.in 403, thinkrobotics 429, zbotic 403, two PDFs unreadable).

## 0. Headline findings

1. **The hip motor is the weak link.** Every Indian JGB37-520 listing I could read has stall torque far below the proposal's needs: 107 rpm = 3 kg.cm (0.29 N.m); 30 rpm = 8 kg.cm (0.78 N.m). "20 kg.cm" was not found on any 12 V encoder listing at a usable speed. A 520-class motor needs a different gearing or a bigger (545/555 or 37D) motor.
2. **Indian kg.cm numbers: the table lists both.** Probots tables give "rated torque" and "stall torque" separately (107 rpm: 0.84 / 3 kg.cm; 30 rpm: 2.3 / 8 kg.cm). Rated is about 28-29% of stall. A bare "20 kg.cm" in a headline should be assumed to be STALL until a table says otherwise [J].
3. **The 0.74 N.m static torque is conservative; the 2.2 N.m peak is a single-leg worst case, not the typical peak** (section 3).
4. **DRV8833 cannot be used on 3S** (VM recommended max 10.8 V, abs max 11.8 V, pack is 12.6 V full).
5. **ESP32-S3 has too few PCNT units for 6 encoders** (4 units x 2 channels from my recollection, [E] not verified here; classic ESP32 has 8). Use an RP2040 PIO co-processor or software/ISR decoding.
6. **Pod: the lead's reasoning is correct** (I reproduce 41.8 deg cap edge, 55.6 deg tip-over, 4.3 mm barrier) and the pod is bistable. Fix: capsule/egg shape with the CG below the centre of the lower hemisphere (section 6).

## 1. Locomotion family evidence

| Robot | Size / mass | Measured speed | Obstacle capability | Cost | Source |
|---|---|---|---|---|---|
| RHex (original) | ~0.5 m class | up to ~1 body length/s (abstract: "exceeding" 1 BL/s; I could not read the full paper) | height variations "well exceeding body clearance" | research | [CMU RI](https://www.ri.cmu.edu/publications/rhex-a-simple-and-highly-mobile-hexapod-robot) [V abstract] |
| X-RHex Lite | ~ research | 5+ BL/s per MiniRHex designers | n/a | ~US$20,000 | [IEEE Spectrum](https://spectrum.ieee.org/minirhex-makes-wigglylegged-unstoppability-tiny-and-affordable) [V] |
| MiniRHex | < 0.5 kg, payload 3 kg | max ~2 BL/s (motors "a little slower than I would like") | clambers over obstacles about its own height, scaled stairs | ~US$200-250 (Dynamixel XL-320, 3D-printed legs) | same IEEE Spectrum [V] |
| Mini-Whegs | 9 cm | >10 BL/s sustained | climbs obstacles taller than leg length; jumping variant 2-3 BL high, 22 cm | n/a | [Case Western](https://engineering.case.edu/research/labs/biologically-inspired-robotics/mini-whegs), [IROS03](https://users.dimi.uniud.it/~antonio.dangelo/contrib/iros03-1010.pdf) [V via search; method not stated] |
| Whegs I/II | large | 5.5 km/h = 3 BL/s in thick lawn | n/a | n/a | [IROS03](https://users.dimi.uniud.it/~antonio.dangelo/Robotica/2012/helper/iros03-964.pdf) [V via search] |
| Small RHex-style hexapod (6000 N/m effective leg) | small | n/a | 8, 17, 23 mm book stacks passed; 31 mm too tall to surmount reliably | n/a | [CMU Ackerman12](https://www.cmu.edu/me/robomechanicslab/ws/papers/Ackerman12.pdf) [V via search] |
| RHex-style fiberglass-leg hexapod (R=70 mm legs, 20 mm wide) | 6.5 kg, 450x280x200 mm | not reported | not reported | n/a | [PMC4808748](https://pmc.ncbi.nlm.nih.gov/articles/PMC4808748) [V] |

Not found: measured speed/step height for hobby gearmotor RHex builds (Hackaday/Instructables), EduBot, iRHex numbers. Not claimed.

**Speed context [E]:** target 0.10 m/s on a 0.24 m body = 0.4 BL/s, far below the 1-2 BL/s that RHex-class robots demonstrate. Speed is not the risk; torque, leg stiffness and traction on rubble are.

**Obstacle rule of thumb [J]:** reported cases clear about 1x body/leg height only with tuned legs (MiniRHex) and a 6000 N/m small robot failed at 31 mm. For SHRAVAN (hip height 130 mm) plan on reliable ~40-50 mm steps (~0.3-0.4 hip height), stretch 65 mm with run-up/gait tuning.

**Verdict [J]:** keep RHex. It is the only family in the list that (a) is demonstrated at the 3-6 kg scale in the literature, (b) is compliant by construction (fiberglass C-legs, so ABR-II is naturally satisfied), (c) needs only 6 motors and no transmissions or tracks. Tracks: no compliance story, high friction on rubble, still need 2 motors but a belt/track build is more costly in custom parts. Wheg/Mini-Whegs: faster, but 3-spoke whegs on 1 motor are a different robot and the evidence is at 9 cm and large (Whegs II) scale, not 3.5 kg. Fallback if torque is short: smaller leg radius (R 50-55 mm) cuts torque proportionally.

## 2. C-leg design rules and fabrication

- [V] RHex uses half-circular fiberglass-composite legs; commercial polymers "unlikely to meet stiffness, robustness, minimum plastic effect"; getting a circular fibreglass leg to the right stiffness "relies heavily on trial and error" ([PMC4808748](https://pmc.ncbi.nlm.nih.gov/articles/PMC4808748)).
- [V] That paper: leg R=70 mm, w=20 mm (very close to ours: R65, w20), robot 6.5 kg; stiffness target ~2000-2500 N/m per leg from stride frequency 2-4 Hz, halved for tripod, divided by 3. Measured: (0,90)/0 E-glass layup 2591 N/m but too little lateral stiffness (robot could not run straight); layup with outer (-45/0/45)/90 plies and inner 0 plies gave 2555 N/m and improved lateral/torsional stiffness (robot walked and leapt). Equivalent moduli: 26.8 GPa (0 deg), 19.2 GPa (-45/0/45), 9.2 GPa (-45/0/45)-90.
- [V] MiniRHex: biological dimensionless leg stiffness about 10 (5-15); first printed legs were 60 (too stiff); thinning to about half the material gave 15. They report stiffness "roughly correlates with the square of thickness" (a thin-beam model would say cube; treat as empirical) ([IEEE Spectrum](https://spectrum.ieee.org/minirhex-makes-wigglylegged-unstoppability-tiny-and-affordable)).
- [V] T-RHex design used Castigliano's theorem with 1-2 mm tip deflection for a 100 mm-dia semicircle and a max-stress check vs yield ([Microspine legs](https://www.seas.upenn.edu/~posa/DynamicWalking2020/659-974-1-RV.pdf)).
- [E] Scaling for SHRAVAN: k ~ proportional to mass at the same stride frequency: 2250 x 3.5/6.5 = about 1200 N/m per leg. A rough semicircular-cantilever estimate with E_eq 19 GPa, w 20 mm, t_eff 2-2.5 mm gives ~600-1200 N/m, i.e. the proposed 2.5/1.25 mm grading is in the right range, tolerance +-50%. Under 11.4 N the leg would deflect ~10 mm. **Test each leg with a spring scale (apply 11.4 N at the tip, measure deflection); tune plies, not geometry.**
- [J] Use +-45 plies in the outer layers (lateral/torsional stiffness) as the PMC paper found; pure 0/90 gave a robot that could not run straight.
- Failure modes: published failure data (creep, delamination, fatigue, hip-clamp slip) NOT found. [J] Known risks to design out: delamination at the clamp/bolt holes (add a bonded printed or aluminium hub with D-shaft, do not drill through the graded section), PETG/PLA creep if legs are printed (printed legs good only for prototypes), toe-pad peel (mechanical key in the tip), set-screw slip on the gearmotor D-shaft (use flat + thread-lock, or a keyed hub).
- Indian prices found: glass cloth 200 GSM listings Rs 125-200 per m2 (Noida / Bengaluru) and woven roving 200 GSM Rs 215/kg ([aajjo Bengaluru](https://www.aajjo.com/product/fiber-glass-cloth-in-bengaluru-aarvi-industrial-materials), [IndiaMART woven roving](https://m.indiamart.com/impcat/woven-roving.html), checked 2026-11-18, marketplace snippets). Epoxy resin/hardener and carbon strip: price NOT found. [E] area for 6 legs incl. waste ~1-2 m2 glass cloth = Rs 250-400; epoxy ~0.5 kg at ~Rs 600-1,200/kg (estimate, verify locally). Total legs under ~Rs 1,500 plus mandrel print.

## 3. Motors

### 3a. Verified datasheet-type numbers (12 V)

| Motor | No-load rpm | Rated torque | Stall torque | Stall / rated current | Price (INR) | Source |
|---|---|---|---|---|---|---|
| JGB37-520 107 rpm (1:56) | 107 (+-20%) | 0.84 kg.cm (0.082 N.m) @ ~60 mA (Seeed: 150 mA load point) | 3 kg.cm (0.29 N.m) | stall 1.2 A | Rs 499 incl GST (no encoder stated) | [Probots](https://probots.co.in/jgb37-520-dc12v-107-rpm-miniature-speed-reduction-gear-dc-motor.html), [Seeed](https://www.seeedstudio.com/Geared-Motor-ASLONG-JGB37-520-107RP-p-2167.html) [V] |
| JGB37-520 30 rpm | 30 | 2.3 kg.cm (0.23 N.m) | 8 kg.cm (0.78 N.m) | stall 0.8 A, rated 0.19 A | Rs 799 incl GST (listing out of stock) | [Probots](https://probots.co.in/jgb37-520-high-torque-dc-gear-motor-12v-30rpm.html) [V]; FAQ on same page says stall 5-8 kg.cm, 1-1.5 A (inconsistent) |
| JGB37-520 200 rpm | 200 | n/a | listed 0.6 kg.cm (likely rated, unclear) | n/a | Rs 414 | [Zbotic](https://zbotic.in/product/jgb37-520-dc12v-200rpm-min-miniature-forward-and-reverse-brushed-dc-speed-reducer-motor/) [V via search snippet] |
| JGB37-520 100 rpm | 100 | n/a | n/a | n/a | Rs 499 | [Makerbazar](https://makerbazar.in/products/jgb37-520-12v-300rpm-metal-gear-dc-motor) [V via search] |
| JGB37-520 10 rpm | 10 | n/a | claim "10-15 kg.cm", unsourced | n/a | Rs 899 | [Probots](https://probots.co.in/jgb37-520-high-torque-dc-gear-motor-12v-10rpm.html) [V price only] |
| 25GA-370 12 V 26 rpm with encoder | 26 | not found | not found | not found | Rs 696 | [Zbotic](https://zbotic.in/product/25ga-370-12v-26rpm-dc-reducer-gear-motor-with-encoder/) [V price]; seller claim 4-6 kg.cm stall for 130 rpm version, unverified |
| Pololu 37D 6.3:1, 64 CPR enc (reference) | ~1000 | n/a (theoretical stall only) | 3.0 kg.cm (42 oz.in) extrapolated | stall 5.5 A | US$70.95 | [Pololu 4757](https://www.pololu.com/product/4757/faqs) [V via search; Pololu says stall values are theoretical] |
| N20 12 V | not researched; [J] far too weak (stall typically < 1 kg.cm at useful rpm) | | | | | not verified |
| Robokits RMCS series | not found | | | | | no listing found; needs a direct look at robokits.co.in |

Encoder on JGB37-520 versions: 11 PPR Hall (motor shaft) per Chihai listing, encoder VCC is 3.3-5 V, NEVER 12 V ([rcdrone.top listing](https://rcdrone.top/products/chihai-chr-gm37-520-abhl-11ppr-hall-encoder-dc-gear-motor)). Encoder-version Indian prices: not found; [E] about Rs 700-1,200 each.

### 3b. Requirement check

Geometry: hip is at one end of the 130 mm chord; the leg arc has radius R=65 mm and the rolling contact is the lowest point of the circle, which sits directly below the circle centre. The circle centre is 65 mm from the hip at angle phi, so the horizontal offset hip-to-contact is R sin(phi) [E, geometry]. Hence:

- Static hip torque for P=11.4 N (3 legs share 34.3 N): T = P R sin(phi). Max 0.74 N.m at phi=90 deg. In a +-30 deg stance (60 deg total) T_max = 0.37 N.m. **So the proposal's 0.74 N.m is already a x2 margin for level walking** [E]. (Consistent with the lead.)
- Climbing: the lead's 2.2 N.m equals 17.2 N (half the weight) on ONE leg x 130 mm. If half the weight is shared by two legs it is 8.6 N x 0.13 = 1.1 N.m per leg. The 130 mm lever requires the chord horizontal, i.e. the tip hooked on an edge as high as the hip, which is the 130 mm obstacle. For a 50 mm edge the chord is ~38 deg from horizontal, lever ~103 mm, and with friction/horizontal force add ~20-30% [E]. **Realistic peak 1.0-1.5 N.m per leg; 2.2 N.m is a single-leg absolute bound** (agree with the lead's number as bound, not as expected value).
- Required speed [E]: stride per stance = 2 R sin(30 deg) = 65 mm per 60 deg stance. 0.10 m/s => 1.54 Hz cycle (1.14 Hz for 0.074 m/s). Tripod alternating, 50% duty: stance 0.325 s => 60 deg/0.325 s = 31 rpm under load; swing 300 deg in 0.325 s => 154 rpm. Average 92 rpm. With duty 0.6, stance ~26 rpm, swing ~190 rpm. So **need >= ~200 rpm no-load at the output with >= 0.4 N.m rated at 30 rpm and >= 1.2 N.m peak**. Mechanical power in stance only ~1.3 W per motor (0.4 N.m x 3.3 rad/s); it is torque, not power, that is demanding.
- Fit: 107 rpm JGB (stall 0.29 N.m): fails both torque and swing speed. 30 rpm JGB (stall 0.78 N.m, rated 0.23 N.m): torque barely meets only static 0.74 at stall, no margin, swing speed 5x too slow. Stall at 12 V with a 0.8-1.2 A motor gives a hard ceiling. [J] The Buehler clock with a slow stance and fast swing is hard for a single-ratio 520.
- Options [J]: (1) reduce to R=50-55 mm legs (torque x0.8-0.85), (2) a 37 mm 545/555 motor (stall current 4-6 A class, like the 37D reference at 5.5 A) with a ~20-30:1 ratio, or Pololu-class 37D (expensive, US$70), (3) a bigger-ratio 520 for stance and accept a slow swing: swing at 30 rpm is impossible. (4) Use 3-4 kg.cm rated, 0.35-0.45 N.m, with stall >= 25 kg.cm (2.5 N.m) at 60-100 rpm no-load: look for 37 mm "JGB37-545/555" or 12 V 60-100 rpm "high torque" listings with a full table. No such Indian listing was found in this pass. Ask the vendor for rated torque at rated rpm, not stall.
- **Is 2.0 A stall realistic? [J/E]** For 520-class JGB motors listed stall current is 0.8-1.2 A (verified above), for 37D class 5.5 A (verified). 2.0 A is plausible only for a mid-size motor whose stall is ~10-15 kg.cm; it is not a fact to plan on. Plan the driver and battery for >= 3 A stall per channel until the actual motor is characterised (stall test with a bench PSU and current limit).

## 4. Drivers

| Driver | Motor V range | Current | Current sense | Price (INR) | Notes |
|---|---|---|---|---|---|
| DRV8833 | 2.7-10.8 V recommended, abs max 11.8 V | 1.5 A/ch cont (datasheet class) | no | not collected | **Not usable on 3S 12.6 V** ([TI DRV8833](https://www.ti.com/document-viewer/DRV8833/datasheet/detailed_description), [dtsheet copy](https://dtsheet.com/doc/2667335/ti1-drv8833-dual-h-bridge-motor-driver-datasheet)) [V] |
| TB6612FNG | 2.5-13.5 V, abs max 15 V | ~1.2 A cont/3.2 A peak per ch [E memory] | no | Rs 209 ([Probots](https://probots.co.in/tb6612fng-dual-channel-dc-motor-driver-module.html)), Rs 217 ([Hubtronics](https://hubtronics.in/peripheral-modules?page=6)) | 12.6 V is 0.9 V under the operating max; limit by [Pololu forum](https://forum.pololu.com/t/tb6612fng-15v-or-13-5v/15781) [V]. Tight with regen spikes: add a 470-1000 uF cap per board. |
| DRV8871 | 6.5-45 V | 3.6 A peak | sense/limit resistor on ILIM, no analog output for some modules (one retailer says "internal current measurement"), uncertain | module Rs 1,699 listed on Fruugo (high), bare IC Rs 189 ([DNA Tech](https://www.dnatechindia.com/)) | one H-bridge each, 6 needed; [V price via search], sense claim unverified |
| BTS7960 module | 5.5-27 V | 43 A | IS pin per chip (chip feature) [E] | Rs 314-764 each ([Robocraze](https://robocraze.com/products/smartelex-bts7960-high-power-dual-channel-43a-dc-motor-driver-module): Rs 764 dual-channel SmartElex; Rs 314 BTS7960B; Robosap Rs 380 ex GST) | oversized, heavy, 6 needed = Rs 1,900-4,600 |
| Cytron MDD10A | 5-30 V | 10 A cont/30 A peak, 2 ch | none | Rs 1,858 ([Robu](https://robu.in/?p=1963112), Zbotic) | too costly for 3 boards |
| Cytron MDD3A, VNH5019 | not researched | | VNH5019 has a CS pin [E memory] | not found | out of budget this pass |
| L298N | 5-35 V (note ~2 V bridge drop) | 2 A/ch | no | ~Rs 100-150 [E] | Why not: bipolar bridge loses ~2 V (eats 17% of 12 V), heats, bulky, no PWM-friendly fast decay. [J] |

Current sensing add-ons (checked 2026-11-18): ACS712 30 A module Rs 73 (Zbotic) to Rs 139 (iBots), 5 A module Rs 106 (Zbotic) to Rs 129 (Probots) ([Zbotic](https://zbotic.in/product/acs712-5a-range-current-sensor-module/), [Probots](https://probots.co.in/current-sensor-ac-dc-module-with-analog-output-acs712-5a.html)); INA219 CJMCU-219 Rs 119 (Rytronics) to Rs 289 (Probots) ([Probots](https://probots.co.in/ina219-power-monitoring-sensor-dc-power-supply-sensor-breakthrough-module.html)). INA219 has only 4 I2C addresses [E], so 6 units need two I2C buses (S3 has two) or a multiplexer.

**Recommendation [J]:** 3x TB6612FNG boards (Rs ~630) for 6 motors if the chosen motor has stall <= 1.5 A (with firmware current-limit trip via the sense add-on); 6x ACS712-5A (Rs ~640-780) on the motor leads or a 0.1 ohm low-side shunt per motor read by the ADC; sample at PWM mid-on-time. If a 4-6 A class motor is chosen, switch to 6x BTS7960 (use its IS pin) at Rs ~1,900-2,300 total. Do not use DRV8833.

## 5. Encoder decoding

- [V] ESP-IDF docs confirm PCNT does quadrature decoding by combining edge and level inputs, with a 16-bit counter and a glitch filter, but the docs only point to SOC_PCNT_UNITS_PER_GROUP/SOC_PCNT_CHANNELS_PER_UNIT and say counts differ per chip ([docs, S3](https://docs.espressif.com/projects/esp-idf/en/v5.0.4/esp32s3/api-reference/peripherals/pcnt.html)). The raw soc_caps.h fetch did not contain the counts.
- [E, from memory, not verified here] ESP32-S3: 4 PCNT units x 2 channels; classic ESP32: 8 units x 2 channels; RP2040: 8 PIO state machines (2 PIO blocks x 4), RP2350: 12 (3 PIO blocks).
- A full 4x quadrature encoder uses one PCNT unit (both channels) => S3 handles 4 encoders; 6 do not fit.
- Load estimate [E]: 11 PPR x 4 x ratio... at the output shaft (30:1) 1,320 counts/rev; at 150 rpm output the motor shaft is 4,500 rpm = 75 rev/s => 3.3 kHz x 4 edges... about 3.3 k edges/s per encoder, 20 k edges/s for six, fine for GPIO interrupts in IRAM on an S3 (~10% CPU at 5 us/ISR) but jitter-sensitive with Wi-Fi.
- **Recommendation [J]:** (a) cheapest: keep ESP32-S3 as is, use 4 PCNT for the encoders that matter (one per tripod leg pair, e.g. 2 per tripod) and decode the other 2 with ISRs; or (b) cleanest: add an RP2040 Pico (Rs ~350-500) as a PIO quadrature co-processor over UART/I2C at 1 kHz; or (c) swap in a classic ESP32 (8 units) if camera/AI needs allow it (S3 is probably needed for vision; check workstream C). Since the gait is open-loop with a Buehler clock, even homing by stall/current can substitute for some encoders [J].

## 6. Self-righting

### 6a. Robot flipping (RHex-class)
- [V] RHex cannot carry dedicated self-righting appendages ("imperatives of dynamical operation preclude" them), so it flips using legs and dynamics: an empirically developed energy-pumping procedure first, then a model-based sagittal-plane controller (IJRR 2004) with a hybrid pumping strategy that overcomes actuator torque limits, with experiments on a wide range of surfaces ([CMU RI](https://www.ri.cmu.edu/publications/model-based-dynamic-self-righting-maneuvers-for-a-hexapedal-robot), [Multi-point contact models](https://www.ri.cmu.edu/?p=8980)). I could only read abstracts: success rates and mass not obtained.
- [J] For SHRAVAN a rounded domed roof (no flat top) plus a low CG help; hip torque margin (section 3) also limits flipping. A 3.5 kg robot with ~1 N.m peak hips may not flip; test early.

### 6b. Pod verification (reproduced numerically)

Pod: cylinder radius r = 30 mm, height 70 mm, base is a spherical cap of radius Rb = 45 mm, CG at 32 mm above the lowest point.

- Upright stability [E]: centre of curvature at 45 mm height, CG at 32 mm, so CG is 13 mm below the centre of curvature: stable (matches the roly-poly criterion "CG below the centre of rotation": [Illinois physics Q&A](https://van.physics.illinois.edu/ask/listing/26904) [V]). CG height while rolling on the cap: h(theta) = 45 - 13 cos(theta), rising from 32 mm.
- Cap edge: sin(alpha) = 30/45 => alpha = 41.8 deg; cap depth 45(1 - cos 41.8) = 11.5 mm.
- Beyond 41.8 deg the pod pivots on the rim edge. CG over the rim when tan(tilt) = 30/(32 - 11.5) => 55.6 deg. CG height at the barrier = sqrt(30^2 + 20.5^2) = 36.3 mm.
- Lying on its side, CG height = 30 mm (cylinder radius) < 32 mm upright, so the side is lower energy than upright. Barrier from lying to upright = 36.3 - 30 = 6.3 mm; from upright to lying = 4.3 mm. **Pod is bistable; the lead is right.** (Equivalent energy at 0.05-0.2 kg is millijoules: any bump or slope flips it either way.)
- The general criterion [E; consistent with the Gomboc / mono-monostatic literature, [Wikipedia Gomboc](https://en.wikipedia.org/wiki/G%C3%B6mb%C3%B6c) states one stable and one unstable equilibrium; a weighted sphere is mono-monostatic]: stable rest poses are local minima of the distance r(phi) from the CG to the outer surface (on the convex hull). Monostatic means r(phi) has exactly one minimum (base) and one maximum (apex).
- Also check the top: a flat top has a local minimum of distance at its centre (CG height 58 mm), so a flat-topped pod can also rest upside down stably. Use a domed top.

**Design rule and corrected geometry [E/J]:**
1. Outer shape: capsule or egg whose whole surface is convex with no flat faces; lower end a hemisphere of radius Rb >= pod radius r (so there is no rim and no cylinder-side local minimum).
2. CG must be below the centre of the lower hemisphere: h_cg <= 0.35-0.5 Rb (ballast at the very bottom, steel/lead shot in the base).
3. Restoring torque = M g (Rb - h_cg) sin(theta): aim Rb - h_cg >= 0.5 Rb.
4. Example with 60 mm diameter, 70 mm tall: bottom hemisphere R=30, 10 mm straight section, top hemisphere R=30 (domed top). CG at 10-12 mm above base (e = 18-20 mm below the hemisphere centre). Check: CG distance to cylinder wall points increases monotonically from 30 mm at the hemisphere equator with CG offset (sqrt(30^2 + 18^2) = 35 mm) up to the top, with no local minimum except the base. This needs most mass in the bottom 15 mm. If ballast cannot reach there, use a squatter pod: Rb = 30 and height 50 mm (sphere-like).
5. [J] Verify physically: drop the 3D print on its side onto a hard surface and on a 10 deg slope 20 times; 20/20 must recover.

## 7. Cheap ABR-II "compliant" story

- Compliant C-legs: already compliant; stiffness numbers 1200 N/m class (section 2), documented tuning in [PMC4808748](https://pmc.ncbi.nlm.nih.gov/articles/PMC4808748). Show a force-deflection plot (spring scale + ruler = free) for every leg, plus an FGM statement (thickness/ply grading).
- Soft toe pads: PU/TPU 95A pads cost almost nothing; benefit numbers not found.
- Compliant spine: [J] a 2-segment body with a TPU or spring-steel flexure hinge; adds cost/complexity, no benefit numbers found, skip unless a judge asks.
- Soft chute and soft pods: [J] TPU-printed pod shell (Shore 95A) + 3D-printed capsule geometry from section 6 gives a soft, self-righting pod at near-zero cost; claim impact absorption by drop test (measure with the on-board IMU).
- MiniRHex shows stiffness tuning by thickness alone ([IEEE Spectrum](https://spectrum.ieee.org/minirhex-makes-wigglylegged-unstoppability-tiny-and-affordable)); no quantified "compliance benefit" figure was found beyond that.

## Open questions
- A named Indian 12 V encoder gearmotor with a full table (rated torque at 60-100 rpm >= 0.4 N.m); ask vendors for torque-speed curves. Robokits RMCS not found.
- Exact PCNT unit counts (S3 4? ESP32 8?) from soc_caps.h/TRM.
- Epoxy and carbon strip prices; leg failure statistics; hobby RHex measured speeds.

## Sources
- https://www.ri.cmu.edu/publications/rhex-a-simple-and-highly-mobile-hexapod-robot
- https://spectrum.ieee.org/minirhex-makes-wigglylegged-unstoppability-tiny-and-affordable
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4808748
- https://www.cmu.edu/me/robomechanicslab/ws/papers/Ackerman12.pdf
- https://www.seas.upenn.edu/~posa/DynamicWalking2020/659-974-1-RV.pdf
- https://engineering.case.edu/research/labs/biologically-inspired-robotics/mini-whegs
- https://users.dimi.uniud.it/~antonio.dangelo/contrib/iros03-1010.pdf
- https://users.dimi.uniud.it/~antonio.dangelo/Robotica/2012/helper/iros03-964.pdf
- https://probots.co.in/jgb37-520-dc12v-107-rpm-miniature-speed-reduction-gear-dc-motor.html
- https://probots.co.in/jgb37-520-high-torque-dc-gear-motor-12v-30rpm.html
- https://www.seeedstudio.com/Geared-Motor-ASLONG-JGB37-520-107RP-p-2167.html
- https://www.pololu.com/product/4757/faqs
- https://rcdrone.top/products/chihai-chr-gm37-520-abhl-11ppr-hall-encoder-dc-gear-motor
- https://www.ti.com/document-viewer/DRV8833/datasheet/detailed_description
- https://forum.pololu.com/t/tb6612fng-15v-or-13-5v/15781
- https://probots.co.in/tb6612fng-dual-channel-dc-motor-driver-module.html
- https://robocraze.com/products/smartelex-bts7960-high-power-dual-channel-43a-dc-motor-driver-module
- https://robu.in/?p=1963112
- https://zbotic.in/product/acs712-5a-range-current-sensor-module/
- https://probots.co.in/ina219-power-monitoring-sensor-dc-power-supply-sensor-breakthrough-module.html
- https://docs.espressif.com/projects/esp-idf/en/v5.0.4/esp32s3/api-reference/peripherals/pcnt.html
- https://www.ri.cmu.edu/publications/model-based-dynamic-self-righting-maneuvers-for-a-hexapedal-robot
- https://van.physics.illinois.edu/ask/listing/26904
- https://en.wikipedia.org/wiki/G%C3%B6mb%C3%B6c
- https://www.aajjo.com/product/fiber-glass-cloth-in-bengaluru-aarvi-industrial-materials
- https://m.indiamart.com/impcat/woven-roving.html

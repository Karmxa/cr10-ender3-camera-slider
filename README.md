# DIY Motorized Camera Slider (CR-10 V1 + Ender 3 Pro)

Turn a scrapped **Creality CR-10 V1** and **Ender 3 Pro** into a smooth, solo-filmmaking motorized camera slider—with **zero soldering, zero drilling, and zero firmware flashing**.

Designed around a **FeiyuTech SCORP-Mini 2** gimbal + **Sony ZV-E10** (~1.5 kg total payload), pairing slow G-code motion presets with the gimbal's built-in AI tracking for hands-free "ghost camera operator" shots.

![Finished build concept mockup](docs/images/finished_mockup.jpg)

---

## Repository Contents

* **`stl/gimbal_mount_method_b/`** — Zero-drill 4-arm X-mount + center `1/4"-20` hub (`195–250 mm` CR-10 bed-hole spacing, fits any printer `≥ 180 mm`).
* **`stl/gimbal_mount_method_a_drill/`** — Optional 1-piece low-profile puck if you prefer drilling 2 small M4 holes.
* **`stl/compact_upgrade_and_console/`** — **Phase 8 Compact Upgrade** (all A1 Mini `180 × 180 mm` bed friendly!):
  * `slider_compact_foot_print2x.stl` (`174 × 34 × 32 mm`) — ditches the outer CR-10 frame for a >50% smaller single-rail footprint.
  * `console_psu_cradle_print2x.stl` + `console_lcd_dock_front.stl` — all-in-one desktop studio console uniting MeanWell PSU + mainboard + angled LCD.
  * `mainboard_case_base.stl` + `mainboard_case_lid.stl` — 100% enclosed, passively vented 2-piece case for the **Creality V4.2.2** board with open-top wire cutouts.
* **`gcode/`** — 9 ready-to-copy microSD presets with soft-start cinema acceleration (`M201 Y50`, `M205 Y1.0`).
* **`scripts/`** — Parametric Python generators used to build and watertight-verify every `.stl` file.

---

## Shopping List (~ \$4 at a Hardware Store)

* **1× `1/4"-20 × 3/4"` hex bolt** (`7/16"` wrench size) — threads directly into the bottom of the SCORP-Mini 2. *(If using a `1"` bolt instead, also print `bolt_spacer_6mm.stl`.)*
* **4× `M4 × 25 mm` bolts + 4× `M4` nuts + 4× `M4` washers** — joins the 4 printed arms to the center hub.
* **Reused from scrapped printers:** 4× CR-10 `M4` bed screws + 4× leveling knobs, zip ties, and amber Kapton tape.

> [!CAUTION]
> Unplug **both** printers from the wall and wait 5 minutes before touching any wires. **Never** open the black plastic AC cover on the bottom of the Ender 3 Pro power supply.

---

## Phase 1: 3D Print Your Parts

Recommended slicer settings: **PLA+ or PETG**, `0.2 mm` layer height, **4 walls**, **40% gyroid/cubic infill**, **supports OFF** (every STL prints flat as-is).

| Part | File | Qty |
| :--- | :--- | :---: |
| Center `1/4"-20` Hub | [`stl/gimbal_mount_method_b/gimbal_puck_nodrill_center.stl`](stl/gimbal_mount_method_b/gimbal_puck_nodrill_center.stl) | 1 |
| Zero-Drill X-Arms (`172 mm`) | [`stl/gimbal_mount_method_b/gimbal_nodrill_arm_print4x.stl`](stl/gimbal_mount_method_b/gimbal_nodrill_arm_print4x.stl) | 4 |
| Optional `1"` Bolt Spacer | [`stl/gimbal_mount_method_b/bolt_spacer_6mm.stl`](stl/gimbal_mount_method_b/bolt_spacer_6mm.stl) | 1 |

---

## Phase 2: Strip the CR-10 V1 Into the Slider Base

![Phase 2: Strip the CR-10 V1 and tune wheels](docs/images/phase2_cr10_strip.svg)

1. Remove the glass, heated bed, springs, and **save the 4 bed screws + 4 leveling knobs**.
2. Unplug the old CR-10 cables from the rear Y-motor and Y-limit switch.
3. Unbolt the tall vertical Z-tower (`4` large M5 bolts) and lift it off—keep the bottom base, central `2040` rail, belt, motor, and 6-wheel carriage plate intact.
4. Tune the **hex eccentric nuts** underneath the carriage plate with a `10 mm` wrench (1/8 turn at a time) until there is **zero wobble** while still gliding smoothly with one finger.
5. Verify your plate's corner hole-to-hole spacing is within **`195–250 mm`** (CR-10 is commonly ~`209 mm`).

---

## Phase 3 & 5: Salvage the Ender 3 Pro Electronics (Keep Only 5 Connections)

![Phase 3 & 5: Ender 3 Pro wiring map](docs/images/phase3_wiring.svg)

1. Unplug the yellow **XT60** connector, unbolt the silver **MeanWell 24V PSU** (confirm the red voltage switch is **`115V`** in North America, and leave the black AC cover sealed), and unbolt the **LCD screen**.
2. Open the upside-down **Ender 3 Pro mainboard box** (`1` screw on top + `3` screws underneath; tilt open gently and unplug the lid fan so it runs silent).
3. Unplug all unused motors (`X`, `Z`, `E`), unused switches (`X-STOP`, `Z-STOP`), and fans. Unscrew **all 6 wires** from the long 6-screw green terminal block (`BED` heater, `NOZZLE` heater, and loud always-on `HOTEND FAN`). **Do NOT touch the small 2-screw `POWER` block next to the blue fuse!**
4. **Keep ONLY these 5 connections on the Creality V4.2.2 board:**
   1. **`POWER`** (yellow `XT60` pigtail)
   2. **Rainbow LCD ribbon** (`EXP3`)
   3. **2× Thermistors (`TB` & `TH`)** — keep both intact glass beads plugged in (taped with Kapton tape and coiled inside the box) so Marlin reads room temperature and avoids `MINTEMP` without flashing firmware!
   4. **Yellow-tagged `Y` motor cable** → plugs into the CR-10 Y-axis motor
   5. **Yellow-tagged `Y-STOP` switch cable** → plugs into the CR-10 Y-axis limit switch

*(Broke a hotend thermistor bead? You can splice the Ender 3 white 2-pin plug onto a working CR-10 bed thermistor bead with zero soldering:)*

![Zero-Solder Thermistor Twist and Tape Guide](docs/images/thermistor_twist_and_tape.jpg)

---

## Phase 4: Assemble the Method B Zero-Drill Gimbal Mount

![Phase 4: Method B assembly stackup and top view](docs/images/phase4_assembly.svg)

1. **Flip all 4 arms upside-down** from how they printed so the **thick outer foot rests on the metal plate** and the beams float `7 mm` above the wheel bolts. Arrange them in an **X** over the 4 plate corner holes.
2. Push the 4 saved CR-10 `M4` bed screws up from underneath → through the arm slots → add an `M4` washer → thread the **4 big leveling knobs on top** (leave finger-loose for now).
3. Set the center hub on the 4 inner arm ends (**4 recessed counterbore holes facing UP**, hex pocket facing DOWN) and bolt together with **4× `M4 × 25 mm` bolts + `M4` nuts**.
4. Push the **`1/4"-20 × 3/4"` hex bolt** up into the bottom hex pocket (~`6.3 mm` of thread protrudes on top; add `bolt_spacer_6mm.stl` if using a `1"` bolt), then tighten all 4 corner knobs.

---

## Phase 6 & 7: Load SD Card Presets, Test Empty, and Film

![Phase 6 & 7: Safe first test and solo filmmaking](docs/images/phase6_7_test_and_filmmaking.jpg)

Copy all `.gcode` files from [`gcode/`](gcode/) onto your microSD card:

| File | Description |
| :--- | :--- |
| [`00_HOME.gcode`](gcode/00_HOME.gcode) | Safe Y-only home + unlocks software travel limits (`M211 S0`). |
| [`0_TEST.gcode`](gcode/0_TEST.gcode) | **Run first (no camera!)** — homes to switch, glides `100 mm`, returns. |
| [`0B_TRAVEL.gcode`](gcode/0B_TRAVEL.gcode) | **Run second (no camera!)** — steps out in `50 mm` increments to verify safe rail travel. |
| [`1_SLIDE.gcode`](gcode/1_SLIDE.gcode) | ~1-minute cinematic glide across `290 mm` (`5 mm/s`). |
| [`2_DRIFT.gcode`](gcode/2_DRIFT.gcode) | ~2.5-minute subtle talking-head drift (`2 mm/s`). |
| [`3_PINGPNG.gcode`](gcode/3_PINGPNG.gcode) | ~10-minute slow back-and-forth solo shooting loop. |
| [`4_REVEAL.gcode`](gcode/4_REVEAL.gcode) | ~15-second B-roll reveal (`20 mm/s`). |
| [`5_TIMELPS.gcode`](gcode/5_TIMELPS.gcode) | ~29-minute stepped shoot-move-shoot motion time-lapse (`0.5 mm` steps). |
| [`9_HOME.gcode`](gcode/9_HOME.gcode) | Re-homes gently and parks at `Y = 5 mm`. |

* **Never use "Auto Home"** on the LCD menu (X & Z switches are unplugged)—always run moves via **`Print from TF`**.
* **Live Speed Dial:** Turn the Ender 3 rotary knob while any preset is running to scale speed live (`50%` = half speed, `200%` = 2× speed).
* **Go Portable (Zero Soldering):** Swap the MeanWell PSU for a **20V USB-C PD Male → XT60 Female** trigger cable plugged into any **45W–100W USB-C PD power bank** (must support `20V` output).

---

## Phase 8: Compact Single-Rail & All-in-One Studio Console Upgrade

![Compact Slider and Option A All-in-One Studio Console](docs/images/compact_studio_console.jpg)

Shrink the rail footprint by **>50%** and enclose your **MeanWell PSU**, **Creality V4.2.2 mainboard**, and **Ender 3 LCD** into one tidy carry-with-one-hand studio console. All 5 parts fit on a **Bambu Lab A1 Mini (`180 × 180 mm`)** with **zero supports**:

| Part | File | Size | Qty |
| :--- | :--- | :--- | :---: |
| Compact Underside Rail Feet | [`slider_compact_foot_print2x.stl`](stl/compact_upgrade_and_console/slider_compact_foot_print2x.stl) | `174 × 34 × 32 mm` | 2 |
| Stacked PSU + Brain Cradles | [`console_psu_cradle_print2x.stl`](stl/compact_upgrade_and_console/console_psu_cradle_print2x.stl) | `131 × 76 × 32 mm` | 2 |
| Front Angled LCD Dock | [`console_lcd_dock_front.stl`](stl/compact_upgrade_and_console/console_lcd_dock_front.stl) | `131 × 104 × 38 mm` | 1 |
| Enclosed V4.2.2 Case (Base) | [`mainboard_case_base.stl`](stl/compact_upgrade_and_console/mainboard_case_base.stl) | `111 × 144 × 34 mm` | 1 |
| Enclosed V4.2.2 Case (Vented Lid) | [`mainboard_case_lid.stl`](stl/compact_upgrade_and_console/mainboard_case_lid.stl) | `111 × 144 × 6.5 mm` | 1 |

---

## License

MIT License — see [`LICENSE`](LICENSE).

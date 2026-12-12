# VarioBot mechanical review

![Enclosed stack with the programming plug envelope](views/assembled.png)

[Exploded view](views/exploded.png) · [Center section](views/section.png) · [Axle section](views/drive_section.png) · [BOM](BOM.md) · [Assembly](assembly.md)

Open a [native SolidCraft part](parts/) or regenerate from this directory with SolidCraft CLI 0.52.0. Edit the dimensions in `build.py` and `drive.py` before regenerating. Regeneration overwrites the part documents. `stack.py` links them into `parts/stack.sc` and exports `stack.step`. The assembly includes clearance gauges. Print only the individual 3MF files, not the stack.

```sh
python3 build.py
python3 stack.py
blender -b --factory-startup --python-exit-code 1 -P views.py -- --draft
```

## Interface for a new module

All dimensions in mm. Origin at the center of the floor underside, +X forward, +Y left, +Z up. Angles run counterclockwise from +X viewed from above. Use `layer_shell` and `Script.grid` in [build.py](build.py).

- OD 225, wall and floor 3. The next floor sits at Z = 3 + metal spacer length. The wall meets that plane. Do not add lips or projections across the seam.
- Four Ø3.4 through holes at radius 104, angles 0°, 75°, 180°, 285°. Keep Ø10 clear through the full layer for posts and thin-wall nut driver. Use M3 × 0.5, 5 mm across flats. The base starts with female/female posts. Each following tray has male/female posts with the male end down through its floor. The last plate screws down from above.
- Accessory holes Ø3.4 at (20i,20j), integer i,j, within R98. Omit sites within 5 of cutouts, dedicated features or their reserved space. Use ordinary M3 nuts. Reserve Ø10 × 4 below an occupied hole and check the mounted part above. A hole is not a guarantee of clearance. Recheck both adjacent modules for each added accessory. Keep the top 4 clear under usable grid sites or mark those sites unavailable.
- Two internal 32 × 18 openings centered at (0,±84). Keep their full height clear. Prefer +Y power and -Y data. Pass plugs individually, maximum test gauge 30 × 16, excluding latch and strain relief only if removable. Pair of 6 × 2 tie slots at |Y|=66 and 71 on each side. Leave the bottom tray closed under the routes. The roof ends both routes.

| Layer                              | Z range from belly | Hardware and exceptions                                                                    |
| ---------------------------------- | ------------------ | ------------------------------------------------------------------------------------------ |
| [Mobility](views/mobility.png)     | 0–33               | Wheels at X ±48, Y ±60. Keep the next floor free of protrusions over the wheels and wells. |
| [Controller](views/controller.png) | 33–76              | URC above centered IMU. No accessory hardware below the power plate over the XT60.         |
| [Power](views/power.png)           | 76–104             | Independent pitch. Change `POWER_PITCH` with the spacer length. No converter assumed.      |
| [LiDAR deck](views/lidar.png)      | 104–107            | A future compute tray goes immediately below this plate.                                   |
| [Roof](views/roof.png)             | 167–170            | Four 60 mm supports at (±70,±70).                                                          |

## Verification limits

The 143-body SolidCraft check found zero physical intersections and zero unchecked bodies. The printed parts are native solids. Purchased hardware, screws and plugs are simplified envelopes, not full vendor assemblies. The check does not simulate threads, harness flex, fastener preload or the installation path. The separate antenna check reports two conflicts. This is a review build, not a validated print release.

- The prior FreeCAD reference models gave 25 wide wheels with rollers extending beyond nominal R24. A full R25 sweep leaves 2 on the sides and 1.6 to the next floor. Do not fit nuts there. Nominal belly clearance is 24 − 6.4 = 17.6, or 14.6 below the base screw heads. Confirm roller runout, hex size, shaft flats and wheel retention on a single corner. The socket relief in the sweep is not proof of hub fit.
- [URC PCB](https://github.com/spikonado/URC/tree/main/pcb_design): KiCad STEP gave 110 × 90, bottom pins to −1.91 and modeled terminals to +15.4. Mount centers are 101 × 81. J2 USB-UART at Y +25.875 has an 18 × 12 window. The plug sits about 40 inside the outer surface, so test a straight slim plug through the window. J1 at −25.875 reserves 18 × 14 × 9 for a side-exit elbow. Both assumed overmolds enter the proposed 15 mm antenna margin. Moving the board cannot change connector-to-antenna spacing. Check cable drawings and RF performance with J1 connected; unplug J2 after programming. Do not assume a standard vertical XT60 clears. Only a 17 × 10 × 24 low-profile VIN envelope above the PCB was checked, with about 2.5 left above it. Confirm mated height and wire bend or increase controller pitch. Servo power is not populated in this layout.
- [SparkFun Eagle layout](https://github.com/sparkfun/SparkFun_VR_IMU_Breakout_BNO086_QWIIC/tree/main/Hardware): U2 is at (15.24,12.7) on the 30.48 × 25.4 board. Adapter holes at (±12.7,10.16) center U2, not the mounting row. The Qwiic gauge ends 3.2 below the URC underside before pins. Check the actual solder tails and strain relief. Underside access would require detaching the drive and cutting the center web. Keep the rigid two-bolt adapter above the floor.
- Flat pack gauge 74 × 65 × 19 plus 2 strap leaves 4 overhead. Verify shrink wrap, leads, pack restraint against sideways slip, switch bushing and converter separately. The latter has no assigned footprint. No charging or power distribution electronics are defined here.
- The A1 reference rotor is centered at XY zero with the motor rearward. The modeled optical assembly lies approximately 39–54 above the deck, with the rotor top at 55 and roof underside at 60. At R99, Ø5.8 support envelopes mask 2 asin(2.9/99) ≈ 3.36° each around 45°, 135°, 225° and 315°. Total ≈13.4°. Heads are outside that height band. Measure the actual beam and reflections before applying masks. Keep roof accessories out of the gap.
- All eight bodies built closed with print faces. A 225 disc leaves 15.5 per side on the A1's 256 bed before brim and exclusions. Check the sliced toolpath and print a hole coupon first. Adjacent grid holes leave 16.6 webs. That is not a stiffness rating. Load-test the 3 mm plates with the intended payload and verify rotor clearance under deflection. Grid and passage holes permit some airflow but no cooling capacity is established. Measure temperatures closed under sustained load before deciding on vents.

Wheel reference by [Seth Schaffer](https://grabcad.com/library/df-robot-48mm-mecanum-wheel-left-1). Earlier clamps were inspired by [makerspet](https://github.com/makerspet/store/tree/main/N20-CLAMPS/v1.0.0).

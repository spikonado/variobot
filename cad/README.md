# VarioBot mechanical review

![Enclosed stack](views/assembled.png)

[Exploded view](views/exploded.png) · [Center section](views/section.png) · [Axle section](views/drive_section.png) · [Clamp section](views/clamp.png) · [BOM](../assembly/BOM.md) · [Assembly](../assembly/instructions.md)

Open a [native SolidCraft part](parts/) or regenerate from this directory with FreeCADCmd 1.1 and SolidCraft CLI 0.52.0. Edit dimensions in `build.py` and `drive.py` before regenerating. Regeneration overwrites the part documents. Print only the individual 3MF files. Build the print parts and check `parts/gauges.sc` without downloading hardware:

```sh
FreeCADCmd clamps.py
python3 build.py
python3 stack.py
```

### Detailed assembly

Use FreeCADCmd 1.1, KiCad CLI 10 with the 3D model library, and Blender 5.2. Fetch the two board sources once. Set `KICAD10_3DMODEL_DIR` to the directory containing the `.3dshapes` folders.

```sh
git clone https://github.com/spikonado/URC.git parts/URC
git -C parts/URC checkout --detach fc77b6009dca4c2acfc63a5f326771dcacc88582
curl -fsSL https://raw.githubusercontent.com/sparkfun/SparkFun_VR_IMU_Breakout_BNO086_QWIIC/fc8ed693a5193c8faec3098f29d206dea171958e/Hardware/SparkFun_VR_IMU_Breakout_BNO086_QWIIC.brd -o parts/imu.brd
```

After the gauge build, run:

```sh
pcb=parts/URC/pcb_design/URC.kicad_pcb
kicad-cli pcb export step -f --subst-models --no-dnp --include-pads -o parts/URC.step "$pcb"
kicad-cli pcb export glb -f --subst-models --no-dnp --include-pads --include-silkscreen --include-soldermask -o parts/URC.glb "$pcb"
FreeCADCmd imu.py
FreeCADCmd hardware.py
FreeCADCmd insert.py
FreeCADCmd fasteners.py
FreeCADCmd exchange.py
python3 stack.py --hardware
blender -b --factory-startup --python-exit-code 1 -P views.py -- --draft
blender -b --factory-startup --python-exit-code 1 -P sim.py
```

`sim.py` writes the Gazebo meshes and `dimensions.sdf.xacro` in [variobot_description](../variobot_description/). Rerun it after changing any dimension. After changing the wheels, also set `wheels_radius` to `WHEEL_D / 2000` and `sum_of_robot_center_projection_on_X_Y_axis` to `(WHEEL_X + WHEEL_Y) / 1000` in the mecanum `controllers_config.yaml`.

`parts/stack.sc` links the native printed designs and embeds hardware meshes. `parts/stack.step` combines the original boundary representations with the exported structure. Both are generated locally. The wheels, N20 gearmotors with encoders, and A1 with feet come from the [FreeCAD documents](freecad/README.md). Some A1 surfaces are open shells. Colors are illustrative. The URC uses its populated KiCad layout. The LD39200PU33R STEP was unavailable and the GLB exporter skipped empty XT60 nodes. Do not infer connector clearance from the render. The [IMU close-up](views/imu.png) shows the SparkFun outline, drills and placements with KiCad package models, assumed 1.6 mm board thickness and no copper or silkscreen.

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
| [Power](views/power.png)           | 76–104             | Independent pitch. Change `POWER_PITCH` with the spacer length.                            |
| [LiDAR deck](views/lidar.png)      | 104–107            | A future compute tray goes immediately below this plate.                                   |
| [Roof](views/roof.png)             | 167–170            | Four 60 mm supports at (±70,±70).                                                          |

## Verification limits

The separate SolidCraft gauge check tests the tray interfaces, screw clearances, wheel sweeps and routing space. It does not check every imported component, thread phase, harness flex, preload or installation path. Battery and straps are simplified. The antenna check reports two conflicts. This is a review build, not a validated print release.

`clamps.py` extracts both handed clamps from `N20_Motor_Parts.FCStd`. The native parts add M3 × 0.5 threads to the three blind pilots and a 0.04 mm relief at a self-touching window edge for manifold printing. Each M3 × 6 screw engages 4.6 mm through the 1.4 mm seat. The imported gearbox plate overlaps the clamp locally by about 1.94 mm³ in a sample corner. Check one physical corner before printing the set. The coupling retains the FreeCAD Ø10.14 × 12 hub, Ø3.3 shaft bore and 13 mm hex with a modeled M3 cross tap 5 mm from the end.

`fasteners.py` uses SolidCraft catalog screws and nuts with modeled threads. The 5 AF hex posts have 8 mm M3 tapped ends or studs. The [A1 drawing](https://bucket-download.slamtec.com/6a291c04113be656a8bd5900174665227d59794d/RPLIDAR%20A1M8%20kit_en.pdf) specifies M2.5 × 6 deep. The 8 mm screws engage 5 mm through the deck. `insert.py` models a nominal knurled insert, not a specific supplier SKU. The insert and nut threads take the screws. Leave their receiving pockets and the tray, board and grid clearance holes unthreaded.

- The prior FreeCAD reference models gave 25 wide wheels with rollers extending beyond nominal R24. A full R25 sweep leaves 2 on the sides and 1.6 to the next floor. Do not fit nuts there. Nominal belly clearance is 24 − 6.4 = 17.6, or 14.6 below the base screw heads. Confirm roller runout, hex size, shaft flats and wheel retention on a single corner. The socket relief in the sweep is not proof of hub fit.
- [URC PCB](https://github.com/spikonado/URC/tree/main/pcb_design): KiCad STEP gave 110 × 90, bottom pins to −1.91 and modeled terminals to +15.4. Mount centers are 101 × 81. J2 USB-UART at Y +25.875 has an 18 × 12 window. The plug sits about 40 inside the outer surface, so test a straight slim plug through the window. J1 at −25.875 reserves 18 × 14 × 9 for a side-exit elbow. Both assumed overmolds enter the proposed 15 mm antenna margin. Moving the board cannot change connector-to-antenna spacing. Check cable drawings and RF performance with J1 connected; unplug J2 after programming. Do not assume a standard vertical XT60 clears. Only a 17 × 10 × 24 low-profile VIN envelope above the PCB was checked, with about 2.5 left above it. Confirm mated height and wire bend or increase controller pitch. Servo power is not populated in this layout.
- [SparkFun Eagle layout](https://github.com/sparkfun/SparkFun_VR_IMU_Breakout_BNO086_QWIIC/tree/main/Hardware): U2 is at (15.24,12.7) on the 30.48 × 25.4 board. Adapter holes at (±12.7,10.16) center U2, not the mounting row. The Qwiic gauge ends 3.2 below the URC underside before pins. Check the actual solder tails and strain relief. Underside access would require detaching the drive and cutting the center web. Keep the rigid two-bolt adapter above the floor.
- Flat pack gauge 74 × 65 × 19 plus 2 strap leaves 4 overhead. Verify shrink wrap, leads, pack restraint against sideways slip and switch bushing.
- The A1 reference rotor is centered at XY zero with the motor rearward. The modeled optical assembly lies approximately 39–54 above the deck, with the rotor top at 55 and roof underside at 60. At R99, Ø5.8 support envelopes mask 2 asin(2.9/99) ≈ 3.36° each around 45°, 135°, 225° and 315°. Total ≈13.4°. Heads are outside that height band. Measure the actual beam and reflections before applying masks. Keep roof accessories out of the gap.
- All nine bodies built closed with print faces. A 225 disc leaves 15.5 per side on the A1's 256 bed before brim and exclusions. Check the sliced toolpath and print a hole coupon first. Adjacent grid holes leave 16.6 webs. That is not a stiffness rating. Load-test the 3 mm plates with the intended payload and verify rotor clearance under deflection. Grid and passage holes permit some airflow but no cooling capacity is established. Measure temperatures closed under sustained load before deciding on vents.

Wheel reference by [Seth Schaffer](https://grabcad.com/library/df-robot-48mm-mecanum-wheel-left-1). Earlier clamps were inspired by [makerspet](https://github.com/makerspet/store/tree/main/N20-CLAMPS/v1.0.0).

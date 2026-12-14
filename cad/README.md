# CAD

![Assembled stack](views/assembled.png)

[Exploded](views/exploded.png) · [Center section](views/section.png) · [Axle section](views/drive_section.png) · [Clamp section](views/clamp.png) · [BOM](../assembly/BOM.md) · [Assembly](../assembly/instructions.md)

The printed parts are SolidCraft documents in [`parts`](parts/). Edit dimensions in `build.py` and `drive.py`, then regenerate from this directory with SolidCraft CLI 0.52.0:

```sh
python3 build.py
python3 stack.py
```

`stack.py` assembles the layers and fails if any parts overlap.

## Renders and simulation meshes

These also need KiCad CLI 10 with its 3D model library and Blender 5.2. Fetch the URC board once:

```sh
git clone https://github.com/spikonado/URC.git parts/URC
git -C parts/URC checkout --detach fc77b6009dca4c2acfc63a5f326771dcacc88582
```

Then run:

```sh
pcb=parts/URC/pcb_design/URC.kicad_pcb
kicad-cli pcb export step -f --subst-models --no-dnp --include-pads -o parts/URC.step "$pcb"
kicad-cli pcb export glb -f --subst-models --no-dnp --include-pads --include-silkscreen --include-soldermask -o parts/URC.glb "$pcb"
python3 hardware.py
python3 stack.py --hardware
blender -b --factory-startup --python-exit-code 1 -P views.py
blender -b --factory-startup --python-exit-code 1 -P sim.py
```

`hardware.py` places the purchased parts from [`models`](models/README.md) and SolidCraft catalog screws, and checks the motors and wheel hubs against the printed drivetrain. Importing the LiDAR alone takes about 4 minutes.

`sim.py` writes the meshes and `cad.sdf.xacro` in [`variobot_description`](../variobot_description/). The layer masses come from the printed shells at 1000 kg/m³ until the robot is weighed. If you change the wheels, also update `wheels_radius` and `sum_of_robot_center_projection_on_X_Y_axis` in the mecanum `controllers_config.yaml`.

## Adding a module

Dimensions are in mm. The origin is the center of the floor underside, with +X forward, +Y left and +Z up. Build the shell with `layer_shell` and `Script.grid` in [`build.py`](build.py).

- The outer diameter is 225, with 3 mm walls and floor. The next floor sits at Z = 3 + spacer length.
- Four Ø3.4 post holes sit at radius 104, at 0°, 75°, 180° and 285°. Keep Ø10 clear around them for the M3 hex posts, 5 mm across flats.
- Accessory holes are Ø3.4 on a 20 mm grid within R98.
- Cables pass through two 32 × 18 openings at (0, ±84). Power goes on +Y and data on -Y.

| Layer                              | Z from belly | Notes                                       |
| ---------------------------------- | ------------ | ------------------------------------------- |
| [Mobility](views/mobility.png)     | 0–33         | Wheels at X ±48, Y ±60                      |
| [Controller](views/controller.png) | 33–76        | URC above the IMU                           |
| [Power](views/power.png)           | 76–104       | Change `POWER_PITCH` with the spacer length |
| [LiDAR deck](views/lidar.png)      | 104–107      |                                             |
| [Roof](views/roof.png)             | 167–170      | Four 60 mm posts at (±70, ±70)              |

See [`models`](models/README.md) for model credits.

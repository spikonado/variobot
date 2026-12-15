# Purchased part models

`hardware.py` places these in the renders and simulation meshes.

- [DF Robot 48 mm mecanum wheel](./df_robot_48mm_mecanum_wheel_left.step): [model](https://grabcad.com/library/df-robot-48mm-mecanum-wheel-left-1) by [Seth Schaffer](https://grabcad.com/seth.schaffer-1) on GrabCAD. The right wheel is its mirror.
- [N20 gearmotor with encoder](./n20_gearmotor_encoder.step): [model](https://grabcad.com/library/n20-mini-micro-metal-gear-motor-with-encoder-1) by Steve Hentschke on GrabCAD.
- [RPLIDAR A1M8](./rplidar_a1m8.stl): the core STL from [Slamtec](https://www.slamtec.com/en/support), decimated to 5% in Blender and moved so the rotor axis is the Z axis and the feet seat at Z = 0. SolidCraft breaks the base housing when it reads Slamtec's IGES.
- [Lighted toggle switch with safety cover](./toggle_switch_led_cover.step): [model](https://grabcad.com/library/toggle-switch-led-1) by Vin.X.Mod on GrabCAD, in its closed and off state. It matches the generic 12 V 20 A switch in the BOM, and `hardware.py` moves its inner nut to suit the 3 mm wall.

The N20 clamps are inspired by [makerspet's models](https://github.com/makerspet/store/tree/main/N20-CLAMPS/v1.0.0).

# Assembly

1. Print the STL files from [`stl`](stl/), each laid on a flat face. They are stored in Git LFS, so download them from GitHub or clone with Git LFS installed.
2. Assemble one wheel corner first. Fit the left clamp where X and Y have the same sign and the right clamp elsewhere, with the two-hole end facing the wheel. Screw each clamp down from below with three M3 × 6 screws. Push the coupling onto the motor shaft and lock it with the M3 × 3 grub screw on the shaft flat. Put the wheel on with its socket facing inward, matching roller hands on opposite diagonals. Repeat for the other corners.
3. Screw four 30 mm female/female spacers to the base from below. Route the motor leads toward the cable openings, clear of the rollers.
4. Melt the four heat-set inserts into the controller tray bosses. Bolt the IMU to its adapter and the adapter to the tray at X ±20. Plug in the Qwiic cable, then screw the URC down.
5. Screw the 40 mm posts through the controller tray into the base spacers. Connect the motor and encoder leads as the [wiring diagram](wiring.wiring.json) shows.
6. Thread both straps through the power tray, then screw the 30 mm male/female posts through it, leaving 30 mm clear above the tray floor. Strap the 12 V supply flat. Bend the toggle switch's side GND tab back alongside the other two terminals, since the curved wall leaves no room for a connector on it straight. Run the inner nut to the base of the thread, push the switch out through the hole in the rear-left flat with the cover hinge toward the rear, and tighten the lock washer and outer nut over the cover plate, clamping the wall between the two nuts. Route power through +Y and data through -Y.
7. Build the LiDAR cable from 1.25 mm plugs to single Dupont sockets, one per J14 pin.
8. Screw the A1's mounting spacers and the four 60 mm roof posts to the deck from below. Screw the deck down onto the posts, then the roof onto the 60 mm posts. Connect the LiDAR as the wiring diagram shows.

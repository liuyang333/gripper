# IRB 1300 Rack-and-Pinion Gripper

![The printed gripper on the ABB IRB 1300 wrist: black base plate with two stainless miniature rails, a herringbone pinion between two racks, and two fingers with grey foam pads](docs/images/gripper.jpg)

Open design files and control code for a 3D-printed parallel gripper for the ABB IRB 1300. A Feetech SM40BL servo drives a herringbone pinion (normal module 2, 16 teeth, helix 25°) that moves two opposed racks on MR9M miniature linear rails, so the two fingers move the same distance in opposite directions. The structure is printed in PETG and the pads in TPU. The adapter to the robot has a deliberate Ø13 mm fuse neck, so a crash breaks the printed adapter instead of loading the robot wrist.

The repository carries the path from model to motion: the Fusion 360 and STEP model, print notes, bill of materials, assembly guide, and a Python package that runs the gripper servo as an OPC UA server.

## Where to start

1. Read [docs/BOM.md](docs/BOM.md) and source the parts.
2. Export and print the parts using the notes in [cad/README.md](cad/README.md).
3. Build the gripper with [docs/ASSEMBLY_GUIDE.md](docs/ASSEMBLY_GUIDE.md).
4. Install and run the control software with [control/README.md](control/README.md). The servo driver in `control/` is currently written for a Dynamixel XM430; an SM40BL driver with the same interface is still needed.

The parts of the gripper, as seen in the views below: adapter to the robot flange, servo housing, base plate, two rails with one block each, pinion and horn adapter, two racks, two fingers, two pads.

![CAD model seen from the robot side: adapter disc on top of the servo housing, base plate with hexagonal windows, fingers below the plate](docs/images/gripper-model.png)

![CAD model seen from the side: servo housing above the base plate, rails along the plate edges, both fingers with pads below](docs/images/gripper-model-side.png)

## Contents and licences

This repository is not released under a single licence. Each folder carries its own, and `LICENSE.md` gives the full table.

| Folder | Contents | Licence |
|---|---|---|
| `cad/` | Fusion 360 model, STEP model, print plate view | CERN-OHL-P-2.0 |
| `control/` | `gripper-control` Python package: OPC UA server, servo driver, client and command line | MIT |
| `docs/` | Bill of materials, assembly guide, photographs and model views | CERN-OHL-P-2.0 |

## Safety

The gripper is moved by an industrial robot and closes with servo force. Keep hands out of the jaw while the servo is powered, and test new motions at low speed with the robot's stop within reach. The fuse neck has not been load-tested; do not rely on it to protect the robot until its break torque is measured. The files are provided as is, with no warranty (see the licences).

## Citation

A formal citation will be added when the associated work is published.

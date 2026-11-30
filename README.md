# IRB 1300 Rack-and-Pinion Gripper

![The printed gripper on the ABB IRB 1300 wrist: black base plate with two stainless miniature rails, a herringbone pinion between two racks, and two fingers with grey foam pads](docs/images/gripper.jpg)

Open design files and control code for a 3D-printed parallel gripper for the ABB IRB 1300. A servo drives a herringbone pinion, which moves two opposed racks on miniature linear rails. Each rack carries one finger, so the fingers move the same distance in opposite directions. The adapter to the robot has a deliberate Ø13 mm fuse neck, so a crash breaks the printed adapter instead of loading the robot wrist.

The repository carries the whole path from model to motion: the parametric Fusion 360 scripts that generate and check the model, STEP and STL files, the print set, bought parts, assembly order, and the Python code that controls the gripper over OPC UA.

## Where to start

1. Read [Bought parts and fasteners](#bought-parts-and-fasteners) and source the parts.
2. Print the parts in [Print set](#print-set).
3. Build the gripper with [Assembly](#assembly).
4. Run the gripper with [Control software](#control-software).
5. To change the design, see [Regenerating the model](#regenerating-the-model).

![CAD model seen from the robot side: adapter disc on top of the servo housing, base plate with hexagonal windows, fingers below the plate](docs/images/gripper-model.png)

![CAD model seen from the side: servo housing above the base plate, rails along the plate edges, both fingers with pads below](docs/images/gripper-model-side.png)

## Specifications

| | |
|---|---|
| Robot interface | IRB 1300 tool flange, 4 × M6 on PCD 40 |
| Actuator | Feetech SM40BL servo, FE-URT-1 driver board |
| Gear set | Herringbone, normal module 2, 16 teeth, helix 25°, pitch radius 17.654 mm |
| Guidance | 2 × MR9M miniature linear rails, 180 mm, one block each |
| Stroke per finger | −31.55 to +25 mm |
| Pad gap | 113.1 mm open, 0 mm closed (derived) |
| Material | PETG; pads TPU, foam or rubber |
| Revision | r7, 2026-11-30 |

![View into the drive side: pinion centred between the two racks, rails along the top and bottom edges of the plate, a pad on each finger](docs/images/gripper-drive.jpg)

## Contents and licences

This repository is not released under a single licence. Each folder carries its own, and [LICENSE.md](LICENSE.md) gives the full table.

| Folder | Contents | Licence |
|---|---|---|
| `cad/` | STEP model, STL print files, print plate view | CERN-OHL-P-2.0 |
| `scripts/` | Fusion 360 API scripts: `GrBuild7.py` (build), `GrCheck7.py` (checks), `gr_gear.py` (gear and rack profiles), `GrRun7.py` (runner) | MIT |
| `control/` | `gripper-control` Python package: OPC UA server, servo driver, client and command line | MIT |
| `docs/images/` | Photographs and model views used in this README | CERN-OHL-P-2.0 |

Colours in the model mark function: lime = body (plate, housing), black = fingers, white = drive (pinion, horn adapter, racks), orange = pads, red = sacrificial adapter. Bodies named `REF …` are stand-ins for bought parts and are not printed.

## Changes in r7 (DFMA)

- **Cap fits one way only.** Cap screws are at (−16, ±28) and (36, ±24). In r6 the cap could be fitted rotated 180°, which put the robot axis 20 mm off the pinion.
- **Housing fits the plate one way only.** Foot screws are at (−27, ±8) and (47, ±12).
- **Board clear of the roof nuts.** Roof nut slots raised to Z 49.8–53.2 and the FE-URT-1 pocket top lowered to Z 49.5. In r6 the board overlapped the +Y roof nut slots by 0.1 mm (derived).
- **Bench assembly.** The whole gripper is built on the bench and lifted onto the adapter as the last step. The only work at the robot is 8 screws.

## Print set

Plate, housing and adapter must be reprinted for r7. The other parts are unchanged from r5/r6.

| File | Qty | Material | Orientation |
|---|---|---|---|
| `GR7_Base_plate_PETG_x1` | 1 | PETG | Top face down, no supports |
| `GR7_Housing_PETG_x1` | 1 | PETG | Roof down, no supports |
| `GR7_Adapter_IRB1300_M6_fuse_PETG_x1` | 1 | PETG | Cap down, no supports |
| `GR7_Pinion_PETG_x1` | 1 | PETG | Gear down |
| `GR7_Horn_adapter_PETG_x1` | 1 | PETG | Key socket down |
| `GR7_Rack_PETG_x2` | 2 | PETG | As exported |
| `GR7_Finger_PETG_x2` | 2 | PETG | Grip face (pad pocket) down |
| `GR7_Pad_TPU_x2` | 2 | TPU | Grip face down, or rubber cut to the same outline |

![The print set laid out on the slicer plate](cad/print-plate.png)

## Bought parts and fasteners

No heat-set inserts are used.

| Item | Qty | Use |
|---|---|---|
| Feetech SM40BL servo, with horn and M2.5 × 8 screws | 1 | Drive |
| FE-URT-1 board | 1 | Servo interface, taped to the housing +Y face |
| MR9M rail, 180 mm, with one block | 2 | Finger guidance |
| M6 × 12 countersunk | 4 | Adapter to robot flange |
| M4 × 20 button head + M4 hex nut | 8 + 8 | Cap to roof (4), plinth to plate (4) |
| M3 × 6 button head | 18 | Rails to plate (10, with 10 M3 nuts), blocks to fingers (8) |
| M3 × 20 button head | 8 | Racks to fingers (4, with 4 M3 nuts), pinion and horn adapter to horn (4) |
| M2.5 × 8 (servo kit) | 6 | Servo to housing webs |
| Double-sided tape, glue | — | FE-URT-1 board; pads |

## Assembly

Driver access and insertion paths for these steps are checked in the model.

![Side view on the robot: the printed adapter behind the base plate, a rail and a finger carriage with its four screws](docs/images/gripper-side.jpg)

### On the bench

1. Push the servo into the housing from the open bottom. Fit 6 × M2.5 × 8 through the wall holes.
2. Drop M4 nuts into the 4 hex pockets in the plinth slopes. Fit the plate to the housing (one way only) and fit 4 × M4 × 20 up from under the plate.
3. Slide each block from its shipping rail onto the MR9M rail first. A block loses its balls if it runs off a rail end. Lay each rail, with its block, between the plate end stops. Put M3 nuts into the plate edge slots and fit 5 × M3 × 6 up through each rail.
4. Fit the horn adapter onto the horn through the plate opening, then the pinion. Fit 4 × M3 × 20 up through the pinion counterbores.
5. Fix each finger to its block with 4 × M3 × 6.
6. Put a nut in each rack slot. Set the fingers equidistant, mesh the racks with the pinion and fit 2 × M3 × 20 per rack. The finger slot gives ±1 mm to set backlash.
7. Route the servo lead through the wall window to the FE-URT-1. Tape the board into the +Y pocket.
8. Fit the pads into the finger pockets. The lip wraps the finger tip.
9. Slide 4 M4 nuts into the roof slots from the long walls. They sit on the slot floor.

### At the robot

10. Fix the adapter to the robot flange with 4 × M6 × 12 countersunk, driven from below up through the Ø12 tunnels in the cap.
11. Lift the gripper under the cap (one way only). Keep it roof-up so the roof nuts stay in their slots. Fit 4 × M4 × 20 down through the cap corners from above.

## Control software

`control/` is a Python package that exposes the gripper servo as an OPC UA server and provides a client and command line.

> **Current limitation:** the servo driver in `control/` is written for a Dynamixel XM430 (Protocol 2.0, Dynamixel SDK). It does not yet drive the Feetech SM40BL fitted to this gripper. An SM40BL driver with the same interface is needed; the server, client and node tree do not change.

```
gripper-cli / your program (gripper_control.client)
   │  OPC UA   opc.tcp://<host>:4841   ns: http://mygripper.robotics.local
   ▼
gripper-server (gripper_control.server)
   │  serial (USB-UART)
   ▼
servo
```

```bash
cd control
pip install -e ".[server]"      # on the computer connected to the servo
gripper-ports                   # list serial ports
gripper-gen-cert                # server certificate, once
gripper-server

gripper-cli monitor
gripper-cli grip --action open
gripper-cli grip --action close --closed-position 5900
```

Configuration, the OPC UA node table, the MySQL table and the tests are described in [control/README.md](control/README.md).

## Regenerating the model

The scripts in `scripts/` run inside Autodesk Fusion (desktop). They do not run from a terminal.

1. Fusion → **Utilities → Scripts and Add-Ins** (Shift + S) → create a Python script named `GrRun7`.
2. Copy the four files in `scripts/` into that script folder. Keep the `.manifest` file.
3. Select `GrRun7` and click **Run**.

The runner writes `gripper_r7.f3d`, `gripper_r7_report.txt` and one STL per printable body to `stl_r7/`. Check the `FAILURES:` line and any `FAIL` lines in the report before using the output.

## Verification status

**Checked in Fusion (2026-11-30)**

- 106 sketches fully constrained; every part is one solid; STLs watertight.
- Stroke −31.55 to +25 mm in 7 poses: no overlap between moving and static parts, between the two sides, or between the pinion and the racks.
- 53 assembly-access probes clear, including roof nut slide-in with the board fitted.
- Both screw patterns fail to match when rotated 180°.
- Rail block clear of the end stop at full open, in contact 0.4 mm further.
- Rail corners sit over plate material.

**Known issues**

- Four faces of 0.75 mm² on the adapter: a 0.02 mm land left by the M6 countersink setting.
- `GrCheck7.vol_int()` returns 0 when a Boolean operation fails, so a failed Boolean is reported as clear.
- The motion sweep does not include the horn adapter, and does not check the pinion against static bodies.

**Not checked**

- Printed fits.
- Finger strength.
- M6 and horn thread depths.
- Fuse-neck break torque.
- Robot wrist clearance over the −X cap screws.
- Roof nuts staying in their slots while the gripper is lifted.

## Safety

The gripper is moved by an industrial robot and closes with servo force. Keep hands out of the jaw while the servo is powered, and test new motions at low speed with the robot's stop within reach. The fuse neck has not been load-tested; do not rely on it to protect the robot until its break torque is measured. The files are provided as is, with no warranty (see the licences).

Third-party parts (ABB IRB 1300, Feetech SM40BL, FE-URT-1, MR9M rails, fasteners) remain the property of their manufacturers.

## Citation

A formal citation will be added when the associated work is published.

# CAD

Hardware design files for the gripper. Everything in this folder is released under the CERN Open Hardware Licence Version 2, Permissive (`LICENSE` in this folder; notice in `NOTICE.md`).

## Files

| File | Contents |
|---|---|
| `IRB1300_Gripper_r7.f3d` | Fusion 360 design, revision r7, with parameters and timeline |
| `IRB1300_Gripper_r7.step` | STEP model of the same design, for other CAD systems |
| `print-plate.png` | Slicer view of the print set |

Each part is a named body in the model. Export the printable bodies one by one (STL or 3MF) and lay each part on the face given in the table below. Bodies named `REF …` are stand-ins for bought parts (servo, horn, rails, blocks, board) and are not printed.

Colours in the model mark function: lime = body (plate, housing), black = fingers, white = drive (pinion, horn adapter, racks), orange = pads, red = sacrificial adapter.

## Main data

| | |
|---|---|
| Robot interface | IRB 1300 tool flange, 4 × M6 on PCD 40 |
| Actuator | Feetech SM40BL servo, FE-URT-1 driver board |
| Gear set | Herringbone, normal module 2, 16 teeth, helix 25°, pitch radius 17.654 mm |
| Guidance | 2 × MR9M miniature linear rails, 180 mm, one block each |
| Stroke per finger | −31.55 to +25 mm |
| Pad gap | 113.1 mm open, 0 mm closed (derived) |

## Printed parts

| Part | Qty | Material | Face on the plate |
|---|---|---|---|
| Base plate | 1 | PETG | Top face down, no supports |
| Housing | 1 | PETG | Roof down, no supports |
| Adapter (IRB 1300, M6, fuse neck) | 1 | PETG | Cap down, no supports |
| Pinion | 1 | PETG | Gear down |
| Horn adapter | 1 | PETG | Key socket down |
| Rack | 2 | PETG | As modelled |
| Finger | 2 | PETG | Grip face (pad pocket) down |
| Pad | 2 | TPU | Grip face down, or rubber cut to the same outline |

For r7, the plate, housing and adapter must be reprinted. The other parts are unchanged from r5 and r6.

![The print set laid out on the slicer plate](print-plate.png)

## Revision r7

r7 builds on r6 with design-for-assembly changes:

- **Cap fits the housing one way only.** Cap screws are at (−16, ±28) and (36, ±24). In r6 the cap could be fitted rotated 180°, which put the robot axis 20 mm off the pinion.
- **Housing fits the plate one way only.** Foot screws are at (−27, ±8) and (47, ±12).
- **Board clear of the roof nuts.** The roof nut slots are raised to Z 49.8–53.2 and the FE-URT-1 pocket top is lowered to Z 49.5. In r6 the board overlapped the +Y roof nut slots by 0.1 mm (derived).
- **Bench assembly.** The whole gripper is built on the bench and lifted onto the adapter as the last step. The only work at the robot is 8 screws.

## Design checks

Checked in Fusion (2026-11-30):

- 106 sketches fully constrained; every part is one solid.
- Stroke −31.55 to +25 mm in 7 poses: no overlap between moving and static parts, between the two sides, or between the pinion and the racks.
- 53 assembly-access probes clear, including roof nut slide-in with the board fitted.
- Both screw patterns fail to match when rotated 180°.
- Rail block clear of the end stop at full open, in contact 0.4 mm further.
- Rail corners sit over plate material.

Known: four faces of 0.75 mm² on the adapter are a 0.02 mm land left by the M6 countersink setting.

Not checked: printed fits, finger strength, M6 and horn thread depths, fuse-neck break torque, robot wrist clearance over the −X cap screws, and roof nuts staying in their slots while the gripper is lifted.

Bought parts are listed in [docs/BOM.md](../docs/BOM.md).

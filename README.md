# RB 1300 gripper r7
IRB 1300 gripper r7 - print set and assembly order
Fusion design: "IRB1300 Gripper r7" (Admin Project), GrBuild7.py, 2026-11-30.
r7 = r6 + DFMA changes. STLs oriented for printing. Colours in the model mark function:
  lime = body (plate, housing), black = fingers, white = drive (pinion, horn adapter, racks),
  orange = pads (TPU or rubber), red = sacrificial adapter.

DFMA CHANGES FROM r6
  - Cap screws (-16, +-28) and (36, +-24): the cap fits the housing one way only.
    In r6 the cap could go on rotated 180 deg, putting the robot axis 20 mm off the pinion.
  - Foot screws (-27, +-8) and (47, +-12): the housing fits the plate one way only.
  - Roof nut slots raised to Z 49.8..53.2 and the FE-URT-1 pocket top lowered to 49.5,
    so the board can no longer block the +Y roof nuts (r6: 0.1 mm overlap, derived).
  - Assembly order: the whole gripper is built on the bench and lifted onto the
    adapter as the last step. No overhead work at the robot except 8 screws.

PARTS (reprint plate, housing and adapter; the rest is unchanged from r5/r6)
  GR7_Base_plate_PETG_x1               top face down, no supports
  GR7_Housing_PETG_x1                  roof down, no supports
  GR7_Adapter_IRB1300_M6_fuse_PETG_x1  cap down, no supports
  GR7_Pinion_PETG_x1                   gear down
  GR7_Horn_adapter_PETG_x1             key socket down
  GR7_Rack_PETG_x2                     as exported
  GR7_Finger_PETG_x2                   grip face (pad pocket) down
  GR7_Pad_TPU_x2                       grip face down (or rubber cut to the same outline)

FASTENERS - unchanged, no heat-set inserts
  M6 x 12 countersunk      x4   adapter to robot flange
  M4 x 20 button head      x8   + M4 hex nut x8   (cap to roof x4, plinth to plate x4)
  M3 x 6 button head       x18  rails to plate x10 (+ M3 nut x10), blocks to fingers x8
  M3 x 20 button head      x8   racks to fingers x4 (+ M3 nut x4), pinion + horn adapter to horn x4
  M2.5 x 8 (servo kit)     x6   servo to housing webs
  Double-sided tape            FE-URT-1 on the housing +Y face; glue or tape for the pads

ASSEMBLY ORDER (driver and insertion paths checked in the model)
 On the bench
  1  Servo into the housing from the open bottom; 6 x M2.5 x 8 through the wall holes.
  2  M4 nuts into the 4 hex pockets in the plinth slopes. Plate onto the housing
     (one way only), 4 x M4 x 20 up from under the plate.
  3  Rails: slide each block from its shipping rail onto the MR9M rail first
     (blocks lose balls if run off a rail end). Lay the rail with its block between
     the plate end stops, M3 nuts into the plate edge slots, 5 x M3 x 6 up through the rail.
  4  Horn adapter onto the horn through the plate opening, then the pinion;
     4 x M3 x 20 up through the pinion counterbores.
  5  Fingers to blocks: 4 x M3 x 6 each.
  6  Racks to fingers: nut in each rack slot, fingers equidistant, mesh, 2 x M3 x 20 each
     (finger slot gives +-1 mm to set backlash).
  7  Servo lead through the wall window to the FE-URT-1; tape the board into the +Y pocket.
  8  Pads into the finger pockets; the lip wraps the tip.
  9  4 M4 nuts into the roof slots from the long walls (they sit on the slot floor).
 At the robot
 10  Adapter to robot: 4 x M6 x 12 countersunk, driven from below up through the
     Ø12 tunnels in the cap.
 11  Lift the gripper under the cap (one way only), 4 x M4 x 20 down through the cap
     corners from above. The -X corner screws sit under the robot wrist (clearance not checked).

CHECKED IN FUSION (2026-11-30): 106 sketches fully constrained; every part one solid;
  stroke -31.55..+25 mm, 7 poses, no overlap; 53 assembly probes clear (incl. roof nut
  slide-in with the board fitted); both screw patterns fail to match when rotated 180 deg;
  block clear of the stop at full open, contact 0.4 mm further; rail corners over plate
  material; STLs watertight.
KNOWN: 4 faces of 0.75 mm2 in the adapter are a 0.02 mm land left by the M6 countersink setting.
NOT CHECKED: printed fits, finger strength, M6 and horn thread depths, fuse-neck break torque,
  robot wrist clearance over the -X cap screws, roof nuts staying in their slots while the
  gripper is lifted (tilt it roof-up).


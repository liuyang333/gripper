# Gripper assembly guide

This guide covers the mechanical assembly of one gripper, revision r7. Parts and quantities are in [BOM.md](BOM.md). Model files and print orientations are in [`../cad/README.md`](../cad/README.md). After the gripper is built, continue with [`../control/README.md`](../control/README.md) to run the servo.

The whole gripper is built on the bench and lifted onto the adapter as the last step. The only work at the robot is 8 screws. Driver access and insertion paths for every step are checked in the model.

![Face-on view of the drive side: pinion centred between the two racks, rails along the top and bottom edges of the plate, a foam pad on the left finger and a textured rubber pad on the right finger](images/gripper-drive.jpg)

## Tools

Hex keys for M2.5, M3, M4 and M6 screws.

## On the bench

### 1. Fit the servo

Push the servo into the housing from the open bottom. Fit 6 × M2.5 × 8 through the wall holes into the servo.

### 2. Fit the plate to the housing

Drop M4 nuts into the 4 hex pockets in the plinth slopes. Fit the plate to the housing; the foot pattern lets it go on one way only. Fit 4 × M4 × 20 up from under the plate.

### 3. Fit the rails

Slide each block from its shipping rail onto the MR9M rail first. A block loses its balls if it runs off a rail end. Lay each rail, with its block, between the plate end stops. Put M3 nuts into the plate edge slots and fit 5 × M3 × 6 up through each rail.

### 4. Fit the pinion

Fit the horn adapter onto the servo horn through the plate opening, then the pinion. Fit 4 × M3 × 20 up through the pinion counterbores.

### 5. Fit the fingers

Fix each finger to its block with 4 × M3 × 6.

### 6. Fit the racks

Put a nut in each rack slot. Set the fingers equidistant from the centre, mesh the racks with the pinion and fit 2 × M3 × 20 per rack. The finger slot gives ±1 mm to set backlash.

### 7. Fit the board

Route the servo lead through the wall window to the FE-URT-1. Tape the board into the +Y pocket.

### 8. Fit the pads

Fit the pads into the finger pockets. The lip wraps the finger tip.

### 9. Load the roof nuts

Slide 4 M4 nuts into the roof slots from the long walls. They sit on the slot floor.

## At the robot

### 10. Fit the adapter

Fix the adapter to the robot flange with 4 × M6 × 12 countersunk, driven from below up through the Ø12 tunnels in the cap.

### 11. Fit the gripper

Lift the gripper under the cap; the cap pattern lets it go on one way only. Keep the gripper roof-up so the roof nuts stay in their slots. Fit 4 × M4 × 20 down through the cap corners from above. The −X corner screws sit under the robot wrist; this clearance has not been checked.

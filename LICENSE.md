# Licences

Copyright (c) 2026 Yangyang, Industrial AI Group, University of Auckland.

This repository holds the hardware design of the gripper and the Python code that controls it. It is not released under a single licence. Each top-level folder carries its own licence file, and the terms in that file apply to the contents of that folder only.

| Folder | Contents | Licence | SPDX identifier |
|---|---|---|---|
| `cad/` | Hardware design files: Fusion 360 model, STEP model, print plate view | CERN Open Hardware Licence Version 2, Permissive | `CERN-OHL-P-2.0` |
| `control/` | `gripper-control` Python package: OPC UA server, servo driver and client | MIT License | `MIT` |
| `docs/` | Bill of materials, assembly guide, photographs and model views | CERN Open Hardware Licence Version 2, Permissive | `CERN-OHL-P-2.0` |

The licence texts are in `cad/LICENSE` and `control/LICENSE`. The `docs/` folder uses the text in `cad/LICENSE`. The copyright and licence notice for the hardware design is in `cad/NOTICE.md`.

Files added to a folder take that folder's licence unless the file carries its own notice.

## Third-party software

The code in `control/` uses the following packages. They are installed by the user through `pip` and are not included in this repository, so their licences apply to those packages only.

| Package | Licence |
|---|---|
| asyncua | LGPL-3.0-or-later |
| cryptography | Apache-2.0 or BSD-3-Clause |
| pyserial | BSD |
| dynamixel-sdk | Apache-2.0 |
| mysql-connector-python (optional) | GPL-2.0 with the FOSS License Exception |

If you redistribute a bundled build of `control/` (for example a single executable that includes these packages), you must also meet their licence terms.

## Third-party hardware

Parts referenced by the design (ABB IRB 1300 tool flange, Feetech SM40BL servo, FE-URT-1 board, Dynamixel servos, linear rails and carriages, fasteners) remain the property of their manufacturers and suppliers. The `REF` bodies in the model are dimensional stand-ins only. Naming or modelling a part does not licence it.

The files are provided as is, with no warranty. See the licence texts.

# Wiring

The plugs of the servos measure about 9.9 × 4.7 mm. The narrowest passage in the arms is 7.2 mm wide. **Thread bare wires, then solder the plugs** at one of the four places you can reach, A to D. Two of the five supplied servo cables stay whole.

The lengths and passages come from the CAD model. Nobody has built this harness yet, so cut long and trim at the end.

![Path of the wires from the base to the head, with the four places to solder](images/wiring-arms-en.svg)

## Diagram of the base

![Power, servo adapter, converter, Raspberry Pi, level shifter and LED ring](images/wiring-base-en.svg)

Red is positive, black is ground, white is data.

> **Two different red wires share the braid.** The servos use 12 V, the LEDs 5 V. Swapping them destroys the ring, and maybe the Raspberry Pi. Slide a ring of black shrink tube onto both ends of each LED wire, and check with a multimeter before you solder.

On the CD74HCT14E, two inverters follow each other:

| Pin | Connect to |
|---|---|
| 1 | Raspberry Pi pin 19 (GPIO 10, SPI) |
| 2 | pin 3 |
| 4 | 330 Ω resistor, then DIN of the ring |
| 5, 7, 9, 11, 13 | ground |
| 14 | 5 V |

Put the 1000 µF capacitor between 5 V and ground on the same board. Its stripe goes to ground.

## Wires to cut

| From | To | Wire | Length | Solder at |
|---|---|---|---|---|
| Servo adapter | servo 1, base | supplied cable, whole | | |
| Servo adapter | servo 2, shoulder | 22 AWG red, black, white | 20 cm | base |
| Servo 2 | servo 3, elbow | 22 AWG red, black, white | 55 cm | column and upper arm |
| Servo 3 | servo 4, wrist | supplied cable, whole | | |
| Servo 4 | servo 5, head | 22 AWG red, black, white | 30 cm | upper arm and head |
| Converter | LED ring | 22 AWG red, black | 110 cm | both ends |
| Level shifter | LED ring | 22 AWG white | 110 cm | both ends |
| Raspberry Pi pin 19 | level shifter | 22 AWG white and a female jumper | 20 cm | level shifter |
| Microphone board | speaker | 22 AWG red, black | 25 cm | speaker |
| Jack, WAGO, adapter, converter | | 20 AWG red, black | 1 m each | jack |

This plan assumes 15 cm servo cables. If yours are shorter, keep the same solder points and lengthen the wires.

## On the table

1. Give each servo its own number, 1 to 5, one at a time. They all leave the factory with the same address. At the same time, save a maximum torque of 60 % in its permanent settings: the printed joints need it.
2. Find the 3 wires of a supplied cable with a multimeter. The order in the plug is ground, positive, data. The colours vary between batches.
3. Cut 3 cables: the shoulder one 3 cm from its adapter plug, the elbow one 5 cm from its shoulder plug, the head one 5 cm from its wrist plug.
4. Solder the 55 cm wires to the short end of the elbow cable, and the 30 cm wires to the short end of the head cable. Stagger the 3 joints by 1 cm. Cover each one with 3.2 mm shrink tube.
5. Cut the LED wires and mark both ends. Do not solder them yet.

## In the lamp

The step numbers are those of the assembly animation in the simulator.

1. **Base and column (2 to 5).** Plug the whole cable into servo 1. Bolt the column. Pull the LED wires and the camera cable up from the base to the rear of the column. Plug both cables into servo 2. The long end of the shoulder cable goes down into the base, the 55 cm wires leave at the rear. Lay the 3 joints upright in the small chimney, then lower the servo. If it resists, pull it out: a wire is pinched.
2. **Lower arm (6).** Cut the braid in two: 12 cm from the base to the column, 50 cm from the column to the head. Tape the 7 strands into a point and push them through the tunnel.
3. **Upper arm (7).** Pass the braid under the skin *before* the two servos. Afterwards, the channel is closed. Bring the elbow wires out through the slot, then through the rear of the arm, and solder the plug of servo 3. Pass the 30 cm wires into the same slot, towards the head. Fit the servos. The slack folds into the hollow between them.
4. **Head (8 to 10).** Slide the rear shell over the bare wires. Solder the plug of servo 5. The LED wires go through the left hole, the camera cable through the right one. Solder the ring at 5 V, ground and DIN, not DOUT.
5. **Base (16 to 18).** Solder the adapter plug to the shoulder cable. Trim the LED wires, but keep 10 cm so the plate can lie next to the shell.

If the camera plug does not fit through, take a photo of its 4 wires, lift the tab of each contact with a needle and pull them out. Thread the cable, then put the contacts back in the same order.

## Before you connect the Raspberry Pi

1. With the power off, check that red and black never touch, on the 12 V side and on the 5 V side.
2. Check that the red servo wire and the marked red LED wire never touch.
3. Set the converter to 5.1 V with nothing connected to its output.
4. With the power on, and no Raspberry Pi or servo, measure 12 V at the WAGO connectors and 5.1 V at pins 2 and 4.
5. Connect one servo at a time.
6. Start the LEDs dim, with a software limit of 1 A.

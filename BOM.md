# Bill of materials

Prices checked on 2026-12-27 for delivery to France, VAT included unless stated, shipping not included. "Estimated" means no checked price. Confirm stock before you order.

## To order

| Qty | Part | Price | Where |
|----:|------|------:|-------|
| 5 | Feetech ST3215-C047 servo, 12 V, 30 kg·cm ($22.00 each) | $110.00 | [Seeed](https://www.seeedstudio.com/STS3215-30KG-Serial-Servo-p-6340.html). In Europe: [TinyTronics](https://www.tinytronics.nl/en/mechanics-and-actuators/motors/servomotors/waveshare-st3215-serial-bus-servo-30kg-continuous-and-360) €23.75 each, 2 to 4 weeks |
| 1 | Waveshare Bus Servo Adapter (A) | €11.99 with shipping | [Amazon.fr](https://www.amazon.fr/dp/B0CJ6TP3TP), sold by Waveshare. Cheaper elsewhere, but not once shipped: [OpenELAB](https://openelab.io/fr/products/waveshare-serial-bus-servo-driver-board) €4.76 + €7.95 shipping, TinyTronics €5.75 + €12 before VAT |
| 1 | reSpeaker Flex XVF3800, **Linear-4** version | $54.90 | [Seeed](https://www.seeedstudio.com/reSpeaker-Flex-XVF3800-Linear-4-p-6738.html), same parcel: $181.68 for both lines, delivered to France with duties |
| 1 | Arducam B0200 USB camera, IMX291, 100°, 38 × 38 mm board | €63.90 | [Welectron](https://www.welectron.com/Arducam-B0200-1080P-Low-Light-Wide-Angle-USB-Camera-Module-with-Microphone-for-Computer_1) |
| 1 | XL4015 converter, 5 A, set to 5.1 V before wiring | €9.49 for 3 | [Amazon.fr](https://www.amazon.fr/dp/B0F59VZPJW), red board, 52 × 26.5 × 14 mm |
| 1 | 32-LED WS2812 ring, **104 mm** outside, 89 to 90 mm inside, no header soldered | €10.38 | [Funduino](https://funduino.com/fr/products/anneau-led-master-ws2812-comparable-a-neopixel?variant=66047617171805) + €7.90 shipping. Same size at [Watterott](https://shop.watterott.com/WS2812-RGB-Ring-32-schwarz) |
| 1 | Visaton FRS 5 XTS speaker, 8 Ω (VIS 2239) | €13.00 | [Reichelt](https://www.reichelt.com/fr/fr/) |
| 1 | 12 V 6.5 A power supply, 5.5 × 2.1 mm plug (VT-3240) | €14.55 | Reichelt, same parcel |
| 4 | 6804-2RS bearing, 20 × 32 × 7 | €11.59 for 10 | Amazon.fr, or [Lebonroulement](https://www.lebonroulement.com/tous-les-roulements-a-billes/71100-roulement-a-billes-6804-2rs.html) at €3.19 each |
| 1 + 2 | AXK4565 thrust bearing and two 1 mm AS4565 washers (NTN AXK1109, AS1109) | €13.44 with shipping | [Lebonroulement](https://www.lebonroulement.com/316010125-roulement-serie-axk-as-axw) |
| | **Subtotal, shipping not included** | **≈ €148 + $165** | |

## Screws, wires and connectors

The quantities are the exact number that the lamp uses, counted in the CAD model. Buy a few spares. "≈" means an estimated price.

### Screws and inserts

All M3 and M2.5 screws are button heads (ISO 7380): the caps have no room for a taller head.

| Qty | Screw | Where it goes |
|----:|-------|---------------|
| 4 | M3 × 8 | Bottom plate, into inserts; the feet hide them |
| 4 | M3 × 10 | Base servo cradle, into inserts |
| 2 | M3 × 10 | Lampshade, into inserts |
| 16 | M3 × 10 | Hubs, into the horns of the shoulder and elbow servos |
| 4 | M3 × 8 | Column, into the horn of the base servo |
| 4 | M3 × 8 | Neck, into the horn of the head servo |
| 8 | M3 × 6 | Neck, into the horns of the wrist servo |
| 2 | M3 × 6 | Speaker ring, into the plastic |
| 2 | M3 × 5 | Microphones, into the plastic |
| 3 | M2.5 × 8 | Light plate, into the plastic |
| 4 | M2 × 8 | Wrist servo, into its case |
| 4 | M2 × 4 | Camera, into the plastic |
| 10 | M3 × 5.7 brass heat-set insert (ruthex RX-M3x5.7), for a **4.0 mm** hole | 4 for the bottom plate, 4 for the cradle, 2 for the shade |

To order: 22 M3 × 10, 12 M3 × 8, 10 M3 × 6, 2 M3 × 5, 4 M2 × 4 and the small sizes. An assortment of button-head screws (€10.99, choose "button head 10.9"), a few bags of 10 from Audiophonics (€8.50) and a bag of inserts (€8.99) cover everything.

### Wire

Use **22 AWG (0.33 mm²) silicone wire, 1.4 mm outside**, for everything that goes through the arms. It bends freely, and each servo comes with a cable: cut it in two, keep its plugs and lengthen the wires, so there is nothing to crimp. Use 20 AWG only inside the base.

| Cut | Length | Between |
|-----|-------:|---------|
| 3 wires (12 V, ground, data) | 20 cm | servo adapter and base servo |
| 3 wires | 30 cm | servo adapter and shoulder servo |
| 3 wires | 48 cm | shoulder and elbow servos |
| 3 wires | 18 cm | elbow and wrist servos |
| 3 wires | 30 cm | wrist and head servos |
| 2 wires (5 V, ground) | 100 cm | converter and LED ring |
| 1 wire (LED data) | 100 cm | level shifter and LED ring |
| 1 wire (LED data) | 20 cm | Raspberry Pi and level shifter |
| 2 wires | 25 cm | speaker and microphone board |
| 2 jumper wires | 25 cm | button and Raspberry Pi |
| 20 AWG, red and black | 1 m of each | jack, lever connectors, servo adapter, converter, Raspberry Pi |

The lengths include the slack for the movements and 10 cm to open the base. The camera keeps its own 1 m cable, 13 cm longer than its route.

### Connectors and small parts

| Qty | Part | Price | Where |
|----:|------|------:|-------|
| 3 × 3 m | 22 AWG silicone wire, red, black and white | €5.40 | [Audiophonics](https://www.audiophonics.fr/fr/mono-conducteur/fil-de-cablage-multibrins-silicone-22awg-033mm-noir-p-11951.html), €0.60 a metre |
| 2 × 1 m | 20 AWG silicone wire, red and black | €1.60 | Audiophonics |
| 60 cm | Black expandable PET braid, 6 to 11 mm (SG-03) | €1.40 | Audiophonics |
| 2 | 3-way lever connector, WAGO 221-413 (12 V and ground) | €1.20 | Audiophonics |
| 1 | 5.5 × **2.1** mm panel jack, short, nut in front (12841) | €1.20 | Audiophonics |
| 1 | 6 × 6 × 10 mm tactile switch: mute, long press to shut down | €5.77 for 100 | [Amazon.fr](https://www.amazon.fr/dp/B0DRJLJ617) |
| 1 | CD74HCT14E inverter: two gates in series make the 3.3 V to 5 V level shifter for the LEDs | €0.73 | Reichelt |
| 1 + 1 + 1 | Perfboard, cut into 24 × 14 mm (level shifter) and 14 × 16 mm (button), 330 Ω resistor (LED data), 1000 µF 16 V capacitor (LED supply) | €3.72 | Reichelt, Audiophonics |
| 1 | Set of 40 jumper wires with female ends, for the Raspberry Pi header: two 5 V pins, two ground pins, LED data and the button. Cut the power ones to 5 cm | €3.23 | Reichelt |
| 2 | USB-A to **right-angle** USB-C cable, 30 cm (LOGILINK CU0137) | €5.27 | Reichelt |
| 1 | Raspberry Pi 5 Active Cooler | €6.14 | Reichelt |
| 4 | Rubber disc, Ø 12 × 1 mm, cut from an inner tube, or a drop of silicone: keeps the printed feet from sliding | free | |
| 1 + 1 | Heat-shrink tube: Ø 3.2 (3:1) for the joints, Ø 9 for the ends of the braid | €2.10 | Audiophonics |
| 22 cm | 40 × **8** mm flat steel bar, cut into 130 mm + 85 mm (ballast) | €9.10 | [Brico Dépôt](https://www.bricodepot.fr/p/3760003022351/media.bricodepot.fr), sold by the metre |
| 1 kg + 250 g | Matte sand PETG (everything visible) and white PETG (light plate) or natural translucent PETG (domed ring), plus some leftover black for the inside | ≈ €45 | |
| | **Subtotal, screws included** | **≈ €120** | |

**Total: about €270 plus $165** (servos and microphones), **plus shipping**: $16.78 from Seeed and about €21 for the other parcels, camera parcel not counted. Not included: Raspberry Pi 5 and its microSD card, 3D printer, tools, and a PC with a graphics card for the AI.

In the box already: the 20 cm ribbon cable of the microphones, and the 1 m USB cable of the camera.

### Tools

- Soldering iron, also used to press the inserts in
- Hex keys: 2 mm (M3), 1.5 mm (M2.5) and 1.3 mm (M2)
- Multimeter, to set the converter to 5.1 V before you connect anything
- Hacksaw and file for the steel bar
- Grease for the thrust bearing

## Sort the parts into bags

One bag for each group of assembly steps, as in a construction set. Press **Build the lamp** in the [simulator](https://gheop.github.io/luxo/) to follow the steps.

| Bag | Printed parts | Bought parts |
|-----|---------------|--------------|
| **1. Base shell** | `base_shell`, `yaw_cradle` | 8 inserts, microphones and 2 M3 × 5, button on its perfboard, jack, 1 servo, 4 M3 × 10 |
| **2. Column** | `column`, `column_cap` | thrust bearing and 2 washers, 4 M3 × 8, 1 servo, 2 bearings, braid with its wires |
| **3. Lower arm** | `lower_arm`, 2 `hub_shoulder` | nothing: the screws are in bag 6 |
| **4. Upper arm** | `upper_arm`, `heel`, `wrist_cap` | 2 servos, 4 M2 × 8, 2 bearings |
| **5. Head** | `neck`, `head_rear`, `lampshade`, `light_plate`, `shade_liner`, `diffuser`, `camera_cover` | 1 servo, 2 inserts, 4 M3 × 8, 2 M3 × 10, LED ring, camera and 4 M2 × 4, 3 M2.5 × 8 |
| **6. Joints** | 2 `hub_elbow`, all the `caps_` | 16 M3 × 10, 8 M3 × 6 |
| **7. Bottom** | `bottom_plate`, `speaker_ring`, `feet` | steel bars, speaker and 2 M3 × 6, Raspberry Pi and cooler, servo adapter, microphone board, converter, level shifter, 2 lever connectors, USB cables, 4 M3 × 8 |

## Before you wire

- **Number the servos first.** They all leave the factory with the same address. Connect them one at a time and give them addresses 1 to 5.
- **Solder after threading.** A servo plug does not fit through the arms: thread the bare wires, then join the plugs with solder and heat-shrink tube. The camera plug may not fit either: push its 4 contacts out of the plastic housing, thread the cable, then put them back in the same order.
- **Fit the horns of the wrist servo last**, from the sides, after `wrist_cap`.
- **The button cuts the microphones and the camera in software.** Wire it between a GPIO pin and ground. To be certain that nothing listens, unplug the lamp.
- **Lower the torque limit of the servos to 60 %.** Holding the lamp in its most extreme pose takes 11.5 kg·cm out of 30, and the gestures 7. One servo draws 2.7 A when it stalls, and four of them share the same plug, rated for 3 A.
- **Allow full USB power on the Raspberry Pi**: add `usb_max_current_enable=1` to `config.txt`, because it is powered through its header.

To check on delivery: the horns and screws supplied with the servos, the thread of the holes in the servo case (M2), and the plug of the speaker output on the microphone board, which can also be soldered.

## Ways to spend less

| Choice | Saving | Trade-off |
|--------|-------:|-----------|
| 12 V STS3215 servos from [WowRobo](https://shop.wowrobo.com/products/feetech-sts3215-servo-12v-30kg-high-torque-servo-for-so-arm100), $15.99 each | €45 to €50 | Ships from outside Europe: check delay, shipping and VAT |
| IMX335 camera, 95 to 110°, from [AliExpress](https://www.aliexpress.com/w/wholesale-imx335-module.html), from $8 | up to €50 | Check for USB (not MIPI), a 38 × 38 mm board and 28 × 28 mm holes |

Going under €300 would mean removing a feature or an axis: the 5 servos and the microphones alone cost €181.

If the XL4015 runs too hot, the [Pololu D36V50F5](https://www.tme.eu/si/en/details/pololu-4091/converter-modules/pololu/d36v50f5/) (€47) is the sturdier option.

## Suggested order

1. **Microphones and 2 servos**, with the adapter and the power supply (delivered price below). This tests listening from 2 m away and servo noise, the two main risks.
2. Print the column, the lower arm and a hub, then adjust the fit with the bearings.
3. Buy the rest only if step 1 is convincing.

## First order, delivered price checked on 2026-12-27

From Seeed, delivered to France, checked with the Circular-4, which costs the same as the Linear-4: microphones ($54.90) + 2 ST3215-C047 servos ($44.00) + "Direct Group Shipping, Duty Included" ($13.33, 7 to 15 working days) = **$112.23**. With DHL: $124.97 plus about $27 of taxes on delivery.

Add the Waveshare adapter (€11.99) and the power supply (€17 to €21).

OpenELAB advertises free shipping above €100 for some EU countries (France to be confirmed in the cart), taxes included: €121.08 with the adapter, microphones and servos on a 10 to 20 day pre-order.

## Pitfalls

- The servo adapter accepts **12.6 V at most**. A laptop charger (19 to 20 V) would destroy it. A salvaged 12 V supply works: 3 A to try 2 servos, 6 A for the whole lamp.
- The plug must be 5.5 × **2.1** mm, centre positive. The 5.5 × 2.5 mm one looks the same and makes poor contact.
- The Waveshare "ESP32" and "HAT" boards are different models. The base is not designed for them.
- Botland (often cheapest in search results) only sells to businesses.
- 32-LED ring: the Gleanntronics one is listed at 50 mm in diameter. The 35-LED ring is 96 mm. You need 32 LEDs and 104 mm. The 111 mm version from Teask only sells by 8.
- Get the **12 V** ST3215: a weaker 7.4 V version exists.
- Get the reSpeaker Flex **Linear-4**: the base has no room for the ring of the Circular-4, nor for the round 100 mm reSpeaker XVF3800.
- Sound must play through the reSpeaker board, otherwise it cannot cancel the lamp's own voice.
- Limit the 32 LEDs to 1 A in software: at full power they draw almost 2 A from the 5 V rail shared with the Pi.
- An off-the-shelf 10-core round cable is too stiff and would pull on the head like a spring. Separate silicone wires in a braid bend freely.

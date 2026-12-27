# Bill of materials

Prices checked on 2026-12-27 for delivery to France, VAT included unless stated, shipping not included. "Estimated" means no checked price. Confirm stock before you order.

## To order

| Qty | Part | Price | Where |
|----:|------|------:|-------|
| 5 | Waveshare ST3215 servo, 12 V, 30 kg·cm (€23.75 each) | €118.75 | [TinyTronics](https://www.tinytronics.nl/en/mechanics-and-actuators/motors/servomotors/waveshare-st3215-serial-bus-servo-30kg-continuous-and-360), 2 to 4 weeks; [BotnRoll](https://www.botnroll.com/en/servos/5234-30kg-serial-bus-servo-high-precision-and-torque-with-programmable-360-degrees-magnetic-encoder-st3215.html) €23.90, stock not shown |
| 1 | Waveshare Bus Servo Adapter (A) | €11.99 with shipping | [Amazon.fr](https://www.amazon.fr/dp/B0CJ6TP3TP), sold by Waveshare. Cheaper elsewhere, but not once shipped: [OpenELAB](https://openelab.io/fr/products/waveshare-serial-bus-servo-driver-board) €4.76 + €7.95 shipping, TinyTronics €5.75 + €12 before VAT |
| 1 | reSpeaker Flex XVF3800, **Linear-4** version | ≈ €62 (estimated, from the Circular-4 price in Europe) | [Seeed](https://www.seeedstudio.com/reSpeaker-Flex-XVF3800-Linear-4-p-6738.html) $54.90 before shipping and taxes |
| 1 | Arducam B0200 USB camera, IMX291, 100°, 38 × 38 mm board | €63.90 | [Welectron](https://www.welectron.com/Arducam-B0200-1080P-Low-Light-Wide-Angle-USB-Camera-Module-with-Microphone-for-Computer_1) |
| 1 | XL4015 converter, 5 A, set to 5.1 V before wiring | €8.25 | [HackSpark](https://hackspark.fr/en/dc-dc-step-down/1049-step-down-xl4015-5a-75w-module-led-drive-lithium-battery-charger-with-voltmeter-ammeter-dcdc-stepdown.html), 51 × 26 × 14 mm to be checked |
| 1 | 32-LED WS2812B ring, 111 mm outer and 93 mm inner diameter | ≈ €8 ($8.75) | [Teask](https://teask.com/5v-32-leds-digital-ws2812b-programmable-pixel-led-light-ring.html), free shipping advertised, sent from China |
| 1 | Visaton FRS 5 speaker, 8 Ω | €10.85 | Reichelt, via [Geizhals](https://geizhals.de/visaton-frs-5-8-ohm-a2425776.html) |
| 1 | 12 V 6 A power supply, 5.5 × 2.1 mm plug | €17.20 | [Le Club LED](https://www.leclubled.fr/transformateur-alimentation-led/268-alimentation-dc12-volts-72w-6a-avec-prise-jack-3800156662032.html), or [LEICKE](https://www.amazon.fr/dp/B07FLZ1SGY) ≈ €21 with a 2.1 mm adapter |
| 4 | 6804-2RS bearing, 20 × 32 × 7 (€3.19 each) | €12.76 | [Lebonroulement](https://www.lebonroulement.com/tous-les-roulements-a-billes/71100-roulement-a-billes-6804-2rs.html) |
| 1 + 2 | AXK4565 thrust bearing and two 1 mm AS4565 washers | €9.48 | [Lebonroulement](https://www.lebonroulement.com/316010125-roulement-serie-axk-as-axw), same parcel |
| | **Subtotal, checked prices** | **≈ €323** | |

## Screws, wires and connectors

The quantities are the exact number that the lamp uses, counted in the CAD model. Buy a few spares. "≈" means an estimated price.

### Screws and inserts

All M3 and M2.5 screws are button heads (ISO 7380): the caps and the feet have no room for a taller head.

| Qty | Screw | Where it goes |
|----:|-------|---------------|
| 4 | M3 × 12 | Bottom plate, through the feet, into inserts |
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
| 10 | M3 brass heat-set insert, for a 4.2 mm hole | 4 for the bottom plate, 4 for the cradle, 2 for the shade |

To order: 22 M3 × 10, 10 M3 × 6, 8 M3 × 8, 4 M3 × 12, 2 M3 × 5. An M3 button-head assortment (≈ €15 with the small sizes) and a bag of inserts (≈ €6) cover everything.

### Wire

Use **22 AWG (0.33 mm²) silicone wire, 1.4 mm outside**, for everything that goes through the arms. It bends freely, and 22 AWG is the thickest wire that the [servo contacts](https://uk.rs-online.com/web/p/crimp-contacts/1888776) accept. Use 20 AWG only inside the base.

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
| 20 AWG, red and black | 1 m of each | jack, lever connectors, servo adapter, converter, Raspberry Pi |

The lengths include the slack for the movements and 10 cm to open the base. The camera keeps its own 1 m cable, 13 cm longer than its route.

### Connectors and small parts

| Qty | Part | Price | Where |
|----:|------|------:|-------|
| 3 × 3 m | 22 AWG silicone wire, red, black and white | €5.40 | [Audiophonics](https://www.audiophonics.fr/fr/mono-conducteur/fil-de-cablage-multibrins-silicone-22awg-033mm-noir-p-11951.html), €0.60 a unit, assumed to be 1 m |
| 2 × 1 m | 20 AWG silicone wire, red and black | ≈ €3 | same shop, to be checked |
| 60 cm | Black expandable PET braid, 3 to 10 mm | €4.92 for 5 m | [RS](https://fr.rs-online.com/web/p/gaines-electriques/0408243), check that it is black |
| 10 + 30 | Molex 50-37-5033 housings (5264 series, 3 way) and 08-70-1040 contacts, or compatible ones | ≈ €5 | [CPC](https://cpc.farnell.com/molex/50-37-5033/crimp-housing-2-5mm-3way/dp/CN14225), or a "5264 3P" kit |
| 2 | 5-way lever connector (12 V and ground) | ≈ €2 | DIY shop |
| 1 | 5.5 × **2.1** mm panel jack | ≈ €2 | |
| 1 | MTS-202 toggle switch, double pole, Ø 6 bushing: cuts the microphones and the camera | €3.29 | [eBay](https://www.ebay.de/itm/134633028612) |
| 1 | SN74AHCT125N level shifter (3.3 V to 5 V for the LEDs) | €1.00 | [TinyTronics](https://www.tinytronics.nl/en/components/ics-and-microcontroller-chips/ics/sn74ahct125n-4-channel-level-converter-3.3v-to-5v-14-pin-dip), with the servos |
| 1 + 1 + 1 | 24 × 14 mm piece of perfboard, 330 Ω resistor (LED data), 1000 µF 10 V capacitor (LED supply) | ≈ €3 | |
| 4 | Female jumper contacts, for the Raspberry Pi header: two 5 V pins and two ground pins | ≈ €1 | |
| 2 | USB-A to **right-angle** USB-C cable, 25 to 30 cm, thin (microphone board, servo adapter) | ≈ €8 | |
| 1 | Raspberry Pi 5 Active Cooler | ≈ €6 | |
| 4 | Ø 16 × 6 mm rubber foot with a screw hole | ≈ €2 | |
| 1 set | Heat-shrink tube: Ø 2 and 3 for the joints, Ø 9 for the ends of the braid | ≈ €3 | |
| 22 cm | 40 × **8** mm flat steel bar, cut into 130 mm + 85 mm (ballast) | €9.10 | [Brico Dépôt](https://www.bricodepot.fr/p/3760003022351/media.bricodepot.fr), sold by the metre |
| 1 kg + 250 g | Matte sand PETG (everything visible) and white PETG (light plate) or natural translucent PETG (domed ring), plus some leftover black for the inside | ≈ €45 | |
| | **Subtotal, screws included** | **≈ €125** | |

**Total: about €450, plus shipping** (allow €40 to €60, estimated): €490 to €510. That is at the edge of the €500 budget; see below for ways to spend less. Not included: Raspberry Pi 5 and its microSD card, 3D printer, tools, and a PC with a graphics card for the AI.

In the box already: the 20 cm ribbon cable of the microphones, and the 1 m USB cable of the camera.

### Tools

- Soldering iron, also used to press the inserts in
- Crimping pliers for small open-barrel contacts, 22 to 28 AWG (≈ €25 if you have none)
- Hex keys: 2 mm (M3), 1.5 mm (M2.5) and 1.3 mm (M2)
- Multimeter, to set the converter to 5.1 V before you connect anything
- Hacksaw and file for the steel bar
- Grease for the thrust bearing

## Sort the parts into bags

One bag for each group of assembly steps, as in a construction set. Press **Build the lamp** in the [simulator](https://gheop.github.io/luxo/) to follow the steps.

| Bag | Printed parts | Bought parts |
|-----|---------------|--------------|
| **1. Base shell** | `base_shell`, `yaw_cradle` | 8 inserts, microphones and 2 M3 × 5, toggle switch, jack, 1 servo, 4 M3 × 10 |
| **2. Column** | `column`, `column_cap` | thrust bearing and 2 washers, 4 M3 × 8, 1 servo, 2 bearings, braid with its wires |
| **3. Lower arm** | `lower_arm`, 2 `hub_shoulder` | nothing: the screws are in bag 6 |
| **4. Upper arm** | `upper_arm`, `heel`, `wrist_cap` | 2 servos, 4 M2 × 8, 2 bearings |
| **5. Head** | `neck`, `head_rear`, `lampshade`, `light_plate`, `shade_liner`, `diffuser`, `camera_cover` | 1 servo, 2 inserts, 4 M3 × 8, 2 M3 × 10, LED ring, camera and 4 M2 × 4, 3 M2.5 × 8 |
| **6. Joints** | 2 `hub_elbow`, all the `caps_` | 16 M3 × 10, 8 M3 × 6 |
| **7. Bottom** | `bottom_plate`, `speaker_ring` | steel bars, speaker and 2 M3 × 6, Raspberry Pi and cooler, servo adapter, microphone board, converter, level shifter, 2 lever connectors, USB cables, 4 feet, 4 M3 × 12 |

## Before you wire

- **Number the servos first.** They all leave the factory with the same address. Connect them one at a time and give them addresses 1 to 5.
- **Crimp after threading.** A finished servo plug does not fit through the arms. The camera plug may not fit either: push its 4 contacts out of the plastic housing, thread the cable, then put them back in the same order.
- **Fit the horns of the wrist servo last**, from the sides, after `wrist_cap`.
- **Wire the toggle switch into the 5 V wire of both USB cables**, microphones on one pole and camera on the other.
- **Lower the torque limit of the servos to 60 %.** Holding the lamp in its most extreme pose takes 11.5 kg·cm out of 30, and the gestures 7. One servo draws 2.7 A when it stalls, and four of them share the same plug, rated for 3 A.
- **Allow full USB power on the Raspberry Pi**: add `usb_max_current_enable=1` to `config.txt`, because it is powered through its header.

To check on delivery: the horns and screws supplied with the servos, the thread of the holes in the servo case (M2), and the plug of the speaker output on the microphone board, which can also be soldered.

## Ways to spend less

| Choice | Saving | Trade-off |
|--------|-------:|-----------|
| 12 V STS3215 servos from [WowRobo](https://shop.wowrobo.com/products/feetech-sts3215-servo-12v-30kg-high-torque-servo-for-so-arm100), $15.99 each | €45 to €50 | Ships from outside Europe: check delay, shipping and VAT |
| Feetech ST3215-C047 servos from [Seeed](https://www.seeedstudio.com/STS3215-30KG-Serial-Servo-p-6340.html), $22 each, in the same parcel as the microphones | one shipping fee | Same 45.2 × 24.7 × 35 mm case; shipping and VAT only shown in the cart |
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
- 32-LED ring: the Gleanntronics one is listed at 50 mm in diameter. You need 110 to 112 mm.
- Get the **12 V** ST3215: a weaker 7.4 V version exists.
- Get the reSpeaker Flex **Linear-4**: the base has no room for the ring of the Circular-4, nor for the round 100 mm reSpeaker XVF3800.
- Sound must play through the reSpeaker board, otherwise it cannot cancel the lamp's own voice.
- Limit the 32 LEDs to 1 A in software: at full power they draw almost 2 A from the 5 V rail shared with the Pi.
- An off-the-shelf 10-core round cable is too stiff and would pull on the head like a spring. Separate silicone wires in a braid bend freely.

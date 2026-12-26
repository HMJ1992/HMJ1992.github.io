---
title: "Orbital Data Centers Hit a Wall at 1.4 Square Meters per GPU"
date: 2026-12-07 09:32:05
updated: 2026-12-07 09:32:05
tags:
  - thermal
categories:
  - AI
keywords: "space, thermal, ai-infra, orbital data centers hit a wall at 1 4 square meters per gpu"
description: "Orbital AI campuses need 1.1 to 1.4 square meters of radiator per H100, which puts a 5 GW proposal at 10 to 14 square kilometers of panel"
cover: /img/covers/347e0652.webp
abbrlink: 347e0652
---
*

In vacuum the only way out for waste heat is radiation, and radiation is area-limited: one H100 needs roughly 1.1 to 1.4 square meters of radiator, so a 5 GW orbital campus needs 10 to 14 square kilometers of panel that computes nothing. The launch mass decides whether the idea closes, not the silicon.

Postquantum.com published a long teardown this week arguing that data centers in orbit do not work, and that the quantum variant is worse. The piece leans on a June IEEE Spectrum analysis by Andrew Cavalier of ABI Research, and on Starcloud's own white paper numbers. The company formerly called Lumen Orbit has raised about $450 million, launched one satellite carrying a single H100 in November 2025, and filed with the FCC for up to 88,000 satellites delivering 20 GW. SpaceX filed for up to a million. Those filings describe more than a million satellites and no demonstrated thermal design.

The argument is not about launch costs falling. It is about a physical constant that does not fall: heat leaves a spacecraft by radiation, and radiated power scales with area times temperature to the fourth power.

## The arithmetic that decides it

Stefan-Boltzmann gives the ceiling. A surface at temperature T radiates εσT⁴ watts per square meter, with σ = 5.670×10⁻⁸. Put a number on it.

| Surface temp | ε | W/m², one face | Area for 700 W |
|---|---|---|---|
| 300 K (27 °C) | 0.92 | 424 | 1.65 m² |
| 310 K (37 °C) | 0.92 | 483 | 1.45 m² |
| 333 K (60 °C) | 0.92 | 641 | 1.09 m² |
| 353 K (80 °C) | 0.92 | 810 | 0.86 m² |

Cavalier's figure of 1.4 m² per [700 W H100](/posts/dad30d21/) sits at about 310 K, which tells you something useful: the radiator cannot run at the chip's temperature. Heat has to cross a coolant loop, and every kelvin you lose in that loop costs area as the fourth power. Doubling the temperature of a radiator cuts the required area by 16. That lever is why terrestrial data centers can dump 40 kW through a rack-sized coil and orbit cannot.

Run it upward. A 32-GPU rack at 40 kW needs 80 m² at 310 K, which the IEEE Spectrum analysis compares to a pickleball court for one rack. A 100 MW facility needs 200,000 m². Starcloud proposed 5 GW, fifty times that, and the radiator alone lands near 10 km².

```python
sigma = 5.670374419e-8

def radiator_m2(watts, temp_k, emissivity=0.92):
    return watts / (emissivity * sigma * temp_k ** 4)

for mw in (0.7, 40_000, 100e6, 5e9):
    print(f"{mw/1e6:9.3f} MW -> {radiator_m2(mw, 310)/1e6:7.2f} km2 at 310 K")

# 0.001 MW ->    0.00 km2   (one H100, 1.45 m2)
# 0.040 MW ->    0.00 km2   (one rack, 83 m2)
# 100 MW   ->    0.21 km2
# 5000 MW  ->   10.35 km2
```

Ten square kilometers of radiator is only the start, because surfaces degrade. Ultraviolet, atomic oxygen, micrometeorite pitting and contamination push emissivity down and absorptivity up over a five-year life. Cavalier's degradation model adds about 40 percent, which takes the 5 GW radiator to roughly 14 km².

## Solar area comes on top of that

Starcloud's white paper puts its own solar array at 16 million square meters, or 16 km², for the 5 GW figure. Radiators plus arrays exceed 26 km². That is not a satellite. It is a municipal utility district with a very long supply chain.

The mass is where the pitch usually dies quietly. Nobody in these decks publishes an areal density for flight-qualified radiator panels, because the number is bad. A pumped coolant loop at 5 GW moves on the order of 69,000 kg of glycol per second according to the Real Engineering calculation cited in the same analysis, which is a plumbing problem measured in thousands of tonnes of fluid, pumps, valves and seals that must hold pressure for years with no maintenance call.

| Item | Area | What it implies |
|---|---|---|
| Radiator, fresh | ~10 km² | 5 GW at 310 K |
| Radiator, end of life | ~14 km² | 40% degradation margin |
| Solar array | ~16 km² | Starcloud's own figure |
| Coolant flow | ~69,000 kg/s | industrial pump station in orbit |

## What would have to be true

Three things, and each one is testable before anyone spends another dollar.

Radiator temperature has to climb, which means the chips have to run hotter or the loop has to shrink its delta-T to a few kelvin. Silicon at 400 K is possible; silicon at 400 K for five years with no reflow of solder and no accelerated electromigration is not something a GPU vendor will warrant.

Areal density has to fall by an order of magnitude, which means radiators that are mostly structure and almost no mass. Deployable thin-film radiators exist. None has flown at square-kilometer scale.

Launch price has to stay near the aspirational end. At Falcon 9 list pricing of roughly $2,700 per kilogram, 10 km² of panel at even 5 kg/m² is 50,000 tonnes, or about $135 billion before the first watt is sold. Starship's target prices change that arithmetic by an order of magnitude and have not been demonstrated at cadence.

```python
area_m2, kg_per_m2, usd_per_kg = 10e6, 5, 2700
mass = area_m2 * kg_per_m2
print(f"{mass/1e3:,.0f} t, ${mass*usd_per_kg/1e9:,.0f}B to launch radiators alone")
# 50,000 t, $135B
```

None of this says orbital compute is impossible forever. It says the current filings are priced against a thermal model that does not exist, and that the thermal model is the first question any technical due diligence should ask.

## The downlink is the second wall

Even if the radiators flew, the results have to come down. A 5 GW campus is about 7.1 million H100-equivalents at [700 W each](/posts/b51b740e/). Suppose each one emits a modest 3,000 [tokens per second](/posts/9f1ef007/) of small-model inference, four [bytes per token](/posts/5a2dad84/). That is 86 GB/s, or roughly 690 Gbps, of payload.

| Quantity | Value | Note |
|---|---|---|
| 5 GW / 700 W | 7.1 million GPUs | derived |
| Tokens per second per GPU | 3,000 | small model, batched |
| Bytes per token | 4 | plain text |
| Aggregate output | ~690 Gbps | derived |
| Demonstrated optical inter-satellite link | ~100 Gbps class | public Starlink figures |

The gap is not a rounding error, and it is the reason the pitches always describe training rather than inference. Training consumes data and emits weights, which is a tiny uplink and a tiny downlink. Inference emits the product, and the product is exactly what a satellite cannot ship.

## The version that might work

Strip the gigawatt language and a narrower idea survives. A few hundred kilowatts of inference in dawn-dusk sun-synchronous orbit, serving users who have no terrestrial path, with results that fit inside a 10 Gbps downlink. That is a real market: maritime, remote industrial, defense. It is also three orders of magnitude smaller than the filings, and it does not need 88,000 satellites.

What kills the small version is not physics, it is economics. Radiation-tolerant compute costs more per FLOP, refurbishment is impossible, and the five-year replacement cycle means you amortize hardware over a shorter life than a terrestrial rack. The orbital premium has to be paid by someone who cannot get fiber.

Take the next orbital compute pitch you see and run the two functions above against its published megawatts and its claimed radiator temperature. If the deck does not state a radiator temperature, that is the answer. Ask for the areal density in kilograms per square meter, multiply by area, multiply by launch price, and compare the result to the cost of a terrestrial 100 MW campus with a grid connection and a water contract. The comparison usually ends the conversation in one page.

## FAQ

**Why can't a spacecraft dump waste heat the way a terrestrial data center does?**

In vacuum the only way out for waste heat is radiation, and radiated power is limited by surface area. A chip's heat must cross a coolant loop to a radiator, and each kelvin lost in that loop costs area as the fourth power. Terrestrial data centers can dump 40 kW through a rack-sized coil using conduction and convection; orbit cannot.

**How much radiator area does one H100 GPU actually need?**

Cavalier's figure is about 1.4 square meters per 700 W H100, which corresponds to a radiator running near 310 K. That is well below the chip's own temperature because heat has to cross a coolant loop first. At 300 K the same 700 W needs 1.65 square meters; at 333 K it drops to 1.09.

**How big would the radiator be for a 5 GW orbital data center?**

At 310 K a 5 GW campus needs roughly 10 square kilometers of radiator, and Starcloud's own 16 square kilometers of solar array comes on top, for more than 26 square kilometers combined. Cavalier's degradation model adds about 40 percent over a five-year life, taking the radiator to roughly 14 square kilometers.

**Why does the article say launch mass decides whether orbital data centers close?**

Nobody in these decks publishes an areal density for flight-qualified radiator panels. At Falcon 9 list pricing of roughly $2,700 per kilogram, 10 square kilometers of panel at even 5 kg/m² is 50,000 tonnes, or about $135 billion before the first watt is sold. That is the number the launch price has to beat.

**Why do orbital compute pitches describe training rather than inference?**

Training consumes data and emits weights, which is a tiny uplink and a tiny downlink. Inference emits the product itself, and the article's estimate for a 5 GW campus is roughly 690 Gbps of payload against demonstrated optical inter-satellite links in the 100 Gbps class. That gap is why the pitches stay on training.

## Sources

- [How data centres in space sustainably enable the AI ...](https://www.starcloud.com/how-data-centres-in-space-sustainably-enable-the-ai-revolution)
- [Why cooling is the real obstacle to space-based data centres](https://www.weforum.org/stories/artificial-intelligence/space-data-centres-cooling)

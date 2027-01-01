# 10-site Ignition SCADA fleet from one template

Personal project in Ignition 8.3 Perspective. Ten simulated wellsites, all built from one UDT, on one overview screen. Add an eleventh site and it comes alive by itself.

![Fleet overview](images/fleet-overview.jpg)

**Project page:** https://marouanebaid.com/wellsite-fleet/

## What is in it

- **One UDT, ten instances.** Level, pressure, flow, pump, valve, trip status, setpoints and break-it switches for every site.
- **One card view, repeated.** `SiteCard` takes the site name as a parameter and binds to the tags by indirect path. `FleetOverview` repeats it for every site.
- **A gateway script that plays the field.** `Fleet_Sim` runs every second and does three blocks per site: the physics, the PLC rules (start, stop, trips, stuck-level check) and the safety rules (high-high float switch, emergency stop).
- **Alarming and history.** A High Fill alarm on the level tag, alarm status and alarm journal tables, alarm journal and tag history in PostgreSQL.
- **Security.** Three roles (Viewer, Operator, Engineer). Setpoints are writable by Engineer and Administrator only.

## The template

| Tags | What |
|---|---|
| LT-101 | Tank level, %. Alarm High Fill above 85 % after 10 s. History on |
| LT-101_mA | Raw level signal, 4 to 20 mA |
| PT-101 | Pressure after the pump, kPa |
| FT-101 | Flow, m³/h |
| XV-101 / ZSC-101 | Well valve command and closed position |
| P-101_CMD / P-101_RUN | Pump command and running feedback |
| LSHH-101 / HS-101 | High-high float switch and emergency stop, read by the safety rules only |
| PLC/… | Start and stop setpoints, trip flag and reason, run timer, stuck-level check. Setpoints are writable by Engineer and Administrator only |
| SIS/… | Pump stop and reset of the safety layer |
| Sim/… | Break-it switches: frozen transmitter, cut wire, blocked pipe, leak, dead motor |

## Files

| Path | What |
|---|---|
| `perspective/WellsiteFleet.zip` | Perspective project export (views `FleetOverview` and `SiteCard`). Import it on the gateway Projects page |
| `scripts/Fleet_Sim.py` | The gateway timer script (fixed delay, 1000 ms) |
| `tags/TankBattery-udt.json` | The UDT definition |
| `images/` | Screenshots from the running gateway |

## How this was built

I built the UDT, the tags, the alarms, the roles and the first views myself while learning Ignition, with an AI assistant (Claude) as tutor for the simulation script. The overview screen shown here was restyled with AI help.

Marouane Baid, Calgary. [marouanebaid.com](https://marouanebaid.com/)

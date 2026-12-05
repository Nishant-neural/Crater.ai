# M800V alarm → observable sample (3C)

Source: **M800V/M80V Series Alarm Manual, IB-1501808(ENG)-C, 222 pp**
(`~/workspace/user/files/ib1501808engc_M800V_M80V_Series_Alarm_Manual.pdf`, READ-ONLY).
Sample: **12 alarm codes across 4 families** — M (Operation Errors), T (Stop Codes),
S (Servo/Spindle Alarms), Z (System Alarms). Data file:
`m800v-alarm-observable-sample-v1.json`.

## What this is

An alarm → observable **lookup** mapping, not a twin. No M800V twin exists in 3C, so
there is no compiled twin to run the oracle on. **O2 is the lookup rate** (does the
alarm code map to a concrete observable?); **O3 is the distinguishability** of the
sampled alarms by their observable + remedy vectors, reported separately. Controller
outputs stay unknown where the manual does not state logic.

## Measured rates

- **O2 lookup: 12/12 (100%).** Every sampled alarm maps to at least one concrete
  non-nominal observable (not just the alarm code itself).
- **Fault known: 10 known, 1 partial, 1 unknown.**
  - Partial: **T01 0102 NC not ready** — the cause is "another alarm", not a component
    fault (a secondary alarm).
  - Unknown: **Z02 System error** — the manual states no cause and no logic ("The
    operation result is illegal. Remedy: Contact the service center."). The observable
    is the alarm itself; the underlying fault stays UNKNOWN. This is the honest-gap
    case: a controller output with no stated logic map.
- **O3 discriminability: 65/66 pairs separated (98.5%).** The one indistinguishable
  pair is **M01 0006 vs T01 0105** — both are "H/W stroke end axis exists" with the
  same observable (`stroke_end=hw_end`) and the same remedy (move the machine manually;
  check the stroke end signal line / limit switch). The only difference is the context:
  M01 is an operation error, T01 is a stop code preventing automatic start. The twin
  cannot distinguish them on the modelled vector — a genuine duplicate, not a mapping
  error.
- **Near miss:** M01 0001 vs M01 0002 share the observable (`axis_ref_return=failed`)
  but differ on the remedy/check (dog length / return speed vs encoder rotation), so
  they are separated on the full vector. If only observables were compared, they would
  be a second indistinguishable pair.

## Sample (code — name — observable)

| Code | Name | Observable |
|---|---|---|
| M01 0001 | Dog overrun | `axis_ref_return=failed` |
| M01 0002 | Some ax does not pass Z phase | `axis_ref_return=failed` |
| M01 0004 | External interlock axis exists | `interlock=active` |
| M01 0006 | H/W stroke end axis exists | `stroke_end=hw_end` |
| M01 0007 | S/W stroke end axis exists | `stroke_end=sw_end` |
| T01 0101 | Axis in motion | `axis_motion=moving` |
| T01 0102 | NC not ready | `nc_ready=not_ready` |
| T01 0105 | H/W stroke end axis exists | `stroke_end=hw_end` |
| S01 10 | Insufficient voltage | `servo_power=low` |
| S01 18 | Main side encoder: Initial communication error | `encoder_comm=failed` |
| Z02 | System error | `system_error=error` (fault unknown) |
| Z11 | CC-Link IE field communication error | `network_comm=error` |

## What this does not mean

- No M800V twin was built in 3C, so there is no oracle run on M800V alarms — the
  rates above are lookup/discriminability rates on the sampled mapping, not
  twin-verified rates.
- The mapping does not claim the M800V's controller logic: where the manual gives no
  logic (Z02), the fault stays unknown. An M800V twin would need the same archetype
  treatment as OMNIPRO (A6 controller rows only where the manual states a logic map)
  plus the MTB manuals, which take precedence over Mitsubishi's.
- The sample is 12 of the manual's hundreds of alarms. It proves the mapping method
  (alarm code → observable + remedy), not coverage of the M800V family.

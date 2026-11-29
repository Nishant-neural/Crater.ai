"""Miller Millermatic 252 proof canonical model (hand-authored, human-reviewed).

Built 27 Nov 2026 from the reviewed mapping in ``families/miller/``
(``observable_paths.json``, ``fault_injections.json``, ``edges.json``,
``repair_actions.json``, ``MAPPING_NOTES.md``) and Owner's Manual OM-230
693C (2007-11). Printed page numbers are used throughout (oracle
``source_pages`` are PDF pages; printed = PDF - 4).

This is the OMNIPRO proof twin's shape applied to Miller: a constructed
canonical model whose entities carry typed ports matching the frozen
archetype library (v3c-1.0.0), so the compiler emits archetype rows and
the reviewed Miller edge list emits link transitions, and the Miller
golden seed (``golden_rules/miller_wire_feed.json``) covers what the
library cannot express. Nothing here is LLM-inferred: every entity,
port, state and relation traces to a manual section/page in the mapping,
and the seed file carries its own evidence.

APPROVED 28 Nov 2026 by Nishant Tiwari as the live twin
("i approve the twins you built as live ones"). Promotion is
``scripts/promote_proof_twins.py``: it compiles this model exactly as
``benchmark/run_miller_proof.py`` does, verifies 1,147 transitions /
34 components, stamps the approval into the definition metadata, and
creates the ACTIVE twin for the Miller revision (superseding the old
1-transition twin by recency — see the script's docstring).

REVIEWER DECISIONS (approved as the basis of the live twin — see the
twin build notes):

1. ``gas_flow@gun`` reads ``entity:gas-nozzle.gas_out``. The mapping
   left this open (open question 1): the port is qualified @gun, but
   the nozzle is the gun assembly's outlet — gas leaving the gun must
   pass the nozzle, so the port measures gas leaving the gun assembly.
   Reading it at the gun would make a plugged nozzle (miller-53)
   invisible, which is the opposite of what the manual says.
2. Gun Liner / cable liner: ONE physical liner in the gun cable
   assembly (the manual says 'cable liner' when it sizes it, 8-17,
   and bare 'liner' / 'gun liner' elsewhere). The oracle splits liner
   faults between 'Gun Liner' (miller-19/51) and 'Cable Liner'
   (miller-49/60), and the reviewed edges use the cable liner only,
   so the proof twin keeps both names as fault entry points and the
   seed forwards a gun-liner fault onto the liner path. Explicit and
   recorded — overturn it and split the path instead if you disagree.
3. The live twin's 11 missing components (Trigger, Main Control Board
   = Process Control Board PC1, Input Power, Gas Hose, Building
   Circuit Breaker, plus the meters/arc) are ADDED here from the
   manual — a proof twin is authored from the manual, not from the
   ingested snapshot. The live ingested twin still lacks them; that
   is an ingestion gap, not a proof-twin claim.
4. Three ports stay explicitly unmodelled, exactly as the mapping
   records: ``meter_display`` (HL.P codes — the manual never defines
   them), ``weld_quality`` and ``arc`` (no Welding Arc component).
   Rows carrying them cannot pass O2; that is the honest ceiling,
   not a defect in this twin.
5. Power/control head completion (27 Nov 2026, after the 9/38
   measurement): the proof twin added Input Power, Building Circuit
   Breaker and the Main Control Board as components, but the reviewed
   edge list (written for the live twin, which lacks them) wired none
   of them in — so the seed rules asserting their effects (input-low
   -> weld_output low, breaker-tripped -> receptacle dead,
   board-faulty -> weld_output low / wire_speed erratic, input-wrong
   -> no gas) had no topological path and O4 flagged them spurious.
   Three power links are now real edges in the Miller edge list v2
   (input-power -> breaker -> receptacle; unit -> board) and three
   board control relations are relations-only (board -> drive motor,
   board -> solenoid, board -> unit): the board's control_out carries
   no nominal value in this twin and the unit has no control port,
   so no link edge can carry them — the seed rules carry the control
   effects as rule-11 overrides and the relations record the control
   ancestry for O4. Overturn any of these if the manual says
   otherwise; the weakest is unit -> board (PC1 runs on unit power,
   read from Figure 7-1, not a procedure step).

Known O2 limits (measured, not assumed — see the runner):
- miller-48 (rolls tension high): the transmission archetype says
  too-tight slips (material_out low); the oracle expects feeder
  HIGH. Archetype/oracle disagreement, for review — no seed rule
  can state it without fighting the archetype row in the lint.
- miller-49/50/51 (liner/gun faults): the oracle expects
  wire_out@feeder LOW, but the fault is downstream of the rolls and
  nothing in the archetype model reduces upstream feeder output.
  Same limitation as OMNIPRO omni-04/08.
- miller-55 (gas hose restricted): the hose is not a topology node
  in the reviewed edge list (its segments are carried by the
  regulator-to-feeder and gun/cable edges), so the fault cannot
  reach the gas chain. Recorded mapping decision, not a twin bug.
"""
from __future__ import annotations

from typing import Any, Callable

from backend.knowledge.machine_model import (
    MachineEntity,
    MachineEvidence,
    MachinePort,
    MachineQuantity,
    MachineRelation,
    MachineState,
    UniversalMachineModel,
)

IDS = {
    "root": "entity:millermatic-252",
    "receptacle": "entity:receptacle-outlet",
    "cord": "entity:input-power-cord",
    "input_power": "entity:input-power",
    "disconnect": "entity:line-disconnect-switch",
    "breaker": "entity:building-circuit-breaker",
    "power_switch": "entity:power-switch",
    "voltmeter": "entity:voltmeter",
    "speed_meter": "entity:wire-feed-speed-meter",
    "drive_motor": "entity:drive-motor",
    "fan_motor": "entity:fan-motor",
    "fan_circuit": "entity:fan-on-demand-circuit",
    "cooling_fan": "entity:cooling-fan",
    "spool": "entity:wire-spool",
    "rolls": "entity:wire-feed-rolls",
    "guide": "entity:wire-guide",
    "cable_liner": "entity:cable-liner",
    "gun_liner": "entity:gun-liner",
    "gun": "entity:mig-gun",
    "tip": "entity:contact-tip",
    "weld_terminal": "entity:weld-output-terminal",
    "drive_housing": "entity:drive-housing",
    "work_cable": "entity:work-cable",
    "work_clamp": "entity:work-clamp",
    "workpiece": "entity:workpiece",
    "cylinder": "entity:gas-cylinder",
    "regulator": "entity:regulator-flowmeter",
    "feeder_source": "entity:wire-feeder-power-source",
    "solenoid": "entity:gas-solenoid-valve",
    "nozzle": "entity:gas-nozzle",
    "hose": "entity:gas-hose",
    "board": "entity:main-control-board",
    "thermistor": "entity:thermistor-t",
    "trigger": "entity:trigger",
}

_MANUAL = "owners-manual-om-230-693c.pdf"


def _evidence(page: int, quote: str, source: str) -> MachineEvidence:
    return MachineEvidence(fact=quote, page=page,
                           source_document=_MANUAL, source_type=source)


def _port(port_id: str, entity_id: str, name: str, direction: str,
          domain: str, page: int, quote: str, source: str) -> MachinePort:
    return MachinePort(
        id=port_id, entity_id=entity_id, name=name, direction=direction,
        domain=domain, source_ids=[_MANUAL],
        evidence=[_evidence(page, quote, source)])


def _a8_ports(entity_id: str, prefix: str, page: int, quote: str,
              source: str) -> list[MachinePort]:
    """The A8 conductor port set (material + energy + gas), as in the
    OMNIPRO proof twin. Every A8 instance carries all six ports — the
    rows fire uniformly only when every input field exists."""
    return [
        _port(f"port:{prefix}:material-in", entity_id, "material_in", "in",
              "material", page, quote, source),
        _port(f"port:{prefix}:material-out", entity_id, "material_out", "out",
              "material", page, quote, source),
        _port(f"port:{prefix}:energy-in", entity_id, "energy_in", "in",
              "electrical", page, quote, source),
        _port(f"port:{prefix}:energy-out", entity_id, "energy_out", "out",
              "electrical", page, quote, source),
        _port(f"port:{prefix}:gas-in", entity_id, "gas_in", "in",
              "material", page, quote, source),
        _port(f"port:{prefix}:gas-out", entity_id, "gas_out", "out",
              "material", page, quote, source),
    ]


def _switch_ports(entity_id: str, prefix: str, page: int, quote: str,
                  source: str) -> list[MachinePort]:
    """The switch (relay) port set: coil_in / power_in / power_out."""
    return [
        _port(f"port:{prefix}:coil-in", entity_id, "coil_in", "in",
              "signal", page, quote, source),
        _port(f"port:{prefix}:power-in", entity_id, "power_in", "in",
              "electrical", page, quote, source),
        _port(f"port:{prefix}:power-out", entity_id, "power_out", "out",
              "electrical", page, quote, source),
    ]


def build_miller_proof_model() -> UniversalMachineModel:
    """Build the Miller proof canonical model. Every entity has a unique
    name; every typed port matches an archetype signature (source /
    switch / converter / transmission / conductor / storage / valve /
    controller) or is a link-carried port on an unbound passthrough
    node (receptacle, meters, terminals, housings, workpiece)."""
    entities = [
        MachineEntity(
            id=IDS["root"], name="Millermatic 252", entity_type="machine",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:root:power-in", IDS["root"], "power_in", "in",
                      "electrical", 19, "Connect input conductors L1 and L2",
                      "owner-manual p19 section 4-13"),
                _port("port:root:power-out", IDS["root"], "power_out", "out",
                      "electrical", 26, "Both meters display 888 at unit power up",
                      "owner-manual p26 section 5-2"),
                _port("port:root:material-out", IDS["root"], "material_out",
                      "out", "material", 20, "Push wire thru guides into gun",
                      "owner-manual p20 section 4-14"),
                # Extra typed port (not part of the source signature):
                # the weld-current chain leaves the unit on energy_out
                # (Figure 7-1 p35, wire 46 POS is the weld output line).
                _port("port:root:energy-out", IDS["root"], "energy_out", "out",
                      "electrical", 13, "Slide weld cable terminal onto weld output terminal",
                      "owner-manual p13 section 4-4"),
            ],
            evidence=[_evidence(26, "Both meters display 888 at unit power up",
                                "owner-manual p26 section 5-2")]),
        MachineEntity(
            id=IDS["receptacle"], name="receptacle outlet", entity_type="outlet",
            source_ids=[_MANUAL],
            typed_ports=[
                # power_in added 27 Nov 2026 for edge:breaker-to-receptacle
                # (edge list v2): the breaker feeds the outlet. The
                # receptacle is an unbound passthrough, so power_in carries
                # no propagation — the seed rule still carries the
                # breaker-tripped effect on power_out.
                _port("port:receptacle:power-in", IDS["receptacle"], "power_in",
                      "in", "electrical", 19, "Receptacle [NEMA Type 6-50R]",
                      "owner-manual p19 section 4-13"),
                _port("port:receptacle:power-out", IDS["receptacle"], "power_out",
                      "out", "electrical", 19, "Receptacle [NEMA Type 6-50R]",
                      "owner-manual p19 section 4-13"),
            ],
            evidence=[_evidence(19, "Plug (NEMA Type 6-50P), Receptacle [NEMA Type 6-50R]",
                                "owner-manual p19 section 4-13")]),
        MachineEntity(
            id=IDS["cord"], name="input power cord", entity_type="part",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:cord:power-in", IDS["cord"], "power_in", "in",
                      "electrical", 19, "Input Power Cord",
                      "owner-manual p19 section 4-13"),
                _port("port:cord:power-out", IDS["cord"], "power_out", "out",
                      "electrical", 19, "Input Power Cord",
                      "owner-manual p19 section 4-13"),
                _port("port:cord:material-out", IDS["cord"], "material_out",
                      "out", "material", 19, "Input Power Cord",
                      "owner-manual p19 section 4-13"),
            ],
            evidence=[_evidence(19, "Input Power Cord",
                                "owner-manual p19 section 4-13")]),
        MachineEntity(
            id=IDS["input_power"], name="Input Power", entity_type="power_source",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:input-power:power-in", IDS["input_power"], "power_in",
                      "in", "electrical", 19, "Connect unit to proper input voltage",
                      "owner-manual p19 section 4-13"),
                _port("port:input-power:power-out", IDS["input_power"], "power_out",
                      "out", "electrical", 19, "Connect unit to proper input voltage",
                      "owner-manual p19 section 4-13"),
                _port("port:input-power:material-out", IDS["input_power"],
                      "material_out", "out", "material", 19,
                      "Connect unit to proper input voltage",
                      "owner-manual p19 section 4-13"),
            ],
            evidence=[_evidence(19, "Connect unit to proper input voltage",
                                "owner-manual p19 section 4-13")]),
        MachineEntity(
            id=IDS["disconnect"], name="Line Disconnect Switch", entity_type="switch",
            source_ids=[_MANUAL],
            typed_ports=_switch_ports(
                IDS["disconnect"], "disconnect", 19,
                "Connect input conductors L1 and L2 to disconnect device line terminals",
                "owner-manual p19 section 4-13"),
            evidence=[_evidence(31, "Be sure line disconnect switch is On (see Section 4-13)",
                                "owner-manual p31 section 6-5")]),
        MachineEntity(
            id=IDS["breaker"], name="Building Circuit Breaker", entity_type="breaker",
            source_ids=[_MANUAL],
            typed_ports=_switch_ports(
                IDS["breaker"], "breaker", 19,
                "Replace building line fuse or reset circuit breaker if open",
                "owner-manual p19 section 4-13"),
            evidence=[_evidence(31, "Replace building line fuse or reset circuit breaker if open (see Section 4-13)",
                                "owner-manual p31 section 6-5")]),
        MachineEntity(
            id=IDS["power_switch"], name="Power Switch", entity_type="switch",
            source_ids=[_MANUAL],
            typed_ports=_switch_ports(
                IDS["power_switch"], "power-switch", 31,
                "Turn power switch off and back on",
                "owner-manual p31 section 6-5"),
            evidence=[_evidence(31, "Turn power switch off and back on, if HL.P 001 appears on meters again",
                                "owner-manual p31 section 6-5")]),
        MachineEntity(
            id=IDS["voltmeter"], name="Voltmeter", entity_type="instrument",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:voltmeter:power-in", IDS["voltmeter"], "power_in",
                      "in", "electrical", 26, "Both meters display 888 at unit power up",
                      "owner-manual p26 section 5-2"),
            ],
            evidence=[_evidence(26, "Voltmeter displays actual weld voltage when an arc is established",
                                "owner-manual p26 section 5-2")]),
        MachineEntity(
            id=IDS["speed_meter"], name="Wire Feed Speed Meter", entity_type="instrument",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:speed-meter:power-in", IDS["speed_meter"], "power_in",
                      "in", "electrical", 26, "Both meters display 888 at unit power up",
                      "owner-manual p26 section 5-2"),
            ],
            evidence=[_evidence(26, "The wire feed speed meter always displays preset wire feed speed (IPM)",
                                "owner-manual p26 section 5-2")]),
        MachineEntity(
            id=IDS["drive_motor"], name="Drive Motor", entity_type="motor",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:drive-motor:power-in", IDS["drive_motor"], "power_in",
                      "in", "electrical", 34, "drive motor M wired to Process Control Board PC1",
                      "owner-manual p34 figure 7-1"),
                _port("port:drive-motor:enable-in", IDS["drive_motor"], "enable_in",
                      "in", "signal", 34, "drive motor M wired to Process Control Board PC1",
                      "owner-manual p34 figure 7-1"),
                _port("port:drive-motor:motion-out", IDS["drive_motor"], "motion_out",
                      "out", "mechanical", 44, "Wire feed motor operates, but wire does not feed",
                      "owner-manual p44 section 8-17"),
                _port("port:drive-motor:heat-out", IDS["drive_motor"], "heat_out",
                      "out", "thermal", 44, "Wire feed motor operates, but wire does not feed",
                      "owner-manual p44 section 8-17"),
            ],
            evidence=[_evidence(44, "Wire feed motor operates, but wire does not feed",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["fan_motor"], name="Fan Motor", entity_type="motor",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:fan-motor:power-in", IDS["fan_motor"], "power_in",
                      "in", "electrical", 34, "fan motor FM wired across the T1 primary",
                      "owner-manual p34 figure 7-1"),
                _port("port:fan-motor:enable-in", IDS["fan_motor"], "enable_in",
                      "in", "signal", 31, "Fan motor does not run. Have Factory Authorized Service Agent check fan-on-demand circuit.",
                      "owner-manual p31 section 6-5"),
                _port("port:fan-motor:motion-out", IDS["fan_motor"], "motion_out",
                      "out", "mechanical", 29, "wait for unit to cool allowing fan motor to run",
                      "owner-manual p29 section 6-2"),
                _port("port:fan-motor:heat-out", IDS["fan_motor"], "heat_out",
                      "out", "thermal", 29, "wait for unit to cool allowing fan motor to run",
                      "owner-manual p29 section 6-2"),
            ],
            evidence=[_evidence(31, "Fan motor does not run",
                                "owner-manual p31 section 6-5")]),
        MachineEntity(
            id=IDS["fan_circuit"], name="Fan-On-Demand Circuit", entity_type="circuit",
            source_ids=[_MANUAL],
            typed_ports=_switch_ports(
                IDS["fan_circuit"], "fan-circuit", 31,
                "Fan motor does not run. Have Factory Authorized Service Agent check fan-on-demand circuit.",
                "owner-manual p31 section 6-5"),
            evidence=[_evidence(31, "Fan motor does not run. Have Factory Authorized Service Agent check fan-on-demand circuit.",
                                "owner-manual p31 section 6-5")]),
        MachineEntity(
            id=IDS["cooling_fan"], name="Cooling Fan", entity_type="fan",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:cooling-fan:motion-in", IDS["cooling_fan"], "motion_in",
                      "in", "mechanical", 29, "wait for unit to cool allowing fan motor to run",
                      "owner-manual p29 section 6-2"),
            ],
            evidence=[_evidence(29, "wait for unit to cool allowing fan motor to run",
                                "owner-manual p29 section 6-2")]),
        MachineEntity(
            id=IDS["spool"], name="Wire Spool", entity_type="spool",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:spool:material-in", IDS["spool"], "material_in", "in",
                      "material", 20, "Wire Spool",
                      "owner-manual p20 section 4-14"),
                _port("port:spool:material-out", IDS["spool"], "material_out",
                      "out", "material", 20, "Wire Spool",
                      "owner-manual p20 section 4-14"),
                _port("port:spool:supply-out", IDS["spool"], "supply_out", "out",
                      "material", 20, "Wire Spool",
                      "owner-manual p20 section 4-14"),
            ],
            evidence=[_evidence(44, "Wire spool brake pressure too high",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["rolls"], name="Wire Feed Rolls", entity_type="mechanism",
            library_type="wire_feeder", source_ids=[_MANUAL],
            typed_ports=[
                _port("port:rolls:motion-in", IDS["rolls"], "motion_in", "in",
                      "mechanical", 30, "Drive Gear drives the rolls",
                      "owner-manual p30 section 6-4"),
                _port("port:rolls:material-in", IDS["rolls"], "material_in", "in",
                      "material", 20, "wire is pulled from the spool through the rolls",
                      "owner-manual p20 section 4-14"),
                _port("port:rolls:material-out", IDS["rolls"], "material_out",
                      "out", "material", 20, "wire is pulled from the spool through the rolls",
                      "owner-manual p20 section 4-14"),
            ],
            evidence=[_evidence(44, "Wire feed motor operates, but wire does not feed",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["guide"], name="Wire Guide", entity_type="part",
            source_ids=[_MANUAL],
            typed_ports=_a8_ports(
                IDS["guide"], "guide", 30,
                "drive roll groove lines up with wire guide",
                "owner-manual p30 section 6-4"),
            evidence=[_evidence(30, "Insert screwdriver, and turn screw in or out until drive roll groove lines up with wire guide",
                                "owner-manual p30 section 6-4")]),
        MachineEntity(
            id=IDS["cable_liner"], name="Cable Liner", entity_type="part",
            source_ids=[_MANUAL],
            typed_ports=_a8_ports(
                IDS["cable_liner"], "cable-liner", 44,
                "Check size of contact tip and cable liner, replace if necessary",
                "owner-manual p44 section 8-17"),
            evidence=[_evidence(44, "Check size of contact tip and cable liner, replace if necessary",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["gun_liner"], name="Gun Liner", entity_type="part",
            source_ids=[_MANUAL],
            typed_ports=_a8_ports(
                IDS["gun_liner"], "gun-liner", 44,
                "Dirty or damaged (kinked) liner",
                "owner-manual p44 section 8-17"),
            evidence=[_evidence(44, "Dirty or damaged (kinked) liner",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["gun"], name="MIG Gun", entity_type="tool",
            source_ids=[_MANUAL],
            typed_ports=_a8_ports(
                IDS["gun"], "gun", 20,
                "Push wire thru guides into gun",
                "owner-manual p20 section 4-14"),
            evidence=[_evidence(44, "Restriction in the gun and/or assembly",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["tip"], name="Contact Tip", entity_type="part",
            source_ids=[_MANUAL],
            typed_ports=_a8_ports(
                IDS["tip"], "tip", 44,
                "Check size of contact tip and cable liner",
                "owner-manual p44 section 8-17"),
            evidence=[_evidence(44, "Check size of contact tip and cable liner, replace if necessary",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["weld_terminal"], name="Weld Output Terminal", entity_type="terminal",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:weld-terminal:energy-in", IDS["weld_terminal"], "energy_in",
                      "in", "electrical", 13, "Slide weld cable terminal onto weld output terminal",
                      "owner-manual p13 section 4-4"),
                _port("port:weld-terminal:energy-out", IDS["weld_terminal"], "energy_out",
                      "out", "electrical", 13, "Slide weld cable terminal onto weld output terminal",
                      "owner-manual p13 section 4-4"),
            ],
            evidence=[_evidence(13, "Slide weld cable terminal onto weld output terminal and secure with nut",
                                "owner-manual p13 section 4-4")]),
        MachineEntity(
            id=IDS["drive_housing"], name="drive housing", entity_type="housing",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:drive-housing:energy-in", IDS["drive_housing"], "energy_in",
                      "in", "electrical", 35, "wire 46 POS terminates at MOTOR DRIVE HOUSING",
                      "owner-manual p35 figure 7-1"),
                _port("port:drive-housing:energy-out", IDS["drive_housing"], "energy_out",
                      "out", "electrical", 35, "wire 46 POS terminates at MOTOR DRIVE HOUSING",
                      "owner-manual p35 figure 7-1"),
            ],
            evidence=[_evidence(44, "Gun end not inserted into drive housing properly",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["work_cable"], name="work cable", entity_type="cable",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:work-cable:energy-in", IDS["work_cable"], "energy_in",
                      "in", "electrical", 13, "Connect cable to terminal and cover connection with boot",
                      "owner-manual p13 section 4-5"),
                _port("port:work-cable:energy-out", IDS["work_cable"], "energy_out",
                      "out", "electrical", 13, "Connect cable to terminal and cover connection with boot",
                      "owner-manual p13 section 4-5"),
            ],
            evidence=[_evidence(13, "Connect cable to terminal and cover connection with boot",
                                "owner-manual p13 section 4-5")]),
        MachineEntity(
            id=IDS["work_clamp"], name="Work Clamp", entity_type="part",
            source_ids=[_MANUAL],
            typed_ports=_a8_ports(
                IDS["work_clamp"], "work-clamp", 13,
                "Connect work clamp to get good metal to metal contact",
                "owner-manual p13 section 4-5"),
            evidence=[_evidence(31, "Connect work clamp to get good metal to metal contact",
                                "owner-manual p31 section 6-5")]),
        MachineEntity(
            id=IDS["workpiece"], name="workpiece", entity_type="material",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:workpiece:energy-in", IDS["workpiece"], "energy_in",
                      "in", "electrical", 36, "Work Clamp -> Workpiece in the process diagram",
                      "owner-manual p36 section 8-1"),
            ],
            evidence=[_evidence(36, "Work Clamp -> Workpiece in the process diagram",
                                "owner-manual p36 section 8-1")]),
        MachineEntity(
            id=IDS["cylinder"], name="Gas Cylinder", entity_type="tank",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:cylinder:material-in", IDS["cylinder"], "material_in",
                      "in", "material", 44, "Gas cylinder empty",
                      "owner-manual p44 section 8-17"),
                _port("port:cylinder:material-out", IDS["cylinder"], "material_out",
                      "out", "material", 44, "Gas cylinder empty",
                      "owner-manual p44 section 8-17"),
                _port("port:cylinder:supply-out", IDS["cylinder"], "supply_out",
                      "out", "material", 44, "Gas cylinder empty",
                      "owner-manual p44 section 8-17"),
            ],
            evidence=[_evidence(44, "Gas cylinder empty",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["regulator"], name="Regulator/Flowmeter", entity_type="regulator",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:regulator:fluid-in", IDS["regulator"], "fluid_in",
                      "in", "material", 36, "Shielding Gas -> Regulator/Flowmeter",
                      "owner-manual p36 section 8-1"),
                _port("port:regulator:control-in", IDS["regulator"], "control_in",
                      "in", "signal", 44, "Open gas valve at cylinder and adjust flow rate",
                      "owner-manual p44 section 8-17"),
                _port("port:regulator:fluid-out", IDS["regulator"], "fluid_out",
                      "out", "material", 44, "Open gas valve at cylinder and adjust flow rate",
                      "owner-manual p44 section 8-17"),
            ],
            evidence=[_evidence(36, "Shielding Gas -> Regulator/Flowmeter",
                                "owner-manual p36 section 8-1")]),
        MachineEntity(
            id=IDS["feeder_source"], name="Wire Feeder/Power Source", entity_type="machine",
            source_ids=[_MANUAL],
            typed_ports=_a8_ports(
                IDS["feeder_source"], "feeder-source", 44,
                "Check gas hose between flowmeter and wire feeder",
                "owner-manual p44 section 8-17"),
            evidence=[_evidence(44, "Check gas hose between flowmeter and wire feeder",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["solenoid"], name="Gas Solenoid Valve", entity_type="valve",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:solenoid:fluid-in", IDS["solenoid"], "fluid_in",
                      "in", "material", 44, "Gas solenoid valve not operating",
                      "owner-manual p44 section 8-17"),
                _port("port:solenoid:control-in", IDS["solenoid"], "control_in",
                      "in", "signal", 34, "gas solenoid GS1 wired to Process Control Board PC1",
                      "owner-manual p34 figure 7-1"),
                _port("port:solenoid:fluid-out", IDS["solenoid"], "fluid_out",
                      "out", "material", 44, "Gas solenoid valve not operating",
                      "owner-manual p44 section 8-17"),
            ],
            evidence=[_evidence(44, "Gas solenoid valve not operating",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["nozzle"], name="Gas Nozzle", entity_type="part",
            source_ids=[_MANUAL],
            typed_ports=_a8_ports(
                IDS["nozzle"], "nozzle", 44,
                "Gas nozzle plugged. Clean or replace gas nozzle.",
                "owner-manual p44 section 8-17"),
            evidence=[_evidence(44, "Gas nozzle plugged. Clean or replace gas nozzle.",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["hose"], name="Gas Hose", entity_type="part",
            source_ids=[_MANUAL],
            typed_ports=_a8_ports(
                IDS["hose"], "hose", 44,
                "Restriction in gas line.",
                "owner-manual p44 section 8-17"),
            evidence=[_evidence(44, "Restriction in gas line.",
                                "owner-manual p44 section 8-17")]),
        MachineEntity(
            id=IDS["board"], name="Main Control Board", entity_type="controller",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:board:signal-in", IDS["board"], "signal_in",
                      "in", "signal", 34, "PROCESS CONTROL BOARD PC1",
                      "owner-manual p34 figure 7-1"),
                _port("port:board:control-out", IDS["board"], "control_out",
                      "out", "signal", 34, "PROCESS CONTROL BOARD PC1",
                      "owner-manual p34 figure 7-1"),
                _port("port:board:alarm-out", IDS["board"], "alarm_out",
                      "out", "signal", 34, "PROCESS CONTROL BOARD PC1",
                      "owner-manual p34 figure 7-1"),
            ],
            evidence=[_evidence(34, "PROCESS CONTROL BOARD PC1",
                                "owner-manual p34 figure 7-1")]),
        MachineEntity(
            id=IDS["thermistor"], name="Thermistor T", entity_type="sensor",
            source_ids=[_MANUAL],
            typed_ports=[
                _port("port:thermistor:power-in", IDS["thermistor"], "power_in",
                      "in", "electrical", 29, "Thermistor T in SCR1 protects the unit",
                      "owner-manual p29 section 6-2"),
                _port("port:thermistor:enable-in", IDS["thermistor"], "enable_in",
                      "in", "signal", 29, "Thermistor T in SCR1 protects the unit",
                      "owner-manual p29 section 6-2"),
                _port("port:thermistor:motion-out", IDS["thermistor"], "motion_out",
                      "out", "mechanical", 29, "Thermistor T in SCR1 protects the unit",
                      "owner-manual p29 section 6-2"),
                _port("port:thermistor:heat-out", IDS["thermistor"], "heat_out",
                      "out", "thermal", 29, "Thermistor T in SCR1 protects the unit",
                      "owner-manual p29 section 6-2"),
            ],
            evidence=[_evidence(29, "Thermistor T in SCR1 protects the unit",
                                "owner-manual p29 section 6-2")]),
        MachineEntity(
            id=IDS["trigger"], name="Trigger", entity_type="switch",
            library_type="relay", source_ids=[_MANUAL],
            typed_ports=_switch_ports(
                IDS["trigger"], "trigger", 13,
                "Gun Trigger Plug",
                "owner-manual p13 section 4-6"),
            evidence=[_evidence(17, "Press and hold the Trigger to feed the wire",
                                "owner-manual p17 section 5-1")]),
    ]
    ports = [port for entity in entities for port in entity.typed_ports]

    def _rel(subject: str, subject_name: str, relation_type: str,
            obj: str, object_name: str, description: str,
            page: int, quote: str, source: str) -> MachineRelation:
        return MachineRelation(
            subject_id=IDS[subject], subject_name=subject_name,
            relation_type=relation_type, object_id=IDS[obj],
            object_name=object_name, description=description,
            evidence=[_evidence(page, quote, source)])

    # Relations mirror the reviewed Miller edge list (families/miller/
    # edges.json, v2, 31 edges) one for one — the oracle's O4 downstream
    # graph is built from these — PLUS three board control relations
    # with no link edge (see the comment below): the board's control_out
    # carries no nominal value in this twin and the unit has no control
    # port, so no reviewed edge can carry them; the seed rules carry the
    # control effects as rule-11 overrides and these relations record
    # the control ancestry O4 needs.
    relations = [
        _rel("input_power", "Input Power", "supplies", "breaker", "Building Circuit Breaker",
             "Mains input power feeds the building circuit breaker (the site's over-current protection for the receptacle circuit).",
             19, "Connect unit to proper input voltage",
             "owner-manual p19 section 4-13"),
        _rel("breaker", "Building Circuit Breaker", "supplies", "receptacle", "receptacle outlet",
             "The building circuit breaker feeds the receptacle outlet (reset the breaker if open, see Section 4-13).",
             31, "Replace building line fuse or reset circuit breaker if open (see Section 4-13)",
             "owner-manual p31 section 6-5"),
        _rel("receptacle", "receptacle outlet", "supplies", "cord", "input power cord",
             "The receptacle supplies mains power to the input power cord.",
             19, "Connect plug to receptacle if hard wiring is not used",
             "owner-manual p19 section 4-13"),
        _rel("cord", "input power cord", "supplies", "disconnect", "Line Disconnect Switch",
             "The input power cord supplies the disconnect device.",
             19, "Connect input conductors L1 and L2 to disconnect device line terminals",
             "owner-manual p19 section 4-13"),
        _rel("disconnect", "Line Disconnect Switch", "supplies", "power_switch", "Power Switch",
             "The disconnect switch feeds the power switch (S1 is the first switch after the input).",
             34, "S1 is the first switch after the input (WHT/BLK)",
             "owner-manual p34 figure 7-1"),
        _rel("power_switch", "Power Switch", "supplies", "root", "Millermatic 252",
             "The power switch supplies the unit.",
             26, "Both meters display 888 at unit power up",
             "owner-manual p26 section 5-2"),
        _rel("root", "Millermatic 252", "powers", "voltmeter", "Voltmeter",
             "The unit powers the voltmeter.",
             26, "Both meters display 888 at unit power up",
             "owner-manual p26 section 5-2"),
        _rel("root", "Millermatic 252", "powers", "speed_meter", "Wire Feed Speed Meter",
             "The unit powers the wire feed speed meter.",
             26, "Both meters display 888 at unit power up",
             "owner-manual p26 section 5-2"),
        _rel("root", "Millermatic 252", "powers", "drive_motor", "Drive Motor",
             "The unit powers the drive motor (motor M wired to PC1).",
             44, "Wire feed motor operates, but wire does not feed",
             "owner-manual p44 section 8-17"),
        _rel("root", "Millermatic 252", "powers", "fan_motor", "Fan Motor",
             "The unit powers the fan motor (FM wired across the T1 primary).",
             29, "wait for unit to cool allowing fan motor to run",
             "owner-manual p29 section 6-2"),
        # Power/control head, added 27 Nov 2026 after the 9/38 run (see
        # reviewer decision 5). The unit->board link is a real edge
        # (edge:unit-to-board, switch_to_enable); the three board control
        # relations have NO link edge — the board's control_out has no
        # nominal value in this twin, so a link would carry None, and the
        # seed rules already carry the control effects as rule-11
        # overrides. Do NOT "complete" the mirror by inventing those
        # edges; if the board ever gets a nominal control_out, re-visit.
        _rel("root", "Millermatic 252", "powers", "board", "Main Control Board",
             "The unit powers its internal control board PC1 (Figure 7-1 control circuit). Weakest new link — read from the diagram, not a procedure step.",
             34, "PROCESS CONTROL BOARD PC1",
             "owner-manual p34 figure 7-1"),
        _rel("board", "Main Control Board", "controls", "drive_motor", "Drive Motor",
             "PC1 drives the wire feed motor (motor M wired to PC1, RC2-5/RC2-9).",
             34, "drive motor M wired to Process Control Board PC1 (RC2-5/RC2-9)",
             "owner-manual p34 figure 7-1"),
        _rel("board", "Main Control Board", "controls", "solenoid", "Gas Solenoid Valve",
             "PC1 drives the gas solenoid GS1 (wires 9/10, RC2-4/RC2-8).",
             34, "gas solenoid GS1 wired to Process Control Board PC1 (wires 9/10, RC2-4/RC2-8)",
             "owner-manual p34 figure 7-1"),
        _rel("board", "Main Control Board", "controls", "root", "Millermatic 252",
             "PC1 controls the unit's weld output (6-5 remedy for low weld output is to check the main control board; PC1 is the process control board in Figure 7-1). No SCR1 component exists, so the control is recorded at the unit, not at the rectifier stage.",
             31, "Have Factory Authorized Service Agent check main control board",
             "owner-manual p31 section 6-5"),
        _rel("fan_circuit", "Fan-On-Demand Circuit", "enables", "fan_motor", "Fan Motor",
             "The fan-on-demand circuit enables the fan motor.",
             31, "Fan motor does not run. Have Factory Authorized Service Agent check fan-on-demand circuit.",
             "owner-manual p31 section 6-5"),
        _rel("fan_motor", "Fan Motor", "drives", "cooling_fan", "Cooling Fan",
             "The fan motor drives the cooling fan.",
             29, "wait for unit to cool allowing fan motor to run",
             "owner-manual p29 section 6-2"),
        _rel("spool", "Wire Spool", "supplies", "rolls", "Wire Feed Rolls",
             "The wire spool supplies wire to the feed rolls.",
             20, "wire is pulled from the spool through the rolls",
             "owner-manual p20 section 4-14"),
        _rel("drive_motor", "Drive Motor", "drives", "rolls", "Wire Feed Rolls",
             "The drive motor drives the feed rolls.",
             44, "Wire feed motor operates, but wire does not feed",
             "owner-manual p44 section 8-17"),
        _rel("rolls", "Wire Feed Rolls", "feeds", "guide", "Wire Guide",
             "The feed rolls feed wire into the wire guide.",
             30, "drive roll groove lines up with wire guide",
             "owner-manual p30 section 6-4"),
        _rel("guide", "Wire Guide", "feeds", "cable_liner", "Cable Liner",
             "The wire guide feeds wire into the cable liner.",
             20, "Push wire thru guides into gun",
             "owner-manual p20 section 4-14"),
        _rel("cable_liner", "Cable Liner", "feeds", "gun", "MIG Gun",
             "The cable liner delivers wire to the MIG Gun.",
             20, "Push wire thru guides into gun",
             "owner-manual p20 section 4-14"),
        _rel("gun", "MIG Gun", "feeds", "tip", "Contact Tip",
             "The MIG Gun delivers wire to the Contact Tip.",
             20, "Press gun trigger until wire comes out of gun",
             "owner-manual p20 section 4-14"),
        _rel("root", "Millermatic 252", "supplies", "weld_terminal", "Weld Output Terminal",
             "The unit supplies weld current to the weld output terminal (wire 46 POS).",
             13, "Slide weld cable terminal onto weld output terminal",
             "owner-manual p13 section 4-4"),
        _rel("weld_terminal", "Weld Output Terminal", "supplies", "drive_housing", "drive housing",
             "The weld output terminal supplies the motor drive housing.",
             35, "wire 46 POS terminates at MOTOR DRIVE HOUSING",
             "owner-manual p35 figure 7-1"),
        _rel("drive_housing", "drive housing", "supplies", "gun", "MIG Gun",
             "The drive housing supplies weld current to the MIG Gun.",
             44, "Gun end not inserted into drive housing properly",
             "owner-manual p44 section 8-17"),
        _rel("gun", "MIG Gun", "supplies", "tip", "Contact Tip",
             "The MIG Gun carries the welding current to the Contact Tip.",
             31, "No Weld Output; wire feeds. Replace contact tip",
             "owner-manual p31 section 6-5"),
        _rel("root", "Millermatic 252", "supplies", "work_cable", "work cable",
             "The unit supplies the work cable (negative output terminal).",
             13, "Connect cable to terminal and cover connection with boot",
             "owner-manual p13 section 4-5"),
        _rel("work_cable", "work cable", "supplies", "work_clamp", "Work Clamp",
             "The work cable supplies the work clamp.",
             13, "Connect cable to terminal and cover connection with boot",
             "owner-manual p13 section 4-5"),
        _rel("work_clamp", "Work Clamp", "returns", "workpiece", "workpiece",
             "The work clamp returns current through the workpiece.",
             36, "Work Clamp -> Workpiece in the process diagram",
             "owner-manual p36 section 8-1"),
        _rel("cylinder", "Gas Cylinder", "supplies", "regulator", "Regulator/Flowmeter",
             "The gas cylinder supplies the regulator/flowmeter.",
             36, "Shielding Gas -> Regulator/Flowmeter",
             "owner-manual p36 section 8-1"),
        _rel("regulator", "Regulator/Flowmeter", "supplies", "feeder_source", "Wire Feeder/Power Source",
             "The regulator supplies gas to the wire feeder.",
             44, "Check gas hose between flowmeter and wire feeder",
             "owner-manual p44 section 8-17"),
        _rel("feeder_source", "Wire Feeder/Power Source", "supplies", "solenoid", "Gas Solenoid Valve",
             "The wire feeder supplies gas to the solenoid valve.",
             26, "gas will shut off after 1 minute",
             "owner-manual p26 section 5-3"),
        _rel("solenoid", "Gas Solenoid Valve", "supplies", "gun", "MIG Gun",
             "The gas solenoid valve supplies shielding gas to the MIG Gun.",
             44, "Gas solenoid valve not operating",
             "owner-manual p44 section 8-17"),
        _rel("gun", "MIG Gun", "supplies", "nozzle", "Gas Nozzle",
             "The MIG Gun supplies shielding gas to the gas nozzle.",
             44, "Gas nozzle plugged. Clean or replace gas nozzle.",
             "owner-manual p44 section 8-17"),
    ]
    states = [
        # Nominal operating points for the unmodelled inputs (the healthy
        # machine): power on, trigger held, spool loaded, bottle full,
        # gas on. These are inputs, not behaviour claims. Link-fed
        # fields are NOT stated here — the links set them.
        MachineState(entity_id=IDS["root"], name="weld_output", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(26, "Voltmeter displays actual weld voltage when an arc is established",
                                         "owner-manual p26 section 5-2")]),
        MachineState(entity_id=IDS["receptacle"], name="power_out", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(19, "Receptacle [NEMA Type 6-50R]",
                                         "owner-manual p19 section 4-13")]),
        MachineState(entity_id=IDS["input_power"], name="power_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(19, "Connect unit to proper input voltage",
                                         "owner-manual p19 section 4-13")]),
        MachineState(entity_id=IDS["disconnect"], name="coil_in", value="high",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(19, "Remove lockout/tagout device, and place switch in the On position",
                                         "owner-manual p19 section 4-13")]),
        MachineState(entity_id=IDS["disconnect"], name="state", value="on",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(19, "Remove lockout/tagout device, and place switch in the On position",
                                         "owner-manual p19 section 4-13")]),
        MachineState(entity_id=IDS["breaker"], name="coil_in", value="high",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(19, "Disconnect Device",
                                         "owner-manual p19 section 4-13")]),
        MachineState(entity_id=IDS["breaker"], name="power_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(19, "Disconnect Device",
                                         "owner-manual p19 section 4-13")]),
        MachineState(entity_id=IDS["breaker"], name="state", value="closed",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(19, "Disconnect Device",
                                         "owner-manual p19 section 4-13")]),
        MachineState(entity_id=IDS["power_switch"], name="coil_in", value="high",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(26, "Both meters display 888 at unit power up",
                                         "owner-manual p26 section 5-2")]),
        MachineState(entity_id=IDS["drive_motor"], name="enable_in", value="high",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(34, "drive motor M wired to Process Control Board PC1",
                                         "owner-manual p34 figure 7-1")]),
        MachineState(entity_id=IDS["fan_circuit"], name="coil_in", value="high",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(31, "Fan motor does not run. Have Factory Authorized Service Agent check fan-on-demand circuit.",
                                         "owner-manual p31 section 6-5")]),
        MachineState(entity_id=IDS["fan_circuit"], name="power_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(31, "Fan motor does not run. Have Factory Authorized Service Agent check fan-on-demand circuit.",
                                         "owner-manual p31 section 6-5")]),
        MachineState(entity_id=IDS["spool"], name="material_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(20, "Wire Spool",
                                         "owner-manual p20 section 4-14")]),
        MachineState(entity_id=IDS["spool"], name="material_out", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(20, "Wire Spool",
                                         "owner-manual p20 section 4-14")]),
        MachineState(entity_id=IDS["spool"], name="brake_pressure", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Wire spool brake pressure too high",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["rolls"], name="wire_speed", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(26, "The wire feed speed meter always displays preset wire feed speed (IPM)",
                                         "owner-manual p26 section 5-2")]),
        MachineState(entity_id=IDS["guide"], name="energy_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(30, "drive roll groove lines up with wire guide",
                                         "owner-manual p30 section 6-4")]),
        MachineState(entity_id=IDS["guide"], name="gas_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(30, "drive roll groove lines up with wire guide",
                                         "owner-manual p30 section 6-4")]),
        MachineState(entity_id=IDS["cable_liner"], name="energy_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Check size of contact tip and cable liner, replace if necessary",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["cable_liner"], name="gas_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Check size of contact tip and cable liner, replace if necessary",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["gun_liner"], name="energy_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Dirty or damaged (kinked) liner",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["gun_liner"], name="gas_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Dirty or damaged (kinked) liner",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["tip"], name="gas_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Check size of contact tip and cable liner",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["weld_terminal"], name="energy_out", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(13, "Slide weld cable terminal onto weld output terminal",
                                         "owner-manual p13 section 4-4")]),
        MachineState(entity_id=IDS["drive_housing"], name="energy_out", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(35, "wire 46 POS terminates at MOTOR DRIVE HOUSING",
                                         "owner-manual p35 figure 7-1")]),
        MachineState(entity_id=IDS["work_cable"], name="energy_out", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(13, "Connect cable to terminal and cover connection with boot",
                                         "owner-manual p13 section 4-5")]),
        MachineState(entity_id=IDS["work_clamp"], name="material_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(13, "Connect work clamp to get good metal to metal contact",
                                         "owner-manual p13 section 4-5")]),
        MachineState(entity_id=IDS["work_clamp"], name="gas_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(13, "Connect work clamp to get good metal to metal contact",
                                         "owner-manual p13 section 4-5")]),
        MachineState(entity_id=IDS["cylinder"], name="material_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Gas cylinder empty",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["regulator"], name="control_in", value="high",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Open gas valve at cylinder and adjust flow rate",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["feeder_source"], name="material_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Check gas hose between flowmeter and wire feeder",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["feeder_source"], name="energy_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Check gas hose between flowmeter and wire feeder",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["solenoid"], name="control_in", value="high",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(34, "gas solenoid GS1 wired to Process Control Board PC1",
                                         "owner-manual p34 figure 7-1")]),
        MachineState(entity_id=IDS["nozzle"], name="material_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Gas nozzle plugged. Clean or replace gas nozzle.",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["nozzle"], name="energy_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Gas nozzle plugged. Clean or replace gas nozzle.",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["hose"], name="material_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Restriction in gas line.",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["hose"], name="energy_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Restriction in gas line.",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["hose"], name="gas_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(44, "Restriction in gas line.",
                                         "owner-manual p44 section 8-17")]),
        MachineState(entity_id=IDS["thermistor"], name="power_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(29, "Thermistor T in SCR1 protects the unit",
                                         "owner-manual p29 section 6-2")]),
        MachineState(entity_id=IDS["thermistor"], name="enable_in", value="high",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(29, "Thermistor T in SCR1 protects the unit",
                                         "owner-manual p29 section 6-2")]),
        MachineState(entity_id=IDS["trigger"], name="coil_in", value="high",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(17, "Press and hold the Trigger to feed the wire",
                                         "owner-manual p17 section 5-1")]),
        MachineState(entity_id=IDS["trigger"], name="power_in", value="normal",
                     source_ids=[_MANUAL],
                     evidence=[_evidence(17, "Press and hold the Trigger to feed the wire",
                                         "owner-manual p17 section 5-1")]),
    ]
    quantities = [
        # Storage level is required_for_signature, so it must be bound
        # by a quantity (states do not count as binding evidence).
        # Healthy-state level: the bottle is full.
        MachineQuantity(id="quantity:cylinder:level", entity_id=IDS["cylinder"],
                        name="level", value="normal", unit=None,
                        source_kind="setup",
                        evidence=[_evidence(44, "Gas cylinder (full in the healthy machine)",
                                            "owner-manual p44 section 8-17")]),
        # Primary voltage on the Input Power component itself (the §8
        # same-quantity rule: this quantity measures the input voltage
        # on this component, so it is evidence for the source
        # input_voltage parameter).
        MachineQuantity(id="quantity:input-power:input-voltage",
                        entity_id=IDS["input_power"],
                        name="input_voltage", value="normal", unit=None,
                        source_kind="spec",
                        evidence=[_evidence(19, "Connect unit to proper input voltage",
                                            "owner-manual p19 section 4-13")]),
    ]
    return UniversalMachineModel(
        entities=entities, relations=relations, ports=ports,
        quantities=quantities, states=states, failure_modes=[],
        simulation_rules=[],
        evidence=[_evidence(31, "No weld output; wire does not feed",
                            "owner-manual p31 section 6-5")],
    )


def observable_paths(definition: Any) -> dict[str, str]:
    """Port-qualified observable mapping for the Miller proof twin.

    The 7 reviewed target paths from ``families/miller/
    observable_paths.json``. ``gas_flow@gun`` reads the gas nozzle's
    gas_out — the nozzle is the gun assembly's outlet (reviewer
    decision 1 in the module docstring). The other 3 ports
    (meter_display, weld_quality, arc) are explicitly unmodelled.
    """
    return {
        "weld_output": f"{IDS['root']}.weld_output",
        "wire_out@tip": f"{IDS['tip']}.material_out",
        "wire_out@feeder": f"{IDS['rolls']}.material_out",
        "motor_motion": f"{IDS['drive_motor']}.motion_out",
        "fan": f"{IDS['fan_motor']}.motion_out",
        "wire_speed": f"{IDS['rolls']}.wire_speed",
        "gas_flow@gun": f"{IDS['nozzle']}.gas_out",
    }


def build_test_models(definition: Any) -> dict[str, Callable[[dict[str, Any]], Any]]:
    """Test-outcome models for the Miller oracle rows.

    Each model reads twin state after the fault injection and returns
    the predicted test outcome. Only tests that read twin state are
    modelled: the nine tests whose expected value is constant in every
    oracle row AND which name no twin component (jumper_link_check,
    panel_settings_check, voltage_setting_check, stickout_check,
    wire_clean_check, workpiece_clean_check, gas_type_check,
    wire_feed_speed_check, gas_valve_check) are left unmodelled on
    purpose — the oracle records them as gaps rather than guessing.
    """
    def _comp(context: dict[str, Any], component_id: str) -> dict[str, Any]:
        return (context.get("state") or {}).get("components", {}).get(component_id, {}) or {}

    def _fault(context: dict[str, Any], component_id: str) -> Any:
        return _comp(context, component_id).get("fault")

    def board_check(context: dict[str, Any]) -> Any:
        return "faulty" if _fault(context, IDS["board"]) not in ("none", None) else "ok"

    def breaker_check(context: dict[str, Any]) -> Any:
        # 27 Nov 2026: the miller-02 injection sets fault='tripped' (the
        # switch archetype's input channel); r-tripped then sets state
        # 'open', so the check reads the fault, not the state.
        comp = _comp(context, IDS["breaker"])
        return "tripped" if comp.get("fault") == "tripped" or comp.get("state") == "tripped" else "ok"

    def disconnect_check(context: dict[str, Any]) -> Any:
        # 27 Nov 2026: the miller-01 injection sets fault='stuck_open';
        # r-stuck-open sets state 'stuck_open'. State 'open' (the
        # power-absent row) still reads 'on': the switch itself is closed,
        # power just never arrived (miller-02 expects 'on').
        comp = _comp(context, IDS["disconnect"])
        return "off" if comp.get("state") in ("off", "stuck_open") or comp.get("fault") == "stuck_open" else "on"

    def power_cycle_check(context: dict[str, Any]) -> Any:
        # miller-04 only: HL.P 001 survives a power cycle (6-5 p31:
        # 'Turn power switch off and back on, if HL.P 001 appears on
        # meters again, have Factory Authorized Service Agent check
        # unit'). Every other row carrying this test expects
        # 'not_applicable'.
        return "persists" if _fault(context, IDS["board"]) == "HL.P 001" else "not_applicable"

    def thermal_check(context: dict[str, Any]) -> Any:
        return "tripped" if _fault(context, IDS["thermistor"]) == "overheating" else "ok"

    def power_switch_check(context: dict[str, Any]) -> Any:
        return "faulty" if _fault(context, IDS["power_switch"]) not in ("none", None) else "ok"

    def trigger_check(context: dict[str, Any]) -> Any:
        return {"loose": "loose", "shorted": "faulty", "faulty": "faulty"}.get(
            _fault(context, IDS["trigger"]), "ok")

    def input_voltage_check(context: dict[str, Any]) -> Any:
        return _comp(context, IDS["input_power"]).get("input_voltage")

    def tension_check(context: dict[str, Any]) -> Any:
        tension = _comp(context, IDS["rolls"]).get("tension")
        return tension if tension in ("low", "high") else "ok"

    def drive_roll_check(context: dict[str, Any]) -> Any:
        return "wrong_size" if _comp(context, IDS["rolls"]).get("groove_matches") is False else "correct"

    def liner_tip_check(context: dict[str, Any]) -> Any:
        return "clogged" if _fault(context, IDS["gun_liner"]) == "clogged" else "clear"

    def liner_check(context: dict[str, Any]) -> Any:
        if _fault(context, IDS["gun_liner"]) == "damaged":
            return "damaged"
        if _comp(context, IDS["cable_liner"]).get("size_matches") is False:
            return "wrong_size"
        return "clear"

    def liner_tip_size_check(context: dict[str, Any]) -> Any:
        return "wrong_size" if _comp(context, IDS["cable_liner"]).get("size_matches") is False else "correct"

    def spool_brake_check(context: dict[str, Any]) -> Any:
        return "too_high" if _comp(context, IDS["spool"]).get("brake_pressure") == "high" else "ok"

    def gun_restriction_check(context: dict[str, Any]) -> Any:
        return "restricted" if _fault(context, IDS["gun"]) == "restricted" else "clear"

    def connector_seated_check(context: dict[str, Any]) -> Any:
        return "no" if _comp(context, IDS["gun"]).get("connector_seated") is False else "yes"

    def cable_connection_check(context: dict[str, Any]) -> Any:
        return "loose" if _fault(context, IDS["gun"]) == "loose" else "tight"

    def gun_condition_check(context: dict[str, Any]) -> Any:
        return "damaged" if _fault(context, IDS["gun"]) == "damaged" else "ok"

    def bottle_level_check(context: dict[str, Any]) -> Any:
        # 27 Nov 2026: the miller-52 injection sets level='empty' (the
        # storage parameter, as in OMNIPRO); the s-level-empty row reads it.
        return "empty" if _comp(context, IDS["cylinder"]).get("level") == "empty" else "ok"

    def gas_line_check(context: dict[str, Any]) -> Any:
        return "restricted" if _fault(context, IDS["hose"]) == "restricted" else "clear"

    def nozzle_check(context: dict[str, Any]) -> Any:
        return "plugged" if _fault(context, IDS["nozzle"]) == "plugged" else "clear"

    def solenoid_check(context: dict[str, Any]) -> Any:
        return "faulty" if _fault(context, IDS["solenoid"]) in ("faulty", "wiring_fault") else "ok"

    def ground_check(context: dict[str, Any]) -> Any:
        return "poor" if _fault(context, IDS["work_clamp"]) == "poor_connection" else "good"

    def tip_condition_check(context: dict[str, Any]) -> Any:
        return "worn" if _fault(context, IDS["tip"]) == "worn" else "ok"

    def fan_circuit_check(context: dict[str, Any]) -> Any:
        return "faulty" if _fault(context, IDS["fan_circuit"]) not in ("none", None) else "ok"

    def gas_flow_check(context: dict[str, Any]) -> Any:
        return "low" if _comp(context, IDS["gun"]).get("gas_flow") == "low" else "ok"

    return {
        "board_check": board_check,
        "breaker_check": breaker_check,
        "disconnect_check": disconnect_check,
        "power_cycle_check": power_cycle_check,
        "thermal_check": thermal_check,
        "power_switch_check": power_switch_check,
        "trigger_check": trigger_check,
        "input_voltage_check": input_voltage_check,
        "tension_check": tension_check,
        "drive_roll_check": drive_roll_check,
        "liner_tip_check": liner_tip_check,
        "liner_check": liner_check,
        "liner_tip_size_check": liner_tip_size_check,
        "spool_brake_check": spool_brake_check,
        "gun_restriction_check": gun_restriction_check,
        "connector_seated_check": connector_seated_check,
        "cable_connection_check": cable_connection_check,
        "gun_condition_check": gun_condition_check,
        "bottle_level_check": bottle_level_check,
        "gas_line_check": gas_line_check,
        "nozzle_check": nozzle_check,
        "solenoid_check": solenoid_check,
        "ground_check": ground_check,
        "tip_condition_check": tip_condition_check,
        "fan_circuit_check": fan_circuit_check,
        "gas_flow_check": gas_flow_check,
    }

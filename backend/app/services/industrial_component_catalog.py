"""Vendor-neutral industrial profiles. Interfaces and controls are design prompts, not device guarantees."""

from functools import lru_cache

from app.schemas.component_profile import ComponentProfileDefinition

# id, name, model kind, function. Capabilities and supported protocols must be established per instance.
GROUPS = {
    "Control and I/O": [
        ("modular-plc", "Modular PLC", "plc", "modular machine sequencing and interlocks"),
        ("compact-plc", "Compact PLC", "plc", "embedded machine control"),
        ("pac", "Programmable automation controller", "plc", "combined logic and process control"),
        ("rtu", "Remote terminal unit", "plc", "remote telemetry and supervisory commands"),
        (
            "dcs-controller",
            "DCS process controller",
            "plc",
            "continuous process loops and setpoints",
        ),
        ("cnc-controller", "CNC controller", "plc", "programmed machine-tool motion"),
        (
            "motion-controller",
            "Motion controller",
            "plc",
            "coordinated axes and trajectory execution",
        ),
        (
            "robot-controller",
            "Robot controller",
            "plc",
            "robot programs, tool coordinates and motion",
        ),
        ("remote-io", "Remote I/O station", "plc", "distributed sensor and actuator signals"),
        (
            "io-link-master",
            "IO-Link master",
            "network",
            "sensor/actuator parameterization and aggregation",
        ),
        ("fieldbus-master", "Fieldbus master", "network", "cyclic field device communication"),
        (
            "embedded-controller",
            "Embedded equipment controller",
            "plc",
            "equipment-specific firmware and control logic",
        ),
    ],
    "Sensors and instrumentation": [
        ("proximity", "Proximity sensor", "sensor", "object presence and position detection"),
        ("photoelectric", "Photoelectric sensor", "sensor", "optical object detection"),
        ("encoder", "Rotary / linear encoder", "sensor", "position and speed feedback"),
        ("rfid", "RFID reader", "sensor", "tag identification and production tracking"),
        ("barcode", "Barcode / QR reader", "sensor", "item identification and routing"),
        ("vision-camera", "Industrial vision camera", "sensor", "image acquisition and inspection"),
        ("pressure", "Pressure transmitter", "sensor", "process pressure measurement"),
        ("temperature", "Temperature transmitter", "sensor", "process temperature measurement"),
        ("flow", "Flow meter", "sensor", "fluid or gas throughput measurement"),
        ("level", "Level transmitter", "sensor", "tank and silo level measurement"),
        (
            "load-cell",
            "Load cell / weighing terminal",
            "sensor",
            "mass measurement and dosing feedback",
        ),
        ("vibration", "Vibration monitor", "sensor", "rotating-equipment condition monitoring"),
        (
            "gas-detector",
            "Gas detection instrument",
            "sensor",
            "gas concentration and alarm inputs",
        ),
        (
            "analyzer",
            "Process analytical instrument",
            "sensor",
            "chemical or material quality measurements",
        ),
        (
            "environmental",
            "Environmental sensor hub",
            "sensor",
            "distributed environmental measurements",
        ),
    ],
    "Motion and robotics": [
        ("vfd", "Variable-frequency drive", "drive", "motor speed, torque and direction"),
        ("servo-drive", "Servo drive", "drive", "closed-loop axis positioning and torque"),
        ("stepper-drive", "Stepper drive", "drive", "incremental positioning"),
        (
            "motor-starter",
            "Intelligent motor starter",
            "drive",
            "motor start/stop and protection settings",
        ),
        ("electric-actuator", "Electric linear actuator", "actuator", "linear movement and force"),
        ("pneumatic", "Pneumatic valve island", "actuator", "distributed pneumatic actuation"),
        (
            "hydraulic",
            "Electrohydraulic actuator",
            "actuator",
            "hydraulic motion and pressure control",
        ),
        (
            "robot-arm",
            "Industrial robot arm",
            "actuator",
            "automated manipulation of parts and tools",
        ),
        ("cobot", "Collaborative robot", "actuator", "programmed interaction in shared workspaces"),
        ("amr", "Autonomous mobile robot", "actuator", "navigation and material transport"),
        ("gripper", "Intelligent gripper", "actuator", "part gripping and force feedback"),
        ("gantry", "Gantry system", "actuator", "coordinated material positioning"),
    ],
    "Safety and protection": [
        ("safety-plc", "Safety PLC", "safety", "programmable protective functions"),
        ("safety-relay", "Safety relay", "safety", "protective circuit evaluation"),
        ("light-curtain", "Safety light curtain", "safety", "protective field interruption"),
        ("safety-scanner", "Safety laser scanner", "safety", "protective zone monitoring"),
        ("guard-interlock", "Guard interlock", "safety", "guard state and access interlocking"),
        (
            "emergency-stop",
            "Emergency-stop circuit",
            "safety",
            "operator-initiated protective stop",
        ),
        (
            "safe-motion",
            "Safe motion / STO module",
            "safety",
            "drive-related protective motion functions",
        ),
        (
            "burner-management",
            "Burner management system",
            "safety",
            "combustion sequencing and shutdown",
        ),
        ("sis", "Safety instrumented system", "safety", "process trip and protective functions"),
    ],
    "Industrial networking": [
        (
            "managed-switch",
            "Managed industrial switch",
            "network",
            "industrial network switching and segmentation",
        ),
        ("firewall", "Industrial firewall", "network", "zone/conduit traffic enforcement"),
        (
            "industrial-router",
            "Industrial router",
            "network",
            "routing between industrial networks",
        ),
        (
            "wireless-ap",
            "Industrial wireless access point",
            "network",
            "wireless industrial access",
        ),
        ("cellular-router", "Cellular / WAN gateway", "network", "remote wide-area connectivity"),
        (
            "protocol-gateway",
            "Protocol conversion gateway",
            "network",
            "translation across trust and protocol domains",
        ),
        (
            "serial-gateway",
            "Serial-to-Ethernet gateway",
            "network",
            "network access to serial equipment",
        ),
        ("remote-access", "Remote-access gateway", "network", "supplier and maintenance sessions"),
        ("data-diode", "Unidirectional gateway", "network", "direction-constrained data exchange"),
        (
            "jump-host",
            "Maintenance jump host",
            "computer",
            "brokered engineering and maintenance access",
        ),
        (
            "network-monitor",
            "Industrial network monitor",
            "network",
            "traffic visibility and security monitoring",
        ),
        (
            "time-gateway",
            "Industrial time gateway",
            "network",
            "time distribution across network domains",
        ),
    ],
    "Computing and operator systems": [
        ("panel-hmi", "Panel HMI", "computer", "operator visualization and commands"),
        ("scada-station", "SCADA workstation", "computer", "supervisory control and alarming"),
        (
            "engineering-station",
            "Engineering workstation",
            "computer",
            "logic, configuration and firmware changes",
        ),
        (
            "maintenance-laptop",
            "Maintenance laptop",
            "computer",
            "portable privileged service access",
        ),
        (
            "edge-ipc",
            "Industrial edge computer",
            "computer",
            "local application and analytics hosting",
        ),
        (
            "vision-ipc",
            "Vision processing computer",
            "computer",
            "image analysis and inspection decisions",
        ),
        ("thin-client", "Industrial thin client", "computer", "remote operator sessions"),
        ("industrial-tablet", "Industrial tablet", "computer", "mobile operation and maintenance"),
        ("data-logger", "Industrial data logger", "computer", "measurement capture and retention"),
        (
            "print-terminal",
            "Label / production terminal",
            "computer",
            "production identification and labeling",
        ),
    ],
    "Software and data services": [
        (
            "plc-runtime",
            "PLC software runtime",
            "software",
            "execution of machine logic on a computing platform",
        ),
        ("scada-server", "SCADA server", "software", "central supervisory control and alarms"),
        (
            "mes",
            "Manufacturing execution system",
            "software",
            "orders, recipes and production execution",
        ),
        ("wms", "Warehouse management system", "software", "inventory and routing instructions"),
        (
            "historian",
            "Process historian",
            "datastore",
            "industrial time-series retention and reporting",
        ),
        ("opc-ua", "OPC UA service", "service", "industrial information and command exchange"),
        ("mqtt", "MQTT broker", "service", "publish/subscribe messaging"),
        (
            "api-gateway",
            "Industrial API gateway",
            "service",
            "application interface exposure and mediation",
        ),
        (
            "industrial-database",
            "Industrial database",
            "datastore",
            "recipes, configuration and production data",
        ),
        (
            "identity",
            "Identity / directory service",
            "identity",
            "authentication and role assignment",
        ),
        ("pki", "PKI / certificate service", "identity", "device trust and certificate lifecycle"),
        (
            "update-server",
            "Software update server",
            "service",
            "firmware and software package distribution",
        ),
        (
            "backup-server",
            "Industrial backup service",
            "service",
            "configuration and data restoration",
        ),
        (
            "container-platform",
            "Edge container platform",
            "software",
            "deployment and isolation of edge workloads",
        ),
        (
            "cloud-analytics",
            "Cloud analytics service",
            "external",
            "off-site operational data analysis",
        ),
        (
            "ntp-service",
            "Time synchronization service",
            "service",
            "clock synchronization and event ordering",
        ),
    ],
    "Process equipment and utilities": [
        ("pump", "Pump controller", "plc", "fluid transport and operating limits"),
        (
            "control-valve",
            "Smart control valve / positioner",
            "actuator",
            "flow and pressure regulation",
        ),
        ("compressor", "Compressor controller", "plc", "compressed air or gas production"),
        ("chiller", "Chiller controller", "plc", "process cooling and temperature regulation"),
        ("boiler", "Boiler controller", "plc", "steam and heat generation"),
        (
            "furnace",
            "Industrial furnace controller",
            "plc",
            "thermal processing and temperature profiles",
        ),
        ("dosing", "Dosing / dispensing skid", "plc", "controlled addition of process materials"),
        (
            "filtration",
            "Filtration / treatment skid",
            "plc",
            "fluid treatment and regeneration sequences",
        ),
        (
            "agitator",
            "Mixer / agitator controller",
            "plc",
            "mixing sequences and rotational limits",
        ),
        (
            "water-station",
            "Water / wastewater station",
            "plc",
            "remote treatment and pumping operation",
        ),
    ],
    "Energy and electrical systems": [
        (
            "energy-meter",
            "Energy / power-quality meter",
            "sensor",
            "electrical measurements and power-quality data",
        ),
        (
            "protection-relay",
            "Electrical protection relay",
            "safety",
            "electrical protection and trip settings",
        ),
        ("substation-ied", "Substation IED", "plc", "substation control and electrical status"),
        ("inverter", "Power inverter", "power", "power conversion and grid interaction"),
        (
            "battery-bms",
            "Battery management system",
            "plc",
            "battery limits, balancing and protection inputs",
        ),
        (
            "solar-controller",
            "Solar / renewable controller",
            "plc",
            "renewable generation setpoints",
        ),
        ("turbine", "Turbine controller", "plc", "generation or rotating-machinery operation"),
        ("ups", "Uninterruptible power supply", "power", "power continuity and shutdown behavior"),
        (
            "pdu",
            "Managed power distribution unit",
            "power",
            "remote switching and power distribution",
        ),
        (
            "generator",
            "Generator / transfer controller",
            "plc",
            "backup generation and supply transfer",
        ),
        (
            "ev-charger",
            "Industrial EV charging station",
            "power",
            "controlled charging and energy metering",
        ),
        ("microgrid", "Microgrid controller", "plc", "coordination of distributed energy assets"),
    ],
    "Buildings and infrastructure": [
        (
            "bms-controller",
            "Building automation controller",
            "plc",
            "building equipment schedules and setpoints",
        ),
        ("hvac", "HVAC / air handling controller", "plc", "air handling and environmental control"),
        (
            "access-control",
            "Physical access controller",
            "plc",
            "door access and credential decisions",
        ),
        ("video", "Industrial video system", "sensor", "visual monitoring and incident evidence"),
        ("fire-panel", "Fire / alarm panel", "safety", "alarm signaling and protective interfaces"),
        ("elevator", "Elevator / lift controller", "plc", "vertical transport commands and status"),
        (
            "lighting",
            "Lighting controller",
            "plc",
            "lighting schedules and occupancy-related control",
        ),
        (
            "building-gateway",
            "Building protocol gateway",
            "network",
            "building-to-enterprise data exchange",
        ),
    ],
    "Production and logistics": [
        (
            "conveyor",
            "Conveyor controller",
            "plc",
            "material flow, accumulation and restart sequencing",
        ),
        (
            "sorter",
            "Sorting station controller",
            "plc",
            "sensor-driven routing and diverter timing",
        ),
        ("packaging", "Packaging machine", "plc", "packaging recipes and machine sequences"),
        ("palletizer", "Palletizer / depalletizer", "actuator", "programmed load handling"),
        (
            "inspection",
            "Automated inspection station",
            "software",
            "quality decisions and reject handling",
        ),
        (
            "test-bench",
            "Industrial test bench",
            "plc",
            "test programs, limits and result integrity",
        ),
        (
            "additive",
            "Industrial additive manufacturing",
            "plc",
            "build files and process execution",
        ),
        ("welding", "Welding controller", "plc", "weld programs and energy parameters"),
        ("crane", "Crane / hoist controller", "plc", "load movement and operating limits"),
        ("dock", "Loading dock controller", "plc", "dock equipment and interlocking sequences"),
        (
            "weighbridge",
            "Weighbridge system",
            "sensor",
            "vehicle/load measurement and transaction records",
        ),
        (
            "warehouse-control",
            "Warehouse control system",
            "software",
            "coordination of material handling equipment",
        ),
    ],
    "People and external dependencies": [
        ("operator", "Machine operator", "operator", "local commands and alarm response"),
        (
            "maintenance-team",
            "Maintenance engineer",
            "operator",
            "privileged engineering and service tasks",
        ),
        (
            "supplier-service",
            "OEM remote support service",
            "external",
            "external privileged maintenance",
        ),
        (
            "external-update",
            "Supplier update channel",
            "external",
            "external software and firmware packages",
        ),
        (
            "enterprise-erp",
            "Enterprise ERP interface",
            "external",
            "business orders and master data exchange",
        ),
        (
            "external-identity",
            "External identity provider",
            "external",
            "external identities and access decisions",
        ),
    ],
}

# Category-specific assessment prompts complement architecture analysis.
GUIDANCE = {
    "Control and I/O": (
        "Unauthorized logic or setpoint changes",
        "an untrusted engineering or runtime peer changes logic, I/O mapping or setpoints",
        "Separate programming from runtime privileges; constrain commands and verify safe communication-loss and restart behavior.",
    ),
    "Sensors and instrumentation": (
        "Misleading or stale measurements",
        "forged, replayed, stale or incorrectly parameterized measurements drive incorrect process decisions",
        "Assess freshness, plausibility, calibration, signal disagreement and fault handling in the complete control loop.",
    ),
    "Motion and robotics": (
        "Unsafe motion through legitimate command abuse",
        "malicious commands, trajectories or parameter changes cause unexpected force, speed or movement",
        "Verify local motion limits, protective independence, operating modes and safe restart with the actual machinery.",
    ),
    "Safety and protection": (
        "Compromise of protective functions",
        "shared engineering access, configuration changes or common dependencies undermine protective behavior",
        "Link the machine/process hazard analysis; verify protective independence and behavior under cyber-induced faults.",
    ),
    "Industrial networking": (
        "Trust boundary bypass",
        "misconfigured routing, forwarding, management or protocol translation enables unintended cross-zone access",
        "Specify allowed traffic, secure management and fail behavior; verify paths and enforcement instead of relying on labels.",
    ),
    "Computing and operator systems": (
        "Privileged host compromise",
        "malware, local privileges or removable media expose hosted applications, credentials or control access",
        "Harden the platform, restrict engineering access and bridging, and test recovery and least-privilege separation.",
    ),
    "Software and data services": (
        "Untrusted application data or privileges",
        "abused identities, APIs, recipes or stored data influence system decisions beyond intended authority",
        "Validate inputs and authorization, separate service roles, protect sensitive data and verify dependency failure behavior.",
    ),
    "Process equipment and utilities": (
        "Manipulated process operation",
        "setpoint, sequence or measurement manipulation leads to incorrect operating conditions",
        "Assess process limits, independent protection, operator visibility and recovery across the real equipment dependencies.",
    ),
    "Energy and electrical systems": (
        "Manipulated power or protection behavior",
        "unauthorized settings or commands disrupt electrical supply, protection or energy coordination",
        "Assess operating limits and electrical protection; verify management access, common power dependencies and safe recovery.",
    ),
    "Buildings and infrastructure": (
        "Physical effects from digital control",
        "abused access, schedules or setpoints affect physical access, environment or protective signaling",
        "Assess external connectivity, local overrides, privacy, protective interfaces and safe response to lost services.",
    ),
    "Production and logistics": (
        "Compromised recipes and sequencing",
        "valid but malicious job data, timing or coordination commands disrupt material handling or product correctness",
        "Verify job/recipe constraints, cross-machine coordination, interlocks, traceability and controlled restart.",
    ),
    "People and external dependencies": (
        "Abused external authority or unavailable dependency",
        "compromised accounts, supplier services or absent dependencies issue misleading requests or prevent response",
        "Bound external authority, verify requests locally, time-limit privileged access and define safe degraded operation.",
    ),
}


def _interfaces(kind):
    if kind == "operator":
        return [
            (
                "operation",
                "Local operation",
                "control",
                "out",
                "Confirm operator interface",
                "Commands, alarm response and mode changes",
            )
        ]
    process_kind = (
        "data"
        if kind in {"sensor", "datastore"}
        else "dependency"
        if kind == "power"
        else "control"
        if kind in {"plc", "drive", "actuator", "safety"}
        else "data"
    )
    return [
        (
            "process",
            "Process / application exchange",
            process_kind,
            "bidirectional",
            "Unknown",
            "Confirm process data, commands, timing, privileges and failure behavior",
        ),
        (
            "engineering",
            "Engineering / management",
            "management",
            "in",
            "Unknown",
            "Confirm configuration, programming, credentials and management access",
        ),
        (
            "updates",
            "Software / configuration update",
            "update",
            "in",
            "Unknown",
            "Confirm update origin, integrity, compatibility and recovery",
        ),
    ]


@lru_cache(maxsize=1)
def builtin_profiles():
    rows = []
    for category, devices in GROUPS.items():
        title, threat, mitigation = GUIDANCE[category]
        for slug, name, kind, purpose in devices:
            definition = ComponentProfileDefinition.model_validate(
                {
                    "properties": {"name": name, "kind": kind},
                    "tags": [category, kind, purpose],
                    "assumptions": [
                        f"The deployed configuration of {{component}} is suitable for {purpose}.",
                        "The actual interfaces, operating modes and trust boundaries are documented.",
                        "Protective functions and response to lost or misleading dependencies are assessed in the assembled system.",
                    ],
                    "interfaces": [
                        {
                            "key": key,
                            "name": label,
                            "kind": interface_kind,
                            "direction": direction,
                            "protocol": protocol,
                            "purpose": text,
                            "protection_requirements": "Establish required authorization, integrity/freshness, confidentiality and availability measures; verify actual device support.",
                        }
                        for key, label, interface_kind, direction, protocol, text in _interfaces(
                            kind
                        )
                    ],
                    "scenarios": [
                        {
                            "key": "integration",
                            "title": f"{title}: {{component}}",
                            "threat_scenario": f"When {{component}} performs {purpose}, {threat}. Assess entry conditions and system consequences.",
                            "mitigation_guidance": mitigation,
                        },
                        {
                            "key": "dependency",
                            "title": "Dependency failure and recovery: {component}",
                            "threat_scenario": f"Loss, delay or misleading behavior of {{component}} affects {purpose} and dependent assets during operation, maintenance or restart.",
                            "mitigation_guidance": "Identify dependent assets, common resources and acceptable degraded states. Test timeouts, coordinated recovery and restart.",
                        },
                        {
                            "key": "lifecycle",
                            "title": "Lifecycle and configuration integrity: {component}",
                            "threat_scenario": "An untrusted update, configuration change or unsupported version of {component} undermines expected system properties.",
                            "mitigation_guidance": "Identify version/support obligations, authorized changes, update integrity and compatibility; retain verification and recovery evidence.",
                        },
                    ],
                    "evidence_expectations": [
                        "Exact device/software version and deployed security configuration",
                        "Supplier security/integration guidance or proportionate alternative verification",
                        "System integration tests for relevant commands, failure and recovery behavior",
                        "Update/support commitments and appropriate protective-function evidence",
                    ],
                }
            )
            rows.append(
                {
                    "id": f"builtin:{slug}",
                    "family_id": f"builtin:{slug}",
                    "revision": 1,
                    "name": name,
                    "category": category,
                    "description": f"Reusable starting profile for {purpose}. Interface examples and assessment prompts require instance-level validation; no protection or approval is assumed.",
                    "definition": definition.model_dump(mode="json"),
                    "source": "builtin",
                    "status": "active",
                    "source_assessment_id": None,
                }
            )
    return tuple(rows)

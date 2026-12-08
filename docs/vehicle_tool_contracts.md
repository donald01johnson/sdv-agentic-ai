# SDV Vehicle Tool Contracts

**Project:** NVIDIA Agentic AI for Software-Defined Vehicles
**Phase:** 1
**Step:** 1.2C
**Status:** Prototype contract baseline

## 1. Purpose

This document defines the structured interfaces between the
NVIDIA Agentic AI system and the simulated vehicle services.

All vehicle operations must pass through:

1. Request schema validation
2. Independent safety policy evaluation
3. Vehicle service execution
4. State verification
5. Audit logging

The AI model must never directly modify vehicle state.

## 2. Supported Tools

### Tool 1: get_vehicle_status

**Purpose:** Retrieve selected vehicle telemetry.

**Input:**

```json
{
  "fields": [
    "battery_soc",
    "estimated_range_km"
  ]
}
```

**Allowed fields:**

- battery_soc
- estimated_range_km
- vehicle_speed_kmh
- vehicle_mode
- cabin_temperature
- target_temperature

**Validation:**

- At least one field is required.
- Unknown fields are rejected.
- Unexpected request parameters are rejected.

**Expected response:**

```json
{
  "battery_soc": 75.0,
  "estimated_range_km": 280.0
}
```

**Operation type:** Read-only.

---

### Tool 2: get_climate_state

**Purpose:** Retrieve cabin climate information.

**Input:**

```json
{
  "zone": "front"
}
```

**Validation:**

- Only the front climate zone is supported.

**Expected response:**

```json
{
  "cabin_temperature": 24.0,
  "target_temperature": 22.0,
  "hvac_enabled": true
}
```

**Operation type:** Read-only.

---

### Tool 3: set_cabin_temperature

**Purpose:** Request a new HVAC target temperature.

**Input:**

```json
{
  "zone": "front",
  "target_celsius": 23.0
}
```

**Validation:**

- Target temperature must be numeric.
- Boolean values are rejected.
- NaN and infinity are rejected.
- Allowed range: 16.0 to 28.0 degrees Celsius.
- Unknown climate zones are rejected.
- Unexpected parameters are rejected.

**Expected response:**

```json
{
  "success": true,
  "previous_target": 22.0,
  "new_target": 23.0,
  "message": "Climate target updated successfully."
}
```

**Operation type:** State-changing.

**Important:**

The target setpoint changes immediately in the simulator.
The actual cabin temperature is not dynamically simulated yet.

Additional policy checks, such as rate limiting and operating-state
restrictions, will be implemented in Phase 1, Step 1.4.

---

### Tool 4: get_diagnostic_summary

**Purpose:** Retrieve simulated diagnostic alerts.

**Input:**

```json
{
  "alert_id": null
}
```

**Validation:**

- Alert ID is optional.
- Maximum length: 64 characters.
- Empty identifiers are rejected.

**Current simulator response:**

```json
{
  "alert_count": 0,
  "alerts": []
}
```

**Operation type:** Read-only.

**Important:**

The current simulator supports retrieval of alert identifiers.
Human-readable diagnostic explanations will be implemented later.

---


**Reserved diagnostic identifiers:**

The following strings are rejected as alert identifiers,
regardless of capitalization or surrounding whitespace:

- `None`
- `null`
- `all`

To retrieve all active alerts, use JSON `null` or omit
the optional `alert_id` field.

The string `"None"` is not equivalent to JSON `null`.

This restriction was introduced after the Phase 2
Nemotron diagnostic evaluation revealed that a model
could generate a schema-valid but semantically incorrect
placeholder identifier.

### Tool 5: request_navigation_destination

**Purpose:** Store a requested navigation destination.

**Input:**

```json
{
  "destination": "Hyderabad Airport"
}
```

**Validation:**

- Destination must be a string.
- Empty destinations are rejected.
- Maximum length: 200 characters.
- Leading and trailing whitespace is removed.

**Expected response:**

```json
{
  "success": true,
  "requested_destination": "Hyderabad Airport",
  "navigation_active": false,
  "message": "Destination request stored."
}
```

**Operation type:** State-changing request.

**Important:**

This operation does not activate navigation.
Route activation requires a separate confirmation mechanism.

---

## 3. Safety Boundaries

The following functions are excluded from the agent tool registry:

- Steering
- Braking
- Throttle
- ADAS overrides
- Immobilizer control
- Firmware flashing
- Safety-critical actuator commands

The language model may propose a tool call, but it cannot
authorize its own execution.

## 4. Implementation Status

| Component | Status |
|---|---|
| Vehicle state model | Implemented |
| Vehicle state operations | Implemented |
| Pydantic request schemas | Implemented |
| Automated tests | 63 passed |
| FastAPI service | Pending |
| Independent policy engine | Pending |
| Command verification | Pending |
| Audit logging | Pending |
| NVIDIA agent integration | Pending |

## 5. Contract Decisions

- Climate temperature range: 16-28 degrees Celsius.
- Supported climate zone: front.
- Navigation requests do not activate routes.
- Unknown request fields are rejected.
- All values currently originate from a simulated vehicle.

These decisions form the initial prototype contract baseline.
Changes must be documented before implementation.

## 6. Known Limitations

- No dynamic HVAC temperature simulation.
- No battery consumption model.
- No physical vehicle integration.
- No independent policy engine yet.
- No persistent simulator state.
- No diagnostic knowledge retrieval.
- No agent-driven tool execution yet.

## 7. Next Development Step

Phase 1, Step 1.3:

Implement the FastAPI vehicle service using the validated
Pydantic schemas and the existing VehicleState class.

The independent safety policy engine will be integrated
before any agent-driven state-changing operation is permitted.

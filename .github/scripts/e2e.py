"""End-to-end test of the NetDaemon integration against a running Home Assistant.

Creates, updates, controls and removes entities on every platform through the
netdaemon services, the same way NetDaemon apps do, and checks the resulting states.

Usage: HA_TOKEN=<token> python3 e2e.py <home assistant url>
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

URL = sys.argv[1].rstrip("/")
TOKEN = os.environ["HA_TOKEN"]
failures = []


def request(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        URL + path,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return response.status, json.loads(response.read() or b"null")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()[:200]


def call(domain, service, data):
    status, _ = request("POST", f"/api/services/{domain}/{service}", data)
    time.sleep(1)
    return status


def state(entity_id):
    status, body = request("GET", f"/api/states/{entity_id}")
    return body if status == 200 else None


def check(name, condition, detail=None):
    print(
        ("PASS " if condition else "FAIL ")
        + name
        + (f"  [{detail}]" if detail is not None else "")
    )
    if not condition:
        failures.append(name)


# Sensor: create with the requested entity ID, update, attributes.
check(
    "entity_create sensor",
    call(
        "netdaemon",
        "entity_create",
        {
            "entity_id": "sensor.awesome",
            "state": "Even more awesome!",
            "attributes": {"foo": "bar"},
        },
    )
    == 200,
)
current = state("sensor.awesome")
check(
    "sensor.awesome has the requested entity ID and state",
    current and current["state"] == "Even more awesome!",
    current and current["state"],
)
check(
    "sensor attributes",
    current and current["attributes"].get("foo") == "bar",
    current and current["attributes"],
)
call("netdaemon", "entity_update", {"entity_id": "sensor.awesome", "state": "Updated"})
current = state("sensor.awesome")
check(
    "sensor follows entity_update",
    current and current["state"] == "Updated",
    current and current["state"],
)

# Binary sensor.
call("netdaemon", "entity_create", {"entity_id": "binary_sensor.door", "state": True})
current = state("binary_sensor.door")
check(
    "binary_sensor created",
    current and current["state"] == "on",
    current and current["state"],
)

# Switch controlled from Home Assistant.
call("netdaemon", "entity_create", {"entity_id": "switch.lamp", "state": False})
call("switch", "turn_on", {"entity_id": "switch.lamp"})
current = state("switch.lamp")
check(
    "switch turns on",
    current and current["state"] == "on",
    current and current["state"],
)

# Select controlled from Home Assistant.
call(
    "netdaemon",
    "entity_create",
    {"entity_id": "select.mode", "state": "a", "options": ["a", "b"]},
)
call("select", "select_option", {"entity_id": "select.mode", "option": "b"})
current = state("select.mode")
check(
    "select option changes",
    current and current["state"] == "b",
    current and current["state"],
)

# Climate controlled from Home Assistant.
call(
    "netdaemon",
    "entity_create",
    {
        "entity_id": "climate.room",
        "state": "heat",
        "attributes": {
            "hvac_modes": ["off", "heat"],
            "current_temperature": 21.5,
            "temperature": 20,
            "supported_features": 1,
            "temperature_unit": "°C",
        },
    },
)
current = state("climate.room")
check(
    "climate created",
    current and current["attributes"].get("current_temperature") == 21.5,
    current and current["attributes"],
)
call("climate", "set_temperature", {"entity_id": "climate.room", "temperature": 23})
current = state("climate.room")
check(
    "climate target temperature changes",
    current and current["attributes"].get("temperature") == 23,
    current and current["attributes"].get("temperature"),
)

# Removal.
check(
    "entity_remove sensor",
    call("netdaemon", "entity_remove", {"entity_id": "sensor.awesome"}) == 200,
)
current = state("sensor.awesome")
check(
    "removed sensor is gone",
    current is None or current["state"] == "unavailable",
    current and current["state"],
)

sys.exit(1 if failures else 0)

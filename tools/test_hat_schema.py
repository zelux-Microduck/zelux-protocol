"""Profile and binding compatibility for catalog-selected fan connectors."""
import copy
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator


SCHEMAS = Path(__file__).resolve().parents[1] / "schemas"


def validator(name):
    return Draft202012Validator(json.loads((SCHEMAS / f"{name}.schema.json").read_text("utf-8")))


class HatSchemaTests(unittest.TestCase):
    def setUp(self):
        self.connector = {
            "usage": ["fan-pwm-with-optional-tach"], "electrical": "Fixture wiring",
            "signals": {"ground": {"connector_pin": 1}, "supply": {"connector_pin": 2, "volts": 5},
                        "pwm": {"connector_pin": 3, "header_pin": 15}, "tach": {"connector_pin": 4, "header_pin": 16}},
        }
        self.profile = {
            "schema": "zelux.hat-profile/v1", "id": "fixture-hat", "brand": "Fixture", "model": "Fan",
            "hardware_revision": "A", "version": 3, "evidence": "Test schematic",
            "upstream": {"reference": "P1", "header": "main-40pin", "pins": 40},
            "connectors": {"FAN-A": self.connector},
        }
        self.hats = validator("hat-profile")

    def test_other_profile_declares_its_own_wiring_and_connector_name(self):
        self.hats.validate(self.profile)
        for key, value in [("header_pin", 41), ("gpio", 123)]:
            with self.subTest(key=key):
                bad = copy.deepcopy(self.profile)
                bad["connectors"]["FAN-A"]["signals"]["tach"][key] = value
                self.assertFalse(self.hats.is_valid(bad))
        del self.connector["signals"]["pwm"]
        self.assertFalse(self.hats.is_valid(self.profile))

    def test_d1_wiring_and_revision_requirements_are_retained(self):
        self.profile.update(id="elec-rpi-robot-hat-d1", version=1)
        self.profile["connectors"] = {"J7": self.connector}
        self.assertFalse(self.hats.is_valid(self.profile))
        self.connector["signals"].update(supply={"connector_pin": 2, "volts": 3.3},
                                         pwm={"connector_pin": 4, "header_pin": 21},
                                         tach={"connector_pin": 3, "header_pin": 24})
        self.hats.validate(self.profile)
        self.profile["version"] = 2
        self.assertFalse(self.hats.is_valid(self.profile))

    def test_board_specific_fan_ports_map_connector_names_to_notes(self):
        self.hats.validate(self.profile)
        self.profile["fan_ports_by_board"] = {"fixture-board": {"FAN-A": "Check pin 3."}}
        self.hats.validate(self.profile)
        for invalid in ({"bad/board": {"FAN-A": "Check pin 3."}},
                        {"fixture-board": {"bad/port": "Check pin 3."}},
                        {"fixture-board": {"FAN-A": True}},
                        {"fixture-board": {"FAN-A": "  "}}):
            with self.subTest(invalid=invalid):
                self.profile["fan_ports_by_board"] = invalid
                self.assertFalse(self.hats.is_valid(self.profile))

    def test_other_hats_can_describe_speaker_wiring_without_selecting_software(self):
        speaker = {"codec": "fixture-dac", "output": "line", "i2s": {"bclk": 12, "wclk": 35, "host_out": 40}}
        self.profile["speaker"] = speaker
        self.hats.validate(self.profile)
        for field in ("driver_id", "deployment_id", "command"):
            self.profile["speaker"] = {**speaker, field: "not-wiring"}
            self.assertFalse(self.hats.is_valid(self.profile))
        self.profile["speaker"] = {**speaker, "i2s": {**speaker["i2s"], "host_out": 41}}
        self.assertFalse(self.hats.is_valid(self.profile))

    def test_topology_binds_by_logical_identifier(self):
        topology = {"schema": "zelux.hardware-topology/v1",
                    "hats": [{"id": "hat1", "profile_id": "fixture-hat",
                              "upstream": {"board_header": "main-40pin", "wiring": "standard"}}],
                    "bindings": [{"device_id": "fan1", "hat_id": "hat1", "connector": "FAN-A",
                                  "usage": "fan-pwm-with-optional-tach", "tach": False}]}
        bindings = validator("hardware-topology")
        bindings.validate(topology)
        for field, bad in [("connector", "/sys/class/pwm"), ("usage", "gpio-pair"), ("pwmchip", 2)]:
            with self.subTest(field=field):
                draft = copy.deepcopy(topology)
                draft["bindings"][0][field] = bad
                self.assertFalse(bindings.is_valid(draft))

    def test_speaker_response_uses_generic_controls_and_accepts_legacy_stereo_state(self):
        api = validator("hardware-api")
        state = {"available": True, "volume": 30, "muted": False, "can_test": True}
        api.validate({"ok": True, "speaker": state})
        api.validate({"ok": True, "speaker": {**state, "line_balanced": True}})
        api.validate({"ok": True, "speaker": {"available": False, "reason": "Deployment pending"}})
        for key in ("volume", "muted", "can_test"):
            with self.subTest(key=key):
                missing = {name: value for name, value in state.items() if name != key}
                self.assertFalse(api.is_valid({"ok": True, "speaker": missing}))

    def test_dual_use_gpio_pair_declares_distinct_fan_roles(self):
        self.connector["usage"] = ["gpio-pair", "fan-pwm-with-optional-tach"]
        pins = self.connector["signals"]
        pins["io1"] = pins.pop("tach")
        pins["io2"] = pins.pop("pwm")
        self.assertFalse(self.hats.is_valid(self.profile))
        self.connector["fan_signals"] = {"pwm": "io2", "tach": "io1"}
        self.hats.validate(self.profile)
        self.connector["fan_signals"]["tach"] = "io2"
        self.assertFalse(self.hats.is_valid(self.profile))

    def test_board_pwm_setup_uses_profile_pin_id_and_retains_confirmation(self):
        setup = validator("fan-pwm-setup")
        request = {"module": "fan", "op": "pwm_setup_apply", "pin_id": "fixture-pin15-pwm",
                   "token": "preview-token", "confirm": True}
        setup.validate(request)
        self.assertFalse(setup.is_valid({**request, "pin_id": "/boot/config.txt"}))
        self.assertFalse(setup.is_valid({**request, "confirm": False}))


if __name__ == "__main__":
    unittest.main()

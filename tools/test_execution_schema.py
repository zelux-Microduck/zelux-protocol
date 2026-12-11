"""Regression for the optional read-only execution view (requires requirements-dev.txt)."""
import copy
import json
from pathlib import Path
import unittest
from jsonschema import Draft202012Validator, ValidationError
ROOT = Path(__file__).resolve().parents[1]


class ExecutionSchemaTests(unittest.TestCase):
    def setUp(self):
        self.validator = Draft202012Validator(json.loads((ROOT / 'schemas/imu-management.schema.json').read_text('utf-8')))
        self.example = json.loads((ROOT / 'examples/imu-management-execution.json').read_text('utf-8'))

    def test_old_unknown_and_new_diagnostics_are_accepted(self):
        self.validator.validate(self.example)
        self.example['execution'] = None
        self.validator.validate(self.example)
        self.example.pop('execution')
        self.validator.validate(self.example)

    def test_wrong_units_types_and_incomplete_driver_are_rejected(self):
        for field, wrong in [('policy_enabled', 'true'), ('battery_age_ms', -1), ('head_lowpass', 2)]:
            data = copy.deepcopy(self.example)
            data['execution'][field] = wrong
            with self.assertRaises(ValidationError):
                self.validator.validate(data)
        self.example['execution']['driver'].pop('contract')
        with self.assertRaises(ValidationError):
            self.validator.validate(self.example)

    def test_only_a_confirmed_stand_request_can_be_ready_for_walking(self):
        stand = {'request_id': 3, 'phase': 'standing', 'posture': 'upright',
                 'reason': None, 'walk_ready': True}
        self.example['execution']['ground_recovery'] = stand
        self.validator.validate(self.example)
        for field, value in [('phase', 'assessing'), ('request_id', 0), ('request_id', -1)]:
            with self.subTest(field=field, value=value):
                bad = copy.deepcopy(self.example)
                bad['execution']['ground_recovery'][field] = value
                with self.assertRaises(ValidationError):
                    self.validator.validate(bad)


if __name__ == '__main__':
    unittest.main()

from datetime import date
from types import SimpleNamespace
from unittest import TestCase
import json

from app.medical_record import serializers
from app.medical_record.tests import factories


class TestSerializers(TestCase):

    def setUp(self):
        super().setUp()
        self.record = factories.build_record()

    def test_record_detail_levels(self):
        basic = serializers.serialize_medical_record_basic(self.record)
        self.assertEqual(basic["patient_id"], str(self.record.patient_id))
        self.assertEqual(basic["created_date"], "2025-01-01")
        self.assertNotIn("patient", basic)
        related = serializers.serialize_medical_record_with_relations(self.record)
        self.assertEqual(related["patient"]["birth_date"], "1990-01-01")
        self.assertEqual(related["patient"]["user"]["email"], "ana@example.org")
        self.assertEqual(related["doctor"]["CRM"], "123")
        self.assertNotIn("consultation", related)

    def test_full_record_does_not_recurse(self):
        item = SimpleNamespace(
            id=1,
            medication_name="A",
            dosage="1",
            frequency="daily",
            treatment_duration="7 days",
        )
        common = dict(
            id=1,
            medical_record_id=1,
            medical_record=self.record,
            created_date=None,
            updated_date=None,
        )
        self.record.consultation = SimpleNamespace(
            **common,
            chief_complaint="dor",
            history_of_present_illness=None,
            diagnosis=None,
            treatment_plan=None,
            prescription=SimpleNamespace(id=2, items=[item])
        )
        self.record.diagnostic = SimpleNamespace(
            **common, description="exame", result="ok", issue_date=date(2025, 1, 2)
        )
        self.record.certificate = SimpleNamespace(
            **common, purpose="repouso", period_of_leave=2
        )
        result = json.loads(
            json.dumps(serializers.serialize_medical_record_full(self.record))
        )
        self.assertEqual(result["consultation"]["prescription"]["items"], [vars(item)])
        self.assertEqual(result["diagnostic"]["issue_date"], "2025-01-02")
        self.assertEqual(result["certificate"]["period_of_leave"], 2)
        for key in ("consultation", "diagnostic", "certificate"):
            self.assertNotIn("consultation", result[key]["medical_record"])

    def test_missing_records(self):
        self.assertIs(serializers.serialize_medical_record_basic(None), None)
        self.assertIs(serializers.serialize_medical_record_with_relations(None), None)
        self.assertEqual(serializers.serialize_medical_record_full(None), {})
        self.assertEqual(serializers.serialize_consultation(None), {})
        self.assertEqual(serializers.serialize_diagnostic(None), {})
        self.assertEqual(serializers.serialize_medical_certificate(None), {})

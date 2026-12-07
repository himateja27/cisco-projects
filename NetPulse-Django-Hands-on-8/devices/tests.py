from django.contrib import admin
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.core.management import call_command
from io import StringIO

from .admin import DeviceAdmin
from .management.commands.seed_devices import DEMO_DEVICES
from .models import Device


class DeviceModelTests(TestCase):
	def make_device(self, **overrides):
		values = {
			"device_id": "RTR-TEST-01",
			"device_name": "Test Edge Router",
			"device_type": "Router",
			"ip_address": "10.20.0.1",
			"location": "Chennai",
		}
		values.update(overrides)
		return Device.objects.create(**values)

	def test_default_status_and_string_representation(self):
		device = self.make_device()

		self.assertEqual(device.status, "Online")
		self.assertEqual(str(device), "RTR-TEST-01 - Test Edge Router")

	def test_device_id_is_unique(self):
		self.make_device()

		with self.assertRaises(IntegrityError):
			with transaction.atomic():
				self.make_device(device_name="Duplicate Router")


class DeviceAdminTests(TestCase):
	def test_device_is_registered_with_requested_admin_options(self):
		self.assertIsInstance(admin.site._registry[Device], DeviceAdmin)
		model_admin = admin.site._registry[Device]
		self.assertEqual(
			model_admin.list_display,
			("device_id", "device_name", "device_type", "ip_address", "status", "location"),
		)
		self.assertEqual(model_admin.search_fields, ("device_id", "device_name", "ip_address"))
		self.assertEqual(model_admin.list_filter, ("device_type", "status"))
		self.assertEqual(model_admin.ordering, ("device_id",))


class DashboardViewTests(TestCase):
	def test_dashboard_counts_are_calculated_from_database(self):
		Device.objects.create(
			device_id="RTR-DASH-01",
			device_name="Core Router",
			device_type="Router",
			ip_address="10.30.0.1",
			status="Online",
			location="Chennai",
		)
		Device.objects.create(
			device_id="SW-DASH-02",
			device_name="Floor Switch",
			device_type="Switch",
			ip_address="10.30.0.2",
			status="Offline",
			location="Chennai",
		)
		Device.objects.create(
			device_id="SRV-DASH-03",
			device_name="Metrics Server",
			device_type="Server",
			ip_address="10.30.0.3",
			status="Online",
			location="Mumbai",
		)

		response = self.client.get(reverse("devices:dashboard"))

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context["total_devices"], 3)
		self.assertEqual(response.context["online_devices"], 2)
		self.assertEqual(response.context["offline_devices"], 1)
		self.assertEqual(response.context["location_count"], 2)
		self.assertContains(response, reverse("admin:devices_device_add"))


class DeviceInventoryViewTests(TestCase):
	def setUp(self):
		self.core_router = Device.objects.create(
			device_id="RTR-SEARCH-01",
			device_name="Core Gate",
			device_type="Router",
			ip_address="10.77.0.44",
			status="Online",
			location="Mumbai",
		)
		Device.objects.create(
			device_id="SW-SEARCH-02",
			device_name="Floor Switch",
			device_type="Switch",
			ip_address="10.77.0.45",
			status="Offline",
			location="Chennai",
		)
		Device.objects.create(
			device_id="SRV-SEARCH-03",
			device_name="Metrics Server",
			device_type="Server",
			ip_address="10.77.0.46",
			status="Online",
			location="Bengaluru",
		)

	def test_inventory_lists_device_fields(self):
		response = self.client.get(reverse("devices:device_list"))

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context["devices"].count(), 3)
		self.assertContains(response, "RTR-SEARCH-01")
		self.assertContains(response, "Core Gate")
		self.assertContains(response, "10.77.0.44")
		self.assertContains(response, "Mumbai")

	def test_search_matches_name_id_ip_and_location(self):
		for term in ("Core Gate", "RTR-SEARCH-01", "10.77.0.44", "Mumbai"):
			with self.subTest(term=term):
				response = self.client.get(
					reverse("devices:device_list"), {"search": term}
				)
				self.assertEqual(
					list(response.context["devices"]), [self.core_router]
				)

	def test_type_and_status_filters_combine_without_modifying_records(self):
		before_count = Device.objects.count()
		response = self.client.get(
			reverse("devices:device_list"),
			{"device_type": "Switch", "status": "Offline"},
		)

		self.assertEqual(
			[device.device_id for device in response.context["devices"]],
			["SW-SEARCH-02"],
		)
		self.assertEqual(Device.objects.count(), before_count)


class EmptyInventoryViewTests(TestCase):
	def test_inventory_shows_empty_state(self):
		response = self.client.get(reverse("devices:device_list"))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "No devices match these filters")


class SeedDevicesCommandTests(TestCase):
	def test_seed_is_idempotent_and_creates_expected_counts(self):
		first_output = StringIO()
		call_command("seed_devices", stdout=first_output)

		self.assertIn("Created: 15", first_output.getvalue())
		self.assertIn("Existing/skipped: 0", first_output.getvalue())
		self.assertIn("Current total: 15", first_output.getvalue())
		self.assertEqual(Device.objects.count(), 15)
		self.assertEqual(Device.objects.filter(status="Online").count(), 11)
		self.assertEqual(Device.objects.filter(status="Offline").count(), 4)
		self.assertEqual(
			Device.objects.values("location").distinct().count(), 5
		)
		for device_type in ("Router", "Switch", "Server"):
			self.assertEqual(
				Device.objects.filter(device_type=device_type).count(), 5
			)

		second_output = StringIO()
		call_command("seed_devices", stdout=second_output)

		self.assertIn("Created: 0", second_output.getvalue())
		self.assertIn("Existing/skipped: 15", second_output.getvalue())
		self.assertIn("Current total: 15", second_output.getvalue())
		self.assertEqual(Device.objects.count(), 15)

	def test_seed_preserves_matching_and_unrelated_learner_records(self):
		first_demo = DEMO_DEVICES[0]
		matching_record = Device.objects.create(
			device_id=first_demo[0],
			device_name="Learner-edited Chennai Router",
			device_type="Router",
			ip_address="10.99.0.1",
			status="Offline",
			location="Learner Lab",
		)
		manual_record = Device.objects.create(
			device_id="LAB-MANUAL-01",
			device_name="Manual Lab Device",
			device_type="Server",
			ip_address="10.99.0.2",
			status="Online",
			location="Learner Lab",
		)
		output = StringIO()

		call_command("seed_devices", stdout=output)

		matching_record.refresh_from_db()
		manual_record.refresh_from_db()
		self.assertIn("Created: 14", output.getvalue())
		self.assertIn("Existing/skipped: 1", output.getvalue())
		self.assertIn("Current total: 16", output.getvalue())
		self.assertEqual(matching_record.device_name, "Learner-edited Chennai Router")
		self.assertEqual(matching_record.ip_address, "10.99.0.1")
		self.assertEqual(matching_record.status, "Offline")
		self.assertEqual(manual_record.device_name, "Manual Lab Device")
		self.assertEqual(Device.objects.count(), 16)

	def test_seeded_devices_are_searchable_with_combined_filters(self):
		call_command("seed_devices", stdout=StringIO())

		response = self.client.get(
			reverse("devices:device_list"),
			{"search": "Chennai", "device_type": "Router", "status": "Online"},
		)

		self.assertEqual(
			[device.device_id for device in response.context["devices"]],
			["RTR-CHN-001"],
		)
from django.test import TestCase

# Create your tests here.

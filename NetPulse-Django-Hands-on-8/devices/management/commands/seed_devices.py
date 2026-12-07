from django.core.management.base import BaseCommand

from devices.models import Device


DEMO_DEVICES = [
    ("RTR-CHN-001", "Chennai Core Edge Router", "Router", "10.80.1.1", "Online", "Chennai"),
    ("RTR-BLR-002", "Bengaluru Branch Router", "Router", "10.80.2.1", "Online", "Bengaluru"),
    ("RTR-HYD-003", "Hyderabad WAN Router", "Router", "10.80.3.1", "Offline", "Hyderabad"),
    ("RTR-CBE-004", "Coimbatore Campus Router", "Router", "10.80.4.1", "Online", "Coimbatore"),
    ("RTR-MUM-005", "Mumbai Data Center Router", "Router", "10.80.5.1", "Online", "Mumbai"),
    ("SWT-CHN-006", "Chennai Floor Switch", "Switch", "10.80.1.2", "Online", "Chennai"),
    ("SWT-BLR-007", "Bengaluru Distribution Switch", "Switch", "10.80.2.2", "Offline", "Bengaluru"),
    ("SWT-HYD-008", "Hyderabad Lab Switch", "Switch", "10.80.3.2", "Online", "Hyderabad"),
    ("SWT-CBE-009", "Coimbatore Access Switch", "Switch", "10.80.4.2", "Offline", "Coimbatore"),
    ("SWT-MUM-010", "Mumbai Core Switch", "Switch", "10.80.5.2", "Online", "Mumbai"),
    ("SRV-CHN-011", "Chennai Monitoring Server", "Server", "10.80.1.10", "Offline", "Chennai"),
    ("SRV-BLR-012", "Bengaluru Application Server", "Server", "10.80.2.10", "Online", "Bengaluru"),
    ("SRV-HYD-013", "Hyderabad Backup Server", "Server", "10.80.3.10", "Online", "Hyderabad"),
    ("SRV-CBE-014", "Coimbatore File Server", "Server", "10.80.4.10", "Online", "Coimbatore"),
    ("SRV-MUM-015", "Mumbai Database Server", "Server", "10.80.5.10", "Online", "Mumbai"),
]


class Command(BaseCommand):
    help = "Create the predefined NetPulse demo devices without changing existing records."

    def handle(self, *args, **options):
        created_count = 0
        skipped_count = 0

        for device_id, name, device_type, ip_address, status, location in DEMO_DEVICES:
            _, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    "device_name": name,
                    "device_type": device_type,
                    "ip_address": ip_address,
                    "status": status,
                    "location": location,
                },
            )
            if created:
                created_count += 1
            else:
                skipped_count += 1

        self.stdout.write(f"Created: {created_count}")
        self.stdout.write(f"Existing/skipped: {skipped_count}")
        self.stdout.write(f"Current total: {Device.objects.count()}")
from django.db.models import Q
from django.shortcuts import render

from .models import Device


def dashboard(request):
	context = {
		"total_devices": Device.objects.count(),
		"online_devices": Device.objects.filter(status="Online").count(),
		"offline_devices": Device.objects.filter(status="Offline").count(),
		"location_count": Device.objects.values("location").distinct().count(),
	}
	return render(request, "devices/dashboard.html", context)


def device_list(request):
	devices = Device.objects.all()
	search = request.GET.get("search", "").strip()
	selected_device_type = request.GET.get("device_type", "")
	selected_status = request.GET.get("status", "")

	if search:
		devices = devices.filter(
			Q(device_name__icontains=search)
			| Q(device_id__icontains=search)
			| Q(ip_address__icontains=search)
			| Q(location__icontains=search)
		)
	if selected_device_type in dict(Device.DEVICE_TYPE_CHOICES):
		devices = devices.filter(device_type=selected_device_type)
	if selected_status in dict(Device.STATUS_CHOICES):
		devices = devices.filter(status=selected_status)

	context = {
		"devices": devices.order_by("device_id"),
		"search": search,
		"selected_device_type": selected_device_type,
		"selected_status": selected_status,
		"device_types": Device.DEVICE_TYPE_CHOICES,
		"statuses": Device.STATUS_CHOICES,
	}
	return render(request, "devices/device_list.html", context)

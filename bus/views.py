from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.utils import timezone
from django.core.cache import cache
import math

from .models import Bus, RouteStation


# ─── Haversine ────────────────────────────────────────────────────────────────

def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # km
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (math.sin(d_lat / 2) ** 2 +
         math.cos(math.radians(lat1)) *
         math.cos(math.radians(lat2)) *
         math.sin(d_lon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ─── Speed Estimator (when GPS module doesn't report speed) ───────────────────

def estimate_speed(bus_id, current_lat, current_lon):
    """
    Compares current position with the last recorded position (stored in cache)
    to estimate speed in km/h. Falls back to 30 km/h default if no prior data.
    """
    cache_key = f"bus_last_pos_{bus_id}"
    now = timezone.now().timestamp()

    last = cache.get(cache_key)  # {'lat', 'lon', 'time'}

    # Always update cache with current position
    cache.set(cache_key, {'lat': current_lat, 'lon': current_lon, 'time': now}, timeout=300)

    if not last:
        return 30.0  # default speed km/h on first ping

    elapsed_hours = (now - last['time']) / 3600
    if elapsed_hours < 0.0003:  # less than ~1 second apart — avoid division by zero
        return 30.0

    distance_km = haversine(last['lat'], last['lon'], current_lat, current_lon)
    speed = distance_km / elapsed_hours

    # Sanity clamp: a bus won't do 0 or 200 km/h
    return max(5.0, min(speed, 120.0))


# ─── ETA Calculator ───────────────────────────────────────────────────────────

def calculate_eta(distance_km, speed_kmh):
    """
    Returns ETA as a dict with minutes (int) and a readable label.
    """
    if speed_kmh < 1:
        return {'minutes': None, 'label': 'stopped'}

    eta_hours   = distance_km / speed_kmh
    eta_minutes = eta_hours * 60

    if eta_minutes < 1:
        return {'minutes': 0, 'label': 'arriving'}
    elif eta_minutes > 120:
        return {'minutes': round(eta_minutes), 'label': 'over 2 hrs'}
    else:
        return {'minutes': round(eta_minutes), 'label': f'{round(eta_minutes)} min'}


# ─── GPRS Endpoint ────────────────────────────────────────────────────────────

@csrf_exempt                        # Arduino cannot send CSRF tokens
@require_http_methods(["POST"])     # GPRS always POSTs
def gprs_nearest_station(request):
    """
    Endpoint for Arduino/GPRS module.
    Returns compact JSON — every byte counts on 2G.

    Expected POST fields:
        bus_id    — integer
        lat       — float  e.g. 9.0249
        lon       — float  e.g. 38.7469
        speed     — float, km/h (optional — send if your GPS gives it)
    """

    # 1. Parse & validate
    try:
        bus_id = request.POST.get('bus_id', '').strip()
        lat    = float(request.POST.get('lat') or request.POST.get('latitude'))
        lon    = float(request.POST.get('lon') or request.POST.get('longitude'))

        # Speed is optional — GPS modules like SIM808 provide it, SIM800 doesn't
        raw_speed = request.POST.get('speed')
        gps_speed = float(raw_speed) if raw_speed else None

        if not bus_id:
            return JsonResponse({'err': 'no_bus_id'}, status=400)
        if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
            return JsonResponse({'err': 'bad_coords'}, status=400)

    except (TypeError, ValueError):
        return JsonResponse({'err': 'bad_params'}, status=400)

    # 2. Fetch bus
    try:
        bus = Bus.objects.get(pk=bus_id)
    except Bus.DoesNotExist:
        return JsonResponse({'err': 'no_bus'}, status=404)

    if not bus.active_route:
        return JsonResponse({'err': 'no_route'}, status=200)

    # 3. Find nearest station
    route_stations = RouteStation.objects.filter(
        route=bus.active_route
    ).select_related('station')

    nearest, min_dist = None, float('inf')
    for rs in route_stations:
        s    = rs.station
        dist = haversine(lat, lon, s.latitude, s.longitude)
        if dist < min_dist:
            min_dist, nearest = dist, s

    if not nearest:
        return JsonResponse({'err': 'no_stations'}, status=200)

    # 4. Speed & ETA
    speed  = gps_speed if gps_speed is not None else estimate_speed(bus_id, lat, lon)
    eta    = calculate_eta(min_dist, speed)

    # 5. Compact response — Arduino parses this
    return JsonResponse({
        'sid':     nearest.id,
        'sname':   nearest.name,
        'dist':    round(min_dist, 3),   # km
        'speed':   round(speed, 1),      # km/h
        'eta_min': eta['minutes'],       # integer minutes, null if stopped
        'eta_lbl': eta['label'],         # human label: "12 min", "arriving", "stopped"
    })


# ─── Browser Test Page (unchanged) ───────────────────────────────────────────

def bus_dashboard(request):
    """
    HTML form for browser testing — unrelated to GPRS flow.
    Submit from browser to test the logic without an Arduino.
    """
    result = None

    if request.method == 'POST':
        try:
            bus_id = request.POST.get('bus_id')
            lat    = float(request.POST.get('lat'))
            lon    = float(request.POST.get('lon'))
            bus    = Bus.objects.get(pk=bus_id)

            if bus.active_route:
                route_stations = RouteStation.objects.filter(
                    route=bus.active_route
                ).select_related('station')

                nearest, min_dist = None, float('inf')
                for rs in route_stations:
                    s    = rs.station
                    dist = haversine(lat, lon, s.latitude, s.longitude)
                    if dist < min_dist:
                        min_dist, nearest = dist, s

                if nearest:
                    speed = estimate_speed(bus_id, lat, lon)
                    eta   = calculate_eta(min_dist, speed)
                    result = {
                        'station': nearest.name,
                        'distance': round(min_dist, 3),
                        'speed': round(speed, 1),
                        'eta': eta['label'],
                    }
        except (Bus.DoesNotExist, ValueError, TypeError) as e:
            result = {'error': str(e)}

    return render(request, 'bus/index.html', {'result': result})
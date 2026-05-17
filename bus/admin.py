from django.contrib import admin
from .models import Station, Route, RouteStation, Bus, BusLocation



class RouteStationInline(admin.TabularInline):
    model = RouteStation
    extra = 1
    ordering = ('order',)
    autocomplete_fields = ('station',)


@admin.register(Station)
class StationAdmin(admin.ModelAdmin):
    list_display = ('name', 'latitude', 'longitude')
    search_fields = ('name',)
    ordering = ('name',)



@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ('route_number', 'route_name')
    search_fields = ('route_name',)
    ordering = ('route_number',)
    inlines = [RouteStationInline]



@admin.register(RouteStation)
class RouteStationAdmin(admin.ModelAdmin):
    list_display = ('route', 'station', 'order')
    list_filter = ('route',)
    ordering = ('route', 'order')
    autocomplete_fields = ('route', 'station')



@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ('plate_number', 'active_route', 'is_active', 'latest_location', 'updated_at')
    list_filter = ('is_active', 'active_route')
    search_fields = ('plate_number',)
    ordering = ('plate_number',)
    autocomplete_fields = ('active_route',)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.prefetch_related('locations')

    def latest_location(self, obj):
        latest = obj.locations.first()
        if latest:
            return f"{latest.latitude}, {latest.longitude}"
        return "No location"
    
    latest_location.short_description = "Latest Location"



@admin.register(BusLocation)
class BusLocationAdmin(admin.ModelAdmin):
    list_display = ('bus', 'station', 'latitude', 'longitude', 'timestamp')
    list_filter = ('bus', 'station')
    search_fields = ('bus__plate_number',)
    ordering = ('-timestamp',)
    date_hierarchy = 'timestamp'
    autocomplete_fields = ('bus', 'station')

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.select_related('bus', 'station')
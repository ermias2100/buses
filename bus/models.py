from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator

# Create your models here.
class Station(models.Model):
    '''Model definition for Station.
        a station could belong to different routes
    '''
    name = models.CharField(max_length=100,unique=True)
    latitude = models.FloatField()
    longitude = models.FloatField()

    class Meta:
        '''Meta definition for Station.'''

        verbose_name = 'Station'
        verbose_name_plural = 'Stations'

    def __str__(self):
        return f"{self.name}"

class RouteStation(models.Model):
    route = models.ForeignKey('Route', on_delete=models.CASCADE)
    station = models.ForeignKey(Station, on_delete=models.CASCADE)
    order = models.PositiveIntegerField()  # Station order in the route
    
    class Meta:
        ordering = ['order']
        unique_together = [['route', 'order'], ['route', 'station']]

class Route(models.Model):
    '''Model definition for Route.
        one route could have many stations in it 
    '''
    route_number = models.IntegerField(primary_key=True,validators=[MinValueValidator(1),MaxValueValidator(999)])
    route_name = models.CharField(max_length=100,unique=True)
    route_stations = models.ManyToManyField(Station,through='RouteStation')


    class Meta:
        '''Meta definition for Route.'''

        verbose_name = 'Route'
        verbose_name_plural = 'Routes'

    def __str__(self):
        return f"{self.route_name}"



class Bus(models.Model):
    '''Model definition for Bus.
        a bus could have multiple routes but only one could be active at a time 
    '''
    plate_number = models.IntegerField(primary_key=True,validators=[MinValueValidator(10000),MaxValueValidator(99999)])
    active_route = models.ForeignKey(Route, on_delete=models.SET_NULL, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        '''Meta definition for Bus.'''

        verbose_name = 'Bus'
        verbose_name_plural = 'Buses'

    def __str__(self):
        return f"{self.plate_number}"
    
class BusLocation(models.Model):
    '''Model definition for BusLocation.'''
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name='locations')
    station = models.ForeignKey(Station, on_delete=models.SET_NULL, null=True, blank=True)
    latitude = models.FloatField()
    longitude= models.FloatField()
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    class Meta:
        '''Meta definition for BusLocation.'''

        verbose_name = 'BusLocation'
        verbose_name_plural = 'BusLocations'
        get_latest_by = 'timestamp'
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.bus}"


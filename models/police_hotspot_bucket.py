# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import timedelta


class PoliceHotspotBucket(models.Model):
    _name = 'police.hotspot.bucket'
    _description = 'Hotspot Bucket'

    district_id = fields.Many2one('police.district', string='District', required=True, ondelete='cascade')
    hq_id = fields.Many2one('police.hq', string='HQ', ondelete='cascade')
    category_id = fields.Many2one('police.incident.category', string='Category', ondelete='set null')
    
    # Geo bucket
    geobucket_key = fields.Char(string='Geo Bucket Key', index=True, help='Grid-based key (e.g., lat_round,lon_round)')
    center_lat = fields.Float(string='Center Latitude', digits=(10, 7), required=True)
    center_lon = fields.Float(string='Center Longitude', digits=(10, 7), required=True)
    
    time_window = fields.Selection([
        ('hour', 'Hour'),
        ('day', 'Day'),
        ('week', 'Week'),
        ('month', 'Month'),
    ], string='Time Window', required=True)
    window_start = fields.Datetime(string='Window Start', required=True)
    window_end = fields.Datetime(string='Window End', required=True)
    
    incident_count_7d = fields.Integer(string='Incidents (7 days)', default=0)
    incident_count_30d = fields.Integer(string='Incidents (30 days)', default=0)
    weighted_score = fields.Float(string='Weighted Score', default=0.0)
    last_computed = fields.Datetime(string='Last Computed', default=fields.Datetime.now)
    
    case_count = fields.Integer(string='Case Count', default=0)
    trend = fields.Selection([
        ('increasing', 'Increasing'),
        ('stable', 'Stable'),
        ('decreasing', 'Decreasing'),
    ], string='Trend', default='stable')
    risk_level = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ], string='Risk Level', default='low')
    is_hot = fields.Boolean(string='Hot Spot', default=False)

    _sql_constraints = [
        ('bucket_unique', 'unique(district_id, category_id, time_window, window_start)', 'A hotspot bucket already exists for this combination!'),
    ]
    
    @api.model
    def _cron_daily_hotspot_computation(self):
        """Daily hotspot computation: group incidents into grid buckets"""
        # Clear old buckets (older than 30 days)
        cutoff_date = fields.Datetime.now() - timedelta(days=30)
        old_buckets = self.search([('window_end', '<', cutoff_date)])
        old_buckets.unlink()
        
        # Get incidents from last 30 days
        thirty_days_ago = fields.Datetime.now() - timedelta(days=30)
        seven_days_ago = fields.Datetime.now() - timedelta(days=7)
        
        incidents = self.env['police.incident.report'].search([
            ('reported_at', '>=', thirty_days_ago),
            ('state', '!=', 'rejected'),
        ])
        
        # Group by grid bucket (round to 0.01 degrees ≈ 1km)
        buckets = {}
        for incident in incidents:
            lat = incident.incident_lat or (incident.location_id.lat if incident.location_id else None)
            lon = incident.incident_lng or (incident.location_id.lng if incident.location_id else None)
            
            if not lat or not lon:
                continue
            
            # Round to grid
            grid_lat = round(lat, 2)
            grid_lon = round(lon, 2)
            bucket_key = f"{grid_lat},{grid_lon}"
            
            if bucket_key not in buckets:
                buckets[bucket_key] = {
                    'lat': grid_lat,
                    'lon': grid_lon,
                    'incidents_7d': [],
                    'incidents_30d': [],
                    'district_id': incident.district_id.id if incident.district_id else False,
                    'hq_id': incident.hq_id.id if incident.hq_id else False,
                }
            
            buckets[bucket_key]['incidents_30d'].append(incident)
            if incident.reported_at >= seven_days_ago:
                buckets[bucket_key]['incidents_7d'].append(incident)
        
        # Create/update bucket records
        for key, data in buckets.items():
            # Calculate weighted score
            count_7d = len(data['incidents_7d'])
            count_30d = len(data['incidents_30d'])
            urgency_weight = sum([1 if i.priority in ['high', 'urgent'] else 0.5 for i in data['incidents_30d']])
            weighted_score = (count_7d * 2) + (count_30d * 1) + urgency_weight
            
            # Find or create bucket
            today_start = fields.Datetime.today().replace(hour=0, minute=0, second=0)
            today_end = fields.Datetime.today().replace(hour=23, minute=59, second=59)
            bucket = self.search([
                ('geobucket_key', '=', key),
                ('time_window', '=', 'day'),
                ('window_start', '>=', today_start),
            ], limit=1)
            
            if not bucket:
                bucket = self.create({
                    'geobucket_key': key,
                    'center_lat': data['lat'],
                    'center_lon': data['lon'],
                    'district_id': data['district_id'],
                    'hq_id': data['hq_id'],
                    'time_window': 'day',
                    'window_start': today_start,
                    'window_end': today_end,
                    'incident_count_7d': count_7d,
                    'incident_count_30d': count_30d,
                    'case_count': count_30d,
                    'weighted_score': weighted_score,
                    'last_computed': fields.Datetime.now(),
                })
            else:
                bucket.write({
                    'incident_count_7d': count_7d,
                    'incident_count_30d': count_30d,
                    'case_count': count_30d,
                    'weighted_score': weighted_score,
                    'last_computed': fields.Datetime.now(),
                })
            
            # Determine risk level
            if weighted_score >= 50:
                bucket.write({'risk_level': 'critical', 'is_hot': True})
            elif weighted_score >= 30:
                bucket.write({'risk_level': 'high', 'is_hot': True})
            elif weighted_score >= 15:
                bucket.write({'risk_level': 'medium', 'is_hot': True})
            else:
                bucket.write({'risk_level': 'low', 'is_hot': False})



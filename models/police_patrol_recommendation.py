# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from datetime import timedelta


class PolicePatrolRecommendation(models.Model):
    _name = 'police.patrol.recommendation'
    _description = 'Patrol Recommendation'

    name = fields.Char(string='Recommendation', required=True)
    hotspot_bucket_id = fields.Many2one('police.hotspot.bucket', string='Hotspot', required=True, ondelete='cascade')
    district_id = fields.Many2one('police.district', string='District', related='hotspot_bucket_id.district_id', store=True)
    hq_id = fields.Many2one('police.hq', string='HQ', related='hotspot_bucket_id.hq_id', store=True)
    
    suggested_time_window_start = fields.Datetime(string='Suggested Start Time')
    suggested_time_window_end = fields.Datetime(string='Suggested End Time')
    route_seed_points = fields.Text(string='Route Seed Points (JSON)', help='JSON array of lat/lon coordinates')
    
    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ], string='Priority', default='medium')
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('patrol_created', 'Patrol Created'),
        ('rejected', 'Rejected'),
    ], string='State', default='draft')
    
    patrol_id = fields.Many2one('police.patrol', string='Created Patrol', ondelete='set null')
    
    @api.model
    def _cron_daily_patrol_recommendations(self):
        """Generate patrol recommendations from hotspots and auto-create patrols if threshold met"""
        threshold_score = float(self.env['ir.config_parameter'].sudo().get_param('police.patrol.recommendation_threshold', '30.0'))
        
        # Get hot spots from today
        today_start = fields.Datetime.today().replace(hour=0, minute=0, second=0)
        hot_spots = self.env['police.hotspot.bucket'].search([
            ('is_hot', '=', True),
            ('weighted_score', '>=', threshold_score),
            ('window_start', '>=', today_start),
        ])
        
        for hotspot in hot_spots:
            # Check if recommendation already exists
            existing = self.search([
                ('hotspot_bucket_id', '=', hotspot.id),
                ('state', 'in', ['draft', 'approved']),
            ], limit=1)
            
            if existing:
                continue
            
            # Create recommendation
            from datetime import datetime
            tomorrow_dt = fields.Datetime.today() + timedelta(days=1)
            recommendation = self.create({
                'name': f'Patrol recommendation for hotspot at {hotspot.center_lat}, {hotspot.center_lon}',
                'hotspot_bucket_id': hotspot.id,
                'suggested_time_window_start': tomorrow_dt.replace(hour=8, minute=0, second=0),
                'suggested_time_window_end': tomorrow_dt.replace(hour=20, minute=0, second=0),
                'route_seed_points': f'[{{"lat": {hotspot.center_lat}, "lon": {hotspot.center_lon}}}]',
                'priority': 'high' if hotspot.weighted_score >= 50 else 'medium',
                'state': 'draft',
            })
            
            # Auto-create patrol if score very high
            if hotspot.weighted_score >= 50:
                recommendation._auto_create_patrol()
    
    def _auto_create_patrol(self):
        """Auto-create patrol from recommendation"""
        hotspot = self.hotspot_bucket_id
        if not hotspot.hq_id:
            return
        
        # Find available officers for next shift
        tomorrow = fields.Date.today() + timedelta(days=1)
        roster_lines = self.env['police.roster.line'].search([
            ('date', '=', tomorrow),
            ('state', '=', 'confirmed'),
        ])
        
        if not roster_lines:
            # Fallback: create activity for sergeant
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                summary='Patrol Approval Required',
                note=f'High-priority patrol recommended but no officers scheduled. Hotspot score: {hotspot.weighted_score}'
            )
            return
        
        # Create patrol
        patrol = self.env['police.patrol'].create({
            'district_id': hotspot.district_id.id,
            'hq_id': hotspot.hq_id.id,
            'date_start': self.suggested_time_window_start,
            'date_end': self.suggested_time_window_end,
            'officer_ids': [(6, 0, roster_lines[:3].mapped('officer_id').ids)],  # Limit to 3 officers
            'state': 'draft',
        })
        
        self.write({
            'state': 'patrol_created',
            'patrol_id': patrol.id,
        })
        
        # Notify sergeant
        self.activity_schedule(
            'mail.mail_activity_data_todo',
            summary='Auto-created Patrol',
            note=f'Patrol {patrol.name} auto-created from hotspot recommendation. Please review and approve.'
        )


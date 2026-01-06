# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    is_officer = fields.Boolean(string='Is Officer', default=False)
    badge_no = fields.Char(string='Badge Number', index=True)
    rank_id = fields.Many2one('police.rank', string='Rank', ondelete='set null')
    home_district_id = fields.Many2one('police.district', string='Home District', ondelete='set null')
    hq_id = fields.Many2one('police.hq', string='HQ', ondelete='set null')
    police_category_id = fields.Many2one('police.category', string='Police Category', ondelete='set null')
    
    # Coordinates for auto-assignment
    current_lat = fields.Float(string='Current Latitude', digits=(10, 7))
    current_lng = fields.Float(string='Current Longitude', digits=(10, 7))
    
    availability_state = fields.Selection([
        ('available', 'Available'),
        ('on_duty', 'On Duty'),
        ('on_leave', 'On Leave'),
        ('off_duty', 'Off Duty'),
    ], string='Availability State', default='off_duty')
    
    current_status = fields.Selection([
        ('off_shift', 'Off Shift'),
        ('on_shift', 'On Shift'),
        ('available', 'Available'),
        ('dispatched', 'Dispatched'),
        ('on_scene', 'On Scene'),
        ('transporting', 'Transporting'),
        ('report_writing', 'Report Writing'),
        ('unavailable', 'Unavailable'),
    ], string='Current Status', default='off_shift', tracking=True)
    
    dispatch_assignment_ids = fields.One2many('police.dispatch.assignment', 'officer_id', string='Dispatch Assignments')
    
    @api.onchange('home_district_id', 'current_lat', 'current_lng')
    def _onchange_location_auto_assign_hq(self):
        """Auto-assign HQ based on district or coordinates"""
        for record in self:
            if record.home_district_id and not record.hq_id:
                # Find nearest HQ in district
                hqs = self.env['police.hq'].search([
                    ('district_id', '=', record.home_district_id.id),
                    ('active', '=', True)
                ])
                if hqs and record.current_lat and record.current_lng:
                    from .utils import haversine_distance
                    nearest_hq = None
                    min_dist = float('inf')
                    for hq in hqs:
                        dist = haversine_distance(record.current_lat, record.current_lng, hq.lat, hq.lng)
                        if dist < min_dist:
                            min_dist = dist
                            nearest_hq = hq
                    if nearest_hq:
                        record.hq_id = nearest_hq.id
                elif hqs:
                    # Just assign first HQ in district if no coordinates
                    record.hq_id = hqs[0].id



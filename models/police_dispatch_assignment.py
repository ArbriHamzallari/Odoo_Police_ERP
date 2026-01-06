# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime


class PoliceDispatchAssignment(models.Model):
    _name = 'police.dispatch.assignment'
    _description = 'Dispatch Assignment'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    case_id = fields.Many2one('police.case', string='Case', required=True, ondelete='cascade', index=True)
    incident_id = fields.Many2one('police.incident.report', string='Incident', related='case_id.incident_id', store=True, readonly=True)
    officer_id = fields.Many2one('hr.employee', string='Officer', required=True, domain=[('is_officer', '=', True)], ondelete='restrict')
    assigned_role_on_scene = fields.Char(string='Role on Scene', default='Responding Officer')
    
    dispatch_time = fields.Datetime(string='Dispatch Time', default=fields.Datetime.now, required=True)
    arrival_time = fields.Datetime(string='Arrival Time')
    completion_time = fields.Datetime(string='Completion Time')
    
    distance_km = fields.Float(string='Distance (km)', digits=(10, 2))
    eta_minutes = fields.Integer(string='ETA (minutes)')
    
    state = fields.Selection([
        ('dispatched', 'Dispatched'),
        ('en_route', 'En Route'),
        ('arrived', 'Arrived'),
        ('on_scene_action', 'On Scene - Action'),
        ('left_scene', 'Left Scene'),
        ('report_submitted', 'Report Submitted'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='State', default='dispatched', tracking=True)
    
    notes = fields.Text(string='Notes')
    
    def action_arrive(self):
        self.write({
            'state': 'arrived',
            'arrival_time': fields.Datetime.now(),
        })
        # Update officer status
        self.officer_id.write({'current_status': 'on_scene'})
        # Log timeline entry
        self._log_timeline_entry('arrived', 'Officer arrived on scene')
    
    def action_complete(self):
        self.write({
            'state': 'completed',
            'completion_time': fields.Datetime.now(),
        })
        # Update officer status
        self.officer_id.write({'current_status': 'available'})
        self._log_timeline_entry('completed', 'Assignment completed')
    
    def _log_timeline_entry(self, action, description):
        """Log entry to case timeline"""
        self.env['police.case.timeline'].create({
            'case_id': self.case_id.id,
            'action_type': action,
            'description': description,
            'officer_id': self.officer_id.id,
            'timestamp': fields.Datetime.now(),
        })


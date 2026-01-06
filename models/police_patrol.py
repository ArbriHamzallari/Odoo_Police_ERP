# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PolicePatrol(models.Model):
    _name = 'police.patrol'
    _description = 'Police Patrol'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Patrol Number', required=True, copy=False, readonly=True, index=True, default='New')
    date_start = fields.Datetime(string='Start Date/Time', required=True, default=fields.Datetime.now)
    date_end = fields.Datetime(string='End Date/Time')
    district_id = fields.Many2one('police.district', string='District', required=True, ondelete='restrict')
    hq_id = fields.Many2one('police.hq', string='HQ', ondelete='restrict')
    category_id = fields.Many2one('police.category', string='Category', ondelete='set null')
    leader_id = fields.Many2one('hr.employee', string='Leader', domain=[('is_officer', '=', True)], ondelete='set null')
    officer_ids = fields.Many2many('hr.employee', 'police_patrol_officer_rel', 'patrol_id', 'officer_id', string='Officers', domain=[('is_officer', '=', True)])
    route_id = fields.Many2one('police.route', string='Route', ondelete='set null')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('planned', 'Planned'),
        ('active', 'Active'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled'),
    ], string='State', default='draft', tracking=True)
    gps_log_ids = fields.One2many('police.gps.log', 'patrol_id', string='GPS Logs')
    recommendation_id = fields.Many2one('police.patrol.recommendation', string='Recommendation', ondelete='set null')

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('police.patrol') or 'New'
        result = super(PolicePatrol, self).create(vals)
        return result
    
    def action_start(self):
        """Start patrol: update officer statuses"""
        for record in self:
            record.write({'state': 'active'})
            # Update officer statuses
            for officer in record.officer_ids:
                officer.write({'current_status': 'on_scene'})  # Using on_scene as patrol status
    
    def action_complete(self):
        """Complete patrol: reset officer statuses"""
        for record in self:
            record.write({
                'state': 'done',
                'date_end': fields.Datetime.now(),
            })
            # Reset officer statuses
            for officer in record.officer_ids:
                officer.write({'current_status': 'available'})



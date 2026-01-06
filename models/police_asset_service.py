# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class PoliceAssetService(models.Model):
    _name = 'police.asset.service'
    _description = 'Asset Service Log'
    _order = 'service_date desc'

    asset_id = fields.Many2one('police.asset', string='Asset', required=True, ondelete='cascade')
    service_date = fields.Date(string='Service Date', required=True, default=fields.Date.today)
    service_type = fields.Selection([
        ('routine', 'Routine Maintenance'),
        ('repair', 'Repair'),
        ('inspection', 'Inspection'),
        ('upgrade', 'Upgrade'),
        ('other', 'Other'),
    ], string='Service Type', default='routine')
    notes = fields.Text(string='Notes')
    outcome = fields.Selection([
        ('completed', 'Completed'),
        ('requires_followup', 'Requires Follow-up'),
        ('failed', 'Failed'),
    ], string='Outcome', default='completed')
    performed_by = fields.Char(string='Performed By')
    cost = fields.Float(string='Cost', digits=(10, 2))


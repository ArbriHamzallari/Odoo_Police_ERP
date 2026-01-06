# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceMaintenancePlan(models.Model):
    _name = 'police.maintenance.plan'
    _description = 'Maintenance Plan'

    name = fields.Char(string='Plan Name', required=True)
    asset_type = fields.Selection([
        ('vehicle', 'Vehicle'),
        ('weapon', 'Weapon'),
        ('equipment', 'Equipment'),
        ('device', 'Device'),
        ('other', 'Other'),
    ], string='Asset Type', required=True)
    interval_days = fields.Integer(string='Interval (Days)', default=0, help='0 means not used')
    interval_usage = fields.Integer(string='Interval (Usage Count)', default=0, help='0 means not used')
    description = fields.Text(string='Description')



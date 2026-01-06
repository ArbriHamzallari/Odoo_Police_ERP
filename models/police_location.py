# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceLocation(models.Model):
    _name = 'police.location'
    _description = 'Police Location'

    name = fields.Char(string='Location Name', required=True, index=True)
    district_id = fields.Many2one('police.district', string='District', required=True, ondelete='restrict')
    lat = fields.Float(string='Latitude', digits=(10, 7))
    lng = fields.Float(string='Longitude', digits=(10, 7))
    address = fields.Text(string='Address')
    location_type = fields.Selection([
        ('station', 'Police Station'),
        ('checkpoint', 'Checkpoint'),
        ('landmark', 'Landmark'),
        ('other', 'Other'),
    ], string='Location Type', default='other')
    active = fields.Boolean(string='Active', default=True)



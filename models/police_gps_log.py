# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceGpsLog(models.Model):
    _name = 'police.gps.log'
    _description = 'GPS Log'

    patrol_id = fields.Many2one('police.patrol', string='Patrol', required=True, ondelete='cascade')
    timestamp = fields.Datetime(string='Timestamp', required=True, default=fields.Datetime.now)
    lat = fields.Float(string='Latitude', required=True, digits=(10, 7))
    lng = fields.Float(string='Longitude', required=True, digits=(10, 7))
    speed = fields.Float(string='Speed (km/h)', default=0.0)

    _order = 'patrol_id, timestamp'



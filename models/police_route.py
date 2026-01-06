# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceRoute(models.Model):
    _name = 'police.route'
    _description = 'Patrol Route'

    name = fields.Char(string='Route Name', required=True)
    district_id = fields.Many2one('police.district', string='District', required=True, ondelete='restrict')
    risk_score = fields.Float(string='Risk Score', default=0.0, digits=(5, 2))
    active = fields.Boolean(string='Active', default=True)
    waypoint_ids = fields.One2many('police.route.waypoint', 'route_id', string='Waypoints')
    patrol_ids = fields.One2many('police.patrol', 'route_id', string='Patrols')



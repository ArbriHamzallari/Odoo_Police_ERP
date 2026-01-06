# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceRouteWaypoint(models.Model):
    _name = 'police.route.waypoint'
    _description = 'Route Waypoint'

    route_id = fields.Many2one('police.route', string='Route', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Sequence', default=10, required=True)
    location_id = fields.Many2one('police.location', string='Location', required=True, ondelete='restrict')

    _order = 'route_id, sequence'



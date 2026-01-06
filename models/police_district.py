# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceDistrict(models.Model):
    _name = 'police.district'
    _description = 'Police District'

    name = fields.Char(string='District Name', required=True, index=True)
    code = fields.Char(string='Code', required=True, index=True)
    center_lat = fields.Float(string='Center Latitude', digits=(10, 7))
    center_lng = fields.Float(string='Center Longitude', digits=(10, 7))
    geo_polygon = fields.Text(string='Geo Polygon (GeoJSON)')
    active = fields.Boolean(string='Active', default=True)
    location_ids = fields.One2many('police.location', 'district_id', string='Locations')

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'District code must be unique!'),
    ]



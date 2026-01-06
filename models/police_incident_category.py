# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceIncidentCategory(models.Model):
    _name = 'police.incident.category'
    _description = 'Incident Category'

    name = fields.Char(string='Category Name', required=True, index=True)
    code = fields.Char(string='Code', required=True, index=True)
    description = fields.Text(string='Description')
    active = fields.Boolean(string='Active', default=True)
    incident_report_ids = fields.One2many('police.incident.report', 'category_id', string='Incident Reports')
    keyword_rule_ids = fields.One2many('police.keyword.rule', 'category_id', string='Keyword Rules')
    
    # Police category mapping
    police_category = fields.Selection([
        ('traffic', 'Traffic Police (Policia Rrugore)'),
        ('order', 'Public Order Police (Policia e Rendit)'),
        ('eagles', 'Eagles / Shqiponjat')
    ], string='Police Category', help='Which police category should handle this type of incident')

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Category code must be unique!'),
    ]



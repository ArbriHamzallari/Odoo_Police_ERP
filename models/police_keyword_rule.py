# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceKeywordRule(models.Model):
    _name = 'police.keyword.rule'
    _description = 'Keyword Rule for Incident Categorization'

    name = fields.Char(string='Rule Name', required=True)
    category_id = fields.Many2one('police.incident.category', string='Category', required=True, ondelete='cascade')
    keyword = fields.Char(string='Keyword', required=True, index=True)
    weight = fields.Float(string='Weight', default=1.0, digits=(3, 2))
    active = fields.Boolean(string='Active', default=True)



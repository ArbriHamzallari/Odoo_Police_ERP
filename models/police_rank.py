# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceRank(models.Model):
    _name = 'police.rank'
    _description = 'Police Rank'

    name = fields.Char(string='Rank Name', required=True)
    level = fields.Integer(string='Level', required=True)
    employee_ids = fields.One2many('hr.employee', 'rank_id', string='Employees')

    _sql_constraints = [
        ('level_uniq', 'unique(level)', 'Rank level must be unique!'),
    ]



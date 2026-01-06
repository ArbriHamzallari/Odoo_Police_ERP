# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PolicePerson(models.Model):
    _name = 'police.person'
    _description = 'Person'

    name = fields.Char(string='Name', required=True, index=True)
    national_id = fields.Char(string='National ID', index=True)
    phone = fields.Char(string='Phone')
    email = fields.Char(string='Email')
    address = fields.Text(string='Address')
    person_type = fields.Selection([
        ('suspect', 'Suspect'),
        ('witness', 'Witness'),
        ('victim', 'Victim'),
        ('other', 'Other'),
    ], string='Person Type', default='other')
    case_ids = fields.Many2many('police.case', 'police_case_person_rel', 'person_id', 'case_id', string='Cases')

    _sql_constraints = [
        ('national_id_uniq', 'unique(national_id)', 'National ID must be unique!'),
    ]



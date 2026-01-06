# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceShift(models.Model):
    _name = 'police.shift'
    _description = 'Police Shift'

    name = fields.Char(string='Shift Name', required=True)
    start_time = fields.Float(string='Start Time', required=True, help='Time in hours (0.0 to 23.99)')
    end_time = fields.Float(string='End Time', required=True, help='Time in hours (0.0 to 23.99)')
    weekday_mask = fields.Char(string='Weekday Mask', default='1111111', help='7 digits: Mon-Sun (1=active, 0=inactive)')
    roster_line_ids = fields.One2many('police.roster.line', 'shift_id', string='Roster Lines')



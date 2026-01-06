# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceCaseTask(models.Model):
    _name = 'police.case.task'
    _description = 'Case Task'

    name = fields.Char(string='Task Name', required=True)
    case_id = fields.Many2one('police.case', string='Case', required=True, ondelete='cascade')
    description = fields.Text(string='Description')
    assigned_to_id = fields.Many2one('hr.employee', string='Assigned To', domain=[('is_officer', '=', True)], ondelete='set null')
    deadline = fields.Datetime(string='Deadline')
    state = fields.Selection([
        ('todo', 'To Do'),
        ('doing', 'Doing'),
        ('done', 'Done'),
    ], string='State', default='todo')


